#!/usr/bin/env python3
"""The buyer panel for founder-consumer. Standard library only, no network.

It does the bookkeeping for synthetic buyer scenarios: it deals one persona card
per buyer from your target-customer profile (income, age, behaviour, objection),
writes one brief per buyer for a sub-agent to answer, checks the answers, and
tallies who buys, who doesn't, and why.

    python panel.py --dir founder/panel init --customer founder/customer.json --pitch founder/pitch.md --n 20
    python panel.py --dir founder/panel prompts --wave 3
    python panel.py --dir founder/panel check
    python panel.py --dir founder/panel save P003 --reply-file reply.json
    python panel.py --dir founder/panel tally
    python panel.py --dir founder/panel status

State lives in founder/panel/ (--dir to change it): panel.json, personas.json,
briefs/<id>.md, answers/<id>.json, results.md, results.json.

The tool never answers for a buyer. Every number in results.md is counted from
the answer files written for synthetic scenarios. They are not people, customer
research, or market evidence. Validate important assumptions with real buyers.
"""

from contextlib import ExitStack
from decimal import Decimal, InvalidOperation
import argparse
import json
import math
import os
import random
import re
import shutil
import sys
import tempfile

FIRST_NAMES = [
    "Maya", "Jordan", "Priya", "Marcus", "Sofia", "Ethan", "Aisha", "Liam", "Chloe", "Daniel", "Nadia", "Owen",
    "Grace", "Ravi", "Emma", "Kenji", "Zoe", "Luca", "Hana", "Noah", "Fatima", "Caleb", "Isla", "Mateo", "Leah",
    "Omar", "Ava", "Theo", "Mei", "Jonah", "Sara", "Diego", "Ruby", "Kofi", "Nora", "Felix", "Amara", "Ben", "Lina",
    "Sam", "Aria", "Julian", "Keisha", "Marco", "Ines", "Tariq", "Elena", "Hugo", "Yara", "Callum", "Rosa", "Idris",
    "Freya", "Andre", "Leila", "Mason", "Talia", "Rohan", "Esme", "Victor", "Anya", "Kai", "Beatriz", "Declan",
    "Sana", "Jasper", "Min", "Gabriel", "Olivia", "Arjun", "Clara", "Malik", "Iris", "Wes", "Noor", "Rafael", "Ivy",
    "Dev", "Maeve", "Tomas", "Celine", "Adrian", "Lucia", "Hamza", "Poppy", "Ezra", "Sienna", "Darius", "Quinn",
    "Selin", "Rhys", "Nia", "Oscar", "Tess", "Bilal", "Jade", "Luis", "Harper", "Emil", "Kira", "Pablo", "Alma",
    "Seth", "Zara", "Nico", "Farah", "Levi", "June", "Eli", "Ana", "Yusuf", "Lena", "Cole", "Mira", "Raj", "Elle",
    "Finn", "Dana", "Sol", "Ada",
]
REASONS = ["price", "habit", "need", "trust", "quality", "convenience", "timing", "values", "other"]
ANSWER_FIELDS = {"id", "buys", "reason_code", "reason"}
PRICE_FIELDS = ("price_too_cheap", "price_cheap", "price_expensive", "price_too_expensive")
NUMERIC_TEXT = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
WAVE = 3
MAX_WAVE = 3


class PanelError(Exception):
    pass


# ── dealing ─────────────────────────────────────────────────────────────────────
class _JSONFloat(float):
    """Keep the source spelling for exact whole-number field validation."""

    def __new__(cls, text):
        value = super().__new__(cls, text)
        value.text = text
        return value


def _number(value, *, whole=False):
    if whole and isinstance(value, _JSONFloat):
        value = value.text
    if isinstance(value, str):
        value = value.strip()
        if not NUMERIC_TEXT.fullmatch(value):
            return None
        if whole:
            try:
                value = Decimal(value)
            except InvalidOperation:
                return None
    elif isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        numeric = float(value)
    except OverflowError:
        return None
    if not math.isfinite(numeric):
        return None
    if whole:
        return int(value) if numeric.is_integer() and value == int(value) else None
    return numeric


def _bounds(value, name, *, whole=False):
    if isinstance(value, (list, tuple)) and len(value) == 2:
        low, high = (_number(v, whole=whole) for v in value)
        if low is not None and high is not None and 0 <= low <= high:
            return low, high
    raise PanelError("%s must be an ordered nonnegative numeric range [low, high]" % name)


def _quota(items, n, key="share"):
    """Split n across items by their shares, exactly (largest remainder)."""
    weights = [_number(it.get(key, 1)) for it in items]
    if any(weight is None or weight < 0 for weight in weights) or not any(weights):
        raise PanelError("shares must be finite and nonnegative, with at least one positive share")
    total = sum(weights)
    if math.isfinite(total) and max(weights) <= sys.float_info.max / n:
        raw = [n * weight / total for weight in weights]
    else:
        scale = max(weights)
        scaled = [weight / scale for weight in weights]
        total = sum(scaled)
        raw = [n * weight / total for weight in scaled]
    counts = [int(r) for r in raw]
    order = sorted(range(len(items)), key=lambda i: raw[i] - counts[i], reverse=True)
    for i in order[: n - sum(counts)]:
        counts[i] += 1
    return counts


def validate_customer(c):
    for k in ("business", "target", "segments", "behaviours", "objections"):
        if k not in c or c[k] in ("", [], None):
            raise PanelError("customer.json needs '%s'" % k)
    _bounds(c.get("age", [25, 45]), "age", whole=True)
    for s in c["segments"]:
        if "name" not in s or "income" not in s:
            raise PanelError("every segment needs a name and an income [low, high]")
        _bounds(s["income"], "income")
    for b in c["behaviours"]:
        if "name" not in b:
            raise PanelError("every behaviour needs a name")


def deal(customer, n=100, seed=7):
    """Deal n persona cards. Same customer + n + seed = the same cards, every time."""
    validate_customer(customer)
    if n < 1:
        raise PanelError("--n must be at least 1")
    rng = random.Random(seed)
    age = _bounds(customer.get("age", [25, 45]), "age", whole=True)
    segs = []
    for s, k in zip(customer["segments"], _quota(customer["segments"], n)):
        segs += [s] * k
    behs = []
    for b, k in zip(customer["behaviours"], _quota(customer["behaviours"], n)):
        behs += [b] * k
    rng.shuffle(segs)
    rng.shuffle(behs)
    names = FIRST_NAMES[:]
    rng.shuffle(names)
    while len(names) < n:
        names += ["%s %d" % (x, len(names) // len(FIRST_NAMES) + 1) for x in FIRST_NAMES]
    objections = customer["objections"]
    habits = customer.get("habits") or []
    cards = []
    for i in range(n):
        s, b = segs[i], behs[i]
        lo, hi = _bounds(s["income"], "income")
        cards.append({
            "id": "P%03d" % (i + 1),
            "name": names[i],
            "age": rng.randint(*age),
            "segment": s["name"],
            "income": int(round(rng.uniform(lo, hi), -3)),
            "behaviour": b["name"],
            "behaviour_how": b.get("how", ""),
            "objection": objections[rng.randrange(len(objections))],
            "habit": habits[rng.randrange(len(habits))] if habits else "",
        })
    return cards


# ── state ───────────────────────────────────────────────────────────────────────
def _path(d, *p):
    return os.path.join(d, *p)


def _invalid_json_number(text):
    raise json.JSONDecodeError("Nonfinite JSON number", text, 0)


def _json_float(text):
    value = _JSONFloat(text)
    if not math.isfinite(value):
        _invalid_json_number(text)
    return value


def _read_json(path):
    with open(path, encoding="utf-8-sig") as fh:
        return json.load(fh, parse_constant=_invalid_json_number, parse_float=_json_float)


def _write_json(path, obj):
    text = json.dumps(obj, indent=1, ensure_ascii=False, allow_nan=False)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text + "\n")


def init(d, customer_path, pitch_path, n=20, seed=None):
    if n not in (20, 100):
        raise PanelError("--n must be 20 (quick mode) or 100 (optional full mode)")
    try:
        customer = _read_json(customer_path)
    except FileNotFoundError:
        raise PanelError("no such file: %s" % customer_path)
    try:
        with open(pitch_path, encoding="utf-8-sig") as fh:
            pitch = fh.read().strip()
    except FileNotFoundError:
        raise PanelError("no such file: %s (write the pitch first: what you sell, the price, where)" % pitch_path)
    if not pitch:
        raise PanelError("the pitch is empty")
    if os.path.exists(_path(d, "panel.json")):
        state, cards = load_state(d)
        if (state["customer"], state["pitch"], state["n"]) != (customer, pitch, n) or (
                seed is not None and seed != state["seed"]):
            raise PanelError("panel already exists with different inputs; archive it or choose a new --dir")
        return cards
    if seed is None:
        seed = random.SystemRandom().randrange(1, 10 ** 6)
    cards = deal(customer, n, seed)
    _write_json(_path(d, "panel.json"), {"n": n, "seed": seed, "customer": customer, "pitch": pitch})
    _write_json(_path(d, "personas.json"), cards)
    os.makedirs(_path(d, "briefs"), exist_ok=True)
    os.makedirs(_path(d, "answers"), exist_ok=True)
    return cards


def load_state(d):
    try:
        return _read_json(_path(d, "panel.json")), _read_json(_path(d, "personas.json"))
    except FileNotFoundError:
        raise PanelError("no panel in %s: run init first" % d)


BRIEF = """You are one synthetic buyer scenario generated by a language model. You are not a real person and your response is not an interview, survey, observation, or empirical market evidence. Your task is to explore one plausible reaction to the offer, not to predict what real buyers will do.

=== WHO YOU ARE ===
{name}, {age}. {segment}. You earn about ${income:,} a year.
How you buy: {behaviour}. {behaviour_how}
{habit_line}The first thing that comes to mind when you hear an offer like this: "{objection}"
You are one of these people: {target}.
=== END ===

=== WHAT IS BEING OFFERED (you see it for the first time, the way a passer-by or a scroller would) ===
{pitch}
=== END ===

Decide as {name} would, with {name}'s money, habits and doubts, in a normal week. Do not be agreeable. Do not invent facts about the business beyond what is written above.

Return ONLY this JSON, without writing any files. The coordinator files it at {out}:
{{
  "id": "{id}",
  "buys": true or false,
  "purchases_first_month": how many times you would buy in the first month (0 if you would not buy),
  "reason_code": one of {reasons},
  "reason": "why, in one or two sentences, in your own voice",
  "objection": "the doubt that weighs most for you, in your own words",
  "would_change_my_mind": "the one thing that would flip your answer, or empty",
  "price_too_cheap": the price at which it would seem too cheap to be any good (a number),
  "price_cheap": the price at which it would feel like a bargain (a number),
  "price_expensive": the price at which it starts to feel expensive but you might still buy (a number),
  "price_too_expensive": the price at which you would not buy it at all (a number)
}}
"""


def write_briefs(d, wave=WAVE):
    if wave < 1 or wave > MAX_WAVE:
        raise PanelError("--wave must be between 1 and %d to bound concurrent subagents" % MAX_WAVE)
    state, cards = load_state(d)
    target = state["customer"]["target"]
    todo = []
    for c in cards:
        out = _path(d, "answers", c["id"] + ".json")
        if _answer_ok(out, c["id"]) is None:
            continue
        brief = BRIEF.format(pitch=state["pitch"], target=target, out=os.path.abspath(out),
                             habit_line=("Your day: %s.\n" % c["habit"]) if c.get("habit") else "",
                             reasons=" / ".join(REASONS), **c)
        bp = _path(d, "briefs", c["id"] + ".md")
        with open(bp, "w", encoding="utf-8") as fh:
            fh.write(brief)
        todo.append((c["id"], os.path.abspath(bp)))
    waves = [todo[i:i + wave] for i in range(0, len(todo), wave)]
    return waves


def _read_answer(path, pid):
    try:
        answer = _read_json(path)
    except FileNotFoundError:
        return None, "missing"
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None, "not valid JSON"
    return answer, _answer_problem(answer, pid)


def _answer_ok(path, pid):
    return _read_answer(path, pid)[1]


def _answer_problem(a, pid):
    if not isinstance(a, dict):
        return "answer must be a JSON object"
    missing = ANSWER_FIELDS - set(a)
    if missing:
        return "missing " + ", ".join(sorted(missing))
    if a.get("id") != pid:
        return "id is %r, expected %s" % (a.get("id"), pid)
    if not isinstance(a.get("buys"), bool):
        return "'buys' must be true or false"
    if a.get("reason_code") not in REASONS:
        return "reason_code %r is not one of %s" % (a.get("reason_code"), ", ".join(REASONS))
    if not isinstance(a["reason"], str) or not a["reason"].strip():
        return "'reason' must be a nonempty string"
    if any(not isinstance(a.get(key, ""), str) for key in ("objection", "would_change_my_mind")):
        return "'objection' and 'would_change_my_mind' must be strings when present"
    if "purchases_first_month" in a:
        count = _number(a["purchases_first_month"], whole=True)
        if count is None or count < 0 or (not a["buys"] and count != 0):
            return "'purchases_first_month' must be a finite nonnegative whole number (zero for a pass)"
    prices = []
    for key in PRICE_FIELDS:
        if key in a:
            price = _number(a[key])
            if price is None or price <= 0:
                return "'%s' must be a finite positive number" % key
            prices.append(price)
    if prices != sorted(prices):
        return "price thresholds must be in ascending order"
    return None


def save(d, pid, text):
    """File a buyer's OWN answer that it printed instead of writing. Never used to answer for a buyer."""
    _, cards = load_state(d)
    if pid not in {c["id"] for c in cards}:
        raise PanelError("no buyer %s on this panel" % pid)
    start = text.find("{")
    if start < 0:
        raise PanelError("no JSON object in the reply")
    try:
        decoder = json.JSONDecoder(parse_constant=_invalid_json_number, parse_float=_json_float)
        obj, _ = decoder.raw_decode(text[start:])
    except json.JSONDecodeError as e:
        raise PanelError("the reply's JSON does not parse: %s" % e)
    path = _path(d, "answers", pid + ".json")
    prob = _answer_problem(obj, pid)
    if prob:
        raise PanelError("%s's answer is not valid (%s); re-run its brief instead" % (pid, prob))
    _write_json(path, obj)
    return path


def check(d):
    _, cards = load_state(d)
    probs = []
    for c in cards:
        p = _answer_ok(_path(d, "answers", c["id"] + ".json"), c["id"])
        if p:
            probs.append((c["id"], p))
    return probs


# ── tally ───────────────────────────────────────────────────────────────────────
def _rate(rows):
    return (sum(1 for r in rows if r["buys"]) / len(rows)) if rows else 0.0


def tally(d):
    state, cards = load_state(d)
    rows, skipped = [], []
    for c in cards:
        path = _path(d, "answers", c["id"] + ".json")
        answer, problem = _read_answer(path, c["id"])
        if problem:
            skipped.append((c["id"], problem))
            continue
        rows.append({**answer, **c})
    if not rows:
        raise PanelError("no valid answers yet: run the briefs first (panel.py prompts)")

    def group(key):
        out = {}
        for r in rows:
            out.setdefault(r[key], []).append(r)
        return sorted(((k, len(v), _rate(v)) for k, v in out.items()), key=lambda t: -t[2])

    # income in thirds of the dealt range, so the bands mean the same thing every run
    incomes = sorted(r["income"] for r in rows)
    cut1, cut2 = incomes[len(incomes) // 3], incomes[2 * len(incomes) // 3]
    for r in rows:
        r["income_band"] = ("under $%s" % "{:,}".format(cut1)) if r["income"] < cut1 else (
            ("$%s and up" % "{:,}".format(cut2)) if r["income"] >= cut2 else "$%s to $%s" % ("{:,}".format(cut1), "{:,}".format(cut2)))

    no = [r for r in rows if not r["buys"]]
    yes = [r for r in rows if r["buys"]]

    def reasons(rs):
        out = {}
        for r in rs:
            out.setdefault(r["reason_code"], []).append(r)
        return sorted(((k, v) for k, v in out.items()), key=lambda kv: -len(kv[1]))

    def mean(vals):
        vals = [v for v in vals if v is not None]
        if not vals:
            return None
        total = sum(vals)
        if math.isfinite(total):
            return total / len(vals)
        # The sum can overflow even when the mean is representable.
        scale = max(vals)
        return scale * (sum(value / scale for value in vals) / len(vals))

    res = {
        "evidence_type": "synthetic_scenarios",
        "business": state["customer"]["business"], "seed": state["seed"], "dealt": len(cards),
        "answered": len(rows), "skipped": skipped, "buys": len(yes), "passes": len(no),
        "buy_rate": len(yes) / len(rows),
        "by_segment": group("segment"), "by_behaviour": group("behaviour"), "by_income": group("income_band"),
        "why_not": [(k, len(v), [r["reason"] for r in v[:2]], [r["id"] for r in v[:2]]) for k, v in reasons(no)],
        "why_yes": [(k, len(v), [r["reason"] for r in v[:2]], [r["id"] for r in v[:2]]) for k, v in reasons(yes)],
        "flip": [r["would_change_my_mind"] for r in no if (r.get("would_change_my_mind") or "").strip()],
        "purchases_first_month_per_buyer": mean([_number(r.get("purchases_first_month")) for r in yes]),
        "price_answers": sum(1 for r in rows if all(key in r for key in PRICE_FIELDS)),
    }
    return res


def results_md(res):
    pct = lambda v: "%.0f%%" % (v * 100)
    L = ["# Buyer panel: %s" % res["business"], ""]
    L.append("**%d scenario responses indicate buy / %d indicate pass** (%s) out of %d synthetic buyer scenarios. Seed %s, so the same cards can be dealt again."
             % (res["buys"], res["passes"], pct(res["buy_rate"]), res["answered"], res["seed"]))
    if res["skipped"]:
        L.append("")
        L.append("%d of %d buyers have no valid answer and are left out: %s." % (
            len(res["skipped"]), res["dealt"], ", ".join("%s (%s)" % s for s in res["skipped"][:10])))
    L.append("")
    L.append("These are model-generated scenarios, not customers or empirical market evidence.")
    L.append("Use them only to surface questions and objections to investigate with real buyers.")
    for title, key in (("By segment", "by_segment"), ("By buying behaviour", "by_behaviour"), ("By income", "by_income")):
        L += ["", "## %s" % title, "", "| group | scenarios | response share |", "| --- | ---: | ---: |"]
        for k, n, r in res[key]:
            L.append("| %s | %d | %s%s |" % (k, n, pct(r), "  (small group)" if n < 8 else ""))
    L += ["", "## Why they pass", "", "| reason | buyers | in their words |", "| --- | ---: | --- |"]
    for k, n, quotes, ids in res["why_not"]:
        L.append("| %s | %d | %s |" % (k, n, " · ".join('"%s" (%s)' % (q.replace("|", "/"), i) for q, i in zip(quotes, ids))))
    L += ["", "## Why they buy", "", "| reason | buyers | in their words |", "| --- | ---: | --- |"]
    for k, n, quotes, ids in res["why_yes"]:
        L.append("| %s | %d | %s |" % (k, n, " · ".join('"%s" (%s)' % (q.replace("|", "/"), i) for q, i in zip(quotes, ids))))
    if res["flip"]:
        L += ["", "## What would flip a no", ""]
        for f in res["flip"][:12]:
            L.append("- %s" % f)
    if res["purchases_first_month_per_buyer"] is not None:
        L += ["", "In these synthetic scenarios, generated respondents suggest **%.1f purchases** in the first month on average." % res["purchases_first_month_per_buyer"]]
    if res["price_answers"]:
        L += ["", "%d scenario responses gave all four price answers. Run the pricing tool on the answers folder; treat its output as a hypothesis, not market evidence." % res["price_answers"]]
    return "\n".join(L) + "\n"


def _publish_reports(result, markdown_path, json_path):
    markdown_path, json_path = map(os.path.realpath, (markdown_path, json_path))
    if os.path.normcase(markdown_path) == os.path.normcase(json_path) or (
            os.path.exists(markdown_path) and os.path.exists(json_path)
            and os.path.samefile(markdown_path, json_path)):
        raise PanelError("Markdown and JSON reports must use different files")

    markdown = results_md(result)
    with ExitStack() as staging:
        json_work = staging.enter_context(tempfile.TemporaryDirectory(
            prefix=".tally-", dir=os.path.dirname(json_path)))
        markdown_work = staging.enter_context(tempfile.TemporaryDirectory(
            prefix=".tally-", dir=os.path.dirname(markdown_path)))
        for path in (json_path, markdown_path):
            if os.path.exists(path) and not os.path.isfile(path):
                raise PanelError("report destination must be a file: %s" % path)

        pending_json = _path(json_work, "new")
        pending_markdown = _path(markdown_work, "new")
        _write_json(pending_json, result)
        with open(pending_markdown, "w", encoding="utf-8") as fh:
            fh.write(markdown)

        backup = None
        if os.path.exists(json_path):
            backup = _path(json_work, "previous")
            shutil.copy2(json_path, backup)

        # Publish both staged files, restoring the first if the second fails.
        os.replace(pending_json, json_path)
        try:
            os.replace(pending_markdown, markdown_path)
        except OSError:
            if backup is None:
                os.unlink(json_path)
            else:
                os.replace(backup, json_path)
            raise


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dir", default=os.path.join("founder", "panel"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init")
    i.add_argument("--customer", required=True)
    i.add_argument("--pitch", required=True)
    i.add_argument("--n", type=int, choices=(20, 100), default=20)
    i.add_argument("--seed", type=int)
    p = sub.add_parser("prompts")
    p.add_argument("--wave", type=int, choices=range(1, MAX_WAVE + 1), default=WAVE)
    sub.add_parser("check")
    sv = sub.add_parser("save")
    sv.add_argument("id")
    sv.add_argument("--reply-file", help="read a UTF-8 reply file instead of stdin")
    t = sub.add_parser("tally")
    t.add_argument("--out")
    sub.add_parser("status")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "init":
            cards = init(a.dir, a.customer, a.pitch, a.n, a.seed)
            st, _ = load_state(a.dir)
            print("dealt %d synthetic buyer scenarios (seed %s) into %s. Next: panel.py prompts --wave 3" % (len(cards), st["seed"], a.dir))
        elif a.cmd == "prompts":
            waves = write_briefs(a.dir, a.wave)
            n = sum(len(w) for w in waves)
            if not n:
                print("every buyer has a valid answer. Next: panel.py tally")
            else:
                print("%d synthetic buyer briefs in %d waves of at most %d. Launch one wave at a time:" % (n, len(waves), a.wave))
                for k, w in enumerate(waves, 1):
                    print("wave %d: %s" % (k, " ".join("%s=%s" % job for job in w)))
        elif a.cmd == "check":
            probs = check(a.dir)
            if not probs:
                print("all answers present and valid")
            for pid, prob in probs:
                print("%s: %s" % (pid, prob))
            return 1 if probs else 0
        elif a.cmd == "save":
            if a.reply_file:
                with open(a.reply_file, encoding="utf-8-sig") as fh:
                    reply = fh.read()
            else:
                reply = sys.stdin.read()
            print("saved %s" % save(a.dir, a.id, reply))
        elif a.cmd == "tally":
            res = tally(a.dir)
            out = a.out or _path(a.dir, "results.md")
            message = "%d scenario responses indicate buy / %d indicate pass (%.0f%%). Wrote %s" % (
                res["buys"], res["passes"], res["buy_rate"] * 100, out)
            if sys.stdout.encoding:
                message = message.encode(sys.stdout.encoding, errors="backslashreplace").decode(sys.stdout.encoding)
            _publish_reports(res, out, _path(a.dir, "results.json"))
            print(message)
        elif a.cmd == "status":
            _, cards = load_state(a.dir)
            probs = check(a.dir)
            missing = sum(problem == "missing" for _, problem in probs)
            invalid = len(probs) - missing
            print("Synthetic buyer panel: %d/%d valid answers; %d missing; %d invalid." % (
                len(cards) - len(probs), len(cards), missing, invalid))
    except (PanelError, OSError, ValueError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
