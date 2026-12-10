# Codex first-use guide

Start with the [README’s read-only CFO example](../README.md#codex-onboarding). Use the prompts below one at a time. Some full workflows create files under the founder project’s `founder/` folder. Use a separate, explicitly authorized project location for those outputs, outside the pinned `runtime/` tree. Keep personal records and credentials out of agent-readable folders. Use minimal, redacted evidence for reviews.

## Founder prompts

Replace bracketed text with your own details. These prompts follow the packaged skill contracts. See the [verification record](VERIFICATION.md#codex-discovery-and-execution) for the scope of the reported trial.

| Goal | Paste into Codex | What you need |
| --- | --- | --- |
| Evaluate a new idea | `$founder-board Evaluate [offer and price] for [customer] in [market]. Ask for missing essentials, then give me the board vote and the conditions behind it.` | Native subagents for the full three-lens board |
| Challenge assumptions | `$founder-board Pressure-test [idea]. Rank what could kill it, name the assumptions behind each risk, and tell me what evidence would change the vote.` | Native subagents for the full board. If unavailable, request a labeled single-agent review. |
| Research competitors | `$founder-competitors Map direct rivals, indirect rivals, and substitutes for [offer] in [market]. Link comparable prices and recurring complaints to public sources.` | Access to external public sources |
| Explore customer objections | `$founder-consumer Run the 20-scenario quick panel on [pitch and target customer]. Check the profile with me first. Summarize objections as synthetic hypotheses to test with real customers.` | Native subagents for simulated responses |
| Evaluate pricing | `$founder-pricing Use [panel answers or survey CSV], competitor prices, and CFO costs to suggest two prices to test. Explain margin and break-even at each. Flag missing inputs.` | Price responses and CFO inputs. External research if comparable prices are missing. |
| Calculate business economics | `$founder-cfo Use [numbers.json] to calculate contribution per sale, daily break-even, first-year operating profit, and cash needed. Show how the results change if sales are lower.` | An existing input file and the local Python tool |
| Design a paid-demand experiment | `$founder-validation Draft a paid test for [offer, price, customer, and market]. Propose eligibility, sampling, dates, minimum sample, success count and rate, and a spend ceiling for my review. Stop at the draft.` | Agree on scope and thresholds before testing. Contacting customers, charging, publishing, or spending requires separate authorization. |
| Review existing commercial evidence | `$founder-validation Run the gate with founder directory [absolute path] and case directory [absolute path]. Report the state, blockers, and review readiness. Use only the recorded evidence and reviews.` | Real redacted records and independently supplied human reviews for readiness |
| Compile a business plan | `$founder-plan Compile [existing founder artifacts]. Use the calculator’s verdict, list missing sections, and distinguish projections and simulated responses from real evidence.` | Existing artifacts and the local Python tool |

## Troubleshoot the first run

| If you see this | What to do |
| --- | --- |
| Python or Codex is missing | Install trusted Python 3.11 or the Codex CLI as needed. Open a new terminal and check `python --version` or `codex --version`. The offline examples need Python only. |
| A path cannot be found or a project-local skill is missing | Open the checkout root for the offline examples. For Codex, enter `runtime/`, run preflight there, and start Codex from that same folder. Stop if preflight fails. Check that the checkout still includes `runtime/AGENTS.md` and `runtime/.agents/skills/`. |
| Two skills share the same name | Open `/skills`, then select the entry from this checkout’s `runtime/.agents/skills/` in the `$` picker. If you cannot confirm the path, use the offline example. |
| The host cannot run or approve the Python command | Keep the session’s permission policy and run the [offline calculator](../README.md#quick-start) or the [local gate example](../examples/studio-slot/README.md#check-commercial-readiness-with-absolute-paths) in your terminal. A command denied by the host is an execution blocker. |
| Native subagents are unavailable | Request a labeled single-agent review for `founder-board` and leave the board vote incomplete. For `founder-consumer`, stop at the scenario briefs. The local panel tool can prepare scenarios and report progress, while completed responses require a supported host. |
| The gate says `Path traversal rejected` | From `runtime/`, pass quoted absolute founder and case paths without `..` components. Use an ordinary checkout path without symlink or junction ancestors. [Copyable absolute-path examples](../examples/studio-slot/README.md#check-commercial-readiness-with-absolute-paths) |
| The integrated gate exits with code 1 | Read the JSON blocker. For Studio Slot, `UNVALIDATED` with `Missing scope.json` is expected. For other failures, use the actual blocker to distinguish incomplete evidence from a command or path problem. |
| Your calculator uses USD | The legacy calculator supports the USD Studio Slot example. The integrated G-RC3 commercial gate supports INR only for scoped cases. The [five-case demo](../examples/studio-slot/README.md#commercial-validation-demo) uses a separate fictional INR forecast. |

[Python downloads](https://www.python.org/downloads/) · [Codex CLI setup](https://learn.chatgpt.com/docs/codex/cli#get-started-with-codex-cli) · [Codex CLI permissions flags](https://learn.chatgpt.com/docs/developer-commands?surface=cli#global-flags) · [Project-local skill discovery](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills)
