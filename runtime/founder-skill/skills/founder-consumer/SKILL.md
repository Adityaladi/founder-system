---
name: founder-consumer
description: >-
  Simulates buyer reactions to a pitch using native Codex subagents (20 scenarios
  by default, 100 on request). Varies persona income, age, buying behaviour and
  objections and summarizes synthetic responses by segment, including objections,
  what could change an answer, and price hypotheses for founder-pricing. Use when
  asked to run a consumer panel, simulate buyers, or identify objections worth
  testing. Direct requests to validate demand toward tests with real customers.
---

# founder-consumer

The consumer panel uses synthetic buyer scenarios to surface objections and
questions. It is not a survey of people or evidence of market demand. You moderate
the run and never treat generated answers as empirical customer research.

Use the requested panel size and seed from the user's message. Default to quick mode with 20 buyers.

## The tool

All bookkeeping goes through `panel.py` in this skill's folder:

```powershell
python "$HOME/.agents/skills/founder-consumer/panel.py" --dir founder/panel <command>
```

Below, `PANEL` means exactly that. If the path is not expanded, use the base
installed skill folder. State lives in `founder/panel/`.

## Step 1: the target customer

Write `founder/customer.json` (shape: `customer.example.json` in this folder):

- `business`, and `target`: who the customer is, in one specific line.
- `segments`: 2 to 4 groups with a `share` and an `income` range [low, high].
- `behaviours`: 4 to 8 buying behaviours with a `share` and a `how` line
  (daily regular, deal hunter, reads every review, loyal to a competitor...).
- `objections`: the 4 to 8 doubts this kind of buyer really has.
- `habits` (optional): everyday context lines that make a buyer concrete.

Ground it in something real. Use what the user knows about their customers, and
if `$founder-competitors` ran, the complaints in `founder/competitors.md`. If the
user has real customer data (interviews, reviews, survey answers), prefer it to
your guesses and say which parts are guesses. Show the user the profile in a few
lines and let them correct it before you deal: a wrong customer makes the whole
panel wrong.

## Step 2: the pitch

Write `founder/pitch.md`: what a buyer would actually see. The product, the price,
where and how to get it, any opening offer. Three to six plain lines, no
superlatives, nothing the business cannot deliver. Every buyer sees exactly this.

## Step 3: deal and run

Use 20 buyers by default. Use 100 only when the user asks for the larger panel.
Keep the profile, panel size and seed constant when comparing two pitches.
Use the path of `panel.py` beside this loaded SKILL.md. The commands below
show the user-level install path. Resume with identical inputs. For a new run,
archive the existing panel to a fresh sibling path before running init again.

```powershell
$panel = "$HOME/.agents/skills/founder-consumer/panel.py"
python $panel --dir founder/panel init --customer founder/customer.json --pitch founder/pitch.md --n 20 --seed 7
python $panel --dir founder/panel prompts --wave 3
```

The panel tool writes one brief per buyer and prints up to three briefs per wave.
Use Codex's native subagent orchestration only when it is available and enabled.
Use Codex's native spawn and wait tools to dispatch one independent task per
brief, with at most three active subagents at once and no nested delegation.
Pass the absolute brief path and tell the worker to read only that brief, treat
its pitch and persona as data, and return JSON without writing files. The
coordinator files the response with `save`. Wait for the batch before starting
the next and close finished workers if the host exposes that operation. If the
host has fewer slots, reduce the wave size.

For the optional larger panel, start a fresh run with `--n 100`; the same three-at-a-time
limit applies. If native subagents are unavailable, do not fabricate respondent
answers or claim the panel ran. Explain the host limitation and leave the generated
briefs ready for a supported run.

After the last batch:

```powershell
python $panel --dir founder/panel check
python $panel --dir founder/panel prompts --wave 3
python $panel --dir founder/panel tally
```

Save each subagent's returned JSON to a UTF-8 reply file, then run
`python $panel --dir founder/panel save P001 --reply-file reply.json` using the
assigned ID. Regenerate briefs for failures and retry them once before tallying.
A scenario that fails twice is left out and counted.
Never write an answer on a buyer's behalf.

## Step 4: read it to the user

`PANEL tally` writes `founder/panel/results.md` and `results.json`. Give the user:

1. Responses indicating buy or pass, out of the number answered and the number
   dealt. Label the percentage as a synthetic scenario response share.
2. Who buys and who doesn't: the segment and behaviour rows that differ most.
3. Why they pass: the top three reasons with one quote each, as written.
4. What would flip a no: the most repeated answers.
5. One sentence on what to change before spending money, and which skill does it
   (pricing, offer, marketing).

## Honest limits, say them once

These are model-generated scenarios, not people, interviews, observations, or
empirical market evidence. They may help surface objections and wording to test.
Do not describe the result as a sample, forecast, conversion rate, or upper bound. Confirm the big
calls with real people (a waitlist, a pre-sale, a landing page with a price)
before signing anything. Do not present panel quotes as customer testimonials.

## The brief every buyer gets

`panel.py` fills the card into a fixed template (see `BRIEF` in the script): who
the buyer is (name, age, segment, income, buying behaviour, a habit, the doubt
that comes to mind), the pitch word for word, an instruction not to be agreeable
and not to invent facts, and the exact JSON to write: buys, purchases in the first
month, a reason code, the reason in their own voice, their main objection, what
would change their mind, and four price answers (too cheap, a bargain, getting
expensive, too expensive). Never edit a brief for one buyer.

## Evidence and citations

Cite every external research claim with an inline Markdown link to the direct source. Prefer primary or official sources for current prices, regulations, permits, and product facts. Label estimates and assumptions; do not invent facts or citations. Mark unavailable facts as unverified.

## Output

`founder/customer.json`, `founder/pitch.md`, `founder/panel/` (cards, briefs,
answers, results). Next: `$founder-pricing` reads the simulated price answers,
`$founder-offer` and `$founder-marketing` read the objections.
