# The Founder skill pack for Codex

Eleven Codex skills that help founders evaluate and plan a business. Free under
the MIT license. Original frameworks, Python tools, the shared `founder/`
workspace contract, and author attribution are preserved.

See [the audit and verification report](AUDIT.md) for changes, exact prompts,
and the status of global installation and live Codex verification.

## Install globally on Windows

Run from this repository in PowerShell:

```powershell
python .\install_founder_skills.py --destination (Join-Path $HOME '.agents\skills')
```

The installer copies the eleven named folders into `$HOME/.agents/skills`.
It refuses to overwrite any existing skill folder, including a same-named one.
Resolve any reported collision manually before retrying. No execution-policy
changes are needed.

Codex discovers skills from supported skills directories and uses each folder's
`SKILL.md` name and description for discovery. See the [Codex skills guide](https://developers.openai.com/codex/skills)
and [OpenAI skill format documentation](https://developers.openai.com/api/docs/guides/tools-skills).

## Invoke a skill

Select a skill by name in Codex, or reference it in a prompt with its native
skill name, for example:

- `$founder-board` - review an idea through three published frameworks.
- `$founder-competitors` - research public competitors and cite every claim.
- `$founder-consumer` - run 20 synthetic buyer scenarios by default.
- `$founder-consumer` with a request for the optional 100-scenario mode.
- `$founder-pricing`, `$founder-offer`, `$founder-cfo`,
  `$founder-marketing`, `$founder-brand`, `$founder-ops`,
  `$founder-launch`, and `$founder-plan`.

The skills use the user's current project and retain the shared `founder/`
files and output contracts. Run them in this order, or individually:

```text
board -> competitors -> consumer -> pricing -> offer -> cfo -> marketing -> brand -> ops -> launch -> plan
```

## Native subagents and panel limits

The board uses exactly three independent Codex subagents. The consumer panel
runs one native subagent per brief in waves of at most three; it supports a
20-scenario quick run and an optional 100-scenario run. There is no nested
delegation. If the active Codex host does not expose native subagent
orchestration, the skill must disclose that and must not claim independent
agents ran.

To cap open subagent threads for a CLI session, launch it with
`codex -c agents.max_concurrent_threads_per_session=3`. The skill also instructs
the coordinator to limit active workers to three. See the
[Codex subagents guide](https://learn.chatgpt.com/docs/agent-configuration/subagents).

All panel answers are **synthetic model-generated scenarios**. They are not real
people, interviews, survey results, observations, empirical market evidence,
or a demand forecast. Use them only to surface questions to investigate with
real buyers. Never use their words as testimonials.

## Python tools (PowerShell)

The tools use the standard library only and work with Python 3.8 or newer. The
commands below assume the global installation path; adjust `$HOME` only if
you chose a different destination.

```powershell
python "$HOME/.agents/skills/founder-cfo/unit_economics.py" founder/numbers.json --out founder/cfo.md
$panel = "$HOME/.agents/skills/founder-consumer/panel.py"
python $panel --dir founder/panel init --customer founder/customer.json --pitch founder/pitch.md --n 20 --seed 7
python $panel --dir founder/panel prompts --wave 3
python "$HOME/.agents/skills/founder-pricing/van_westendorp.py" founder/panel/answers --price 6.50 --out founder/pricing-curve.md
python "$HOME/.agents/skills/founder-plan/compile.py" --dir founder
```

Choose `--n 100` only when the larger simulated panel is requested. The script
rejects other panel sizes and waves above three. Use `python` from the installed
Python environment on Windows.

Run the original and compatibility tests from the repository:

```powershell
python -m unittest discover -s tests -v
```

## Evidence and limits

Research claims need inline citations to the direct source. Prefer official
sources for current facts, prices, permits, regulations, and product details.
The board lenses summarize published books and are attributed in
`skills/founder-board/lenses.md`; board members never impersonate the authors.
Financial inputs, assumptions, and estimates remain labeled and traceable.
These skills do not provide financial, legal, tax, or trademark advice.

## Attribution and license

Created by Jake Schincariol, [opusjake.ai](https://opusjake.ai). The board's
lenses summarize published frameworks from Alex Hormozi's *$100M Offers*, Peter
Thiel and Blake Masters' *Zero to One*, and Walter Isaacson's *Steve Jobs*.
This project is not affiliated with those authors.

The original MIT license and 2026 copyright notice are preserved in
`LICENSE`.
