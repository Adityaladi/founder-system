# Founder System

**Know what is worth building.**

Research business ideas, challenge assumptions, model the economics, and identify what you need to learn from real customers before investing.

[![Offline regression](https://github.com/Adityaladi/founder-system/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Adityaladi/founder-system/actions/workflows/ci.yml)

- Size up competitors, sharpen your offer, and find pricing questions worth testing.
- Work out what each sale contributes, how much you need to sell to break even, and how lower sales or higher costs change the plan.
- Plan a small real-world test and see what evidence is still missing before a commercial decision.

## From assumptions to evidence

A simulated customer can suggest an objection to investigate. A profit projection tells you what happens if your price, costs, and sales assumptions hold. Actual interviews, cost quotes, and completed paid tests provide different kinds of evidence. An interview can help explain a customer’s problem. A recorded paid test can show whether eligible customers actually paid at the tested price.

`founder-validation` helps you define what a paid test should prove and check the recorded results, financial assumptions, and independent human reviews. It shows what is missing and whether the case is ready for commercial review. Readiness means a human can review the case and decide what happens next. Spending, building, and launching require separate authorization.

## Example workflow

[Studio Slot](examples/studio-slot/README.md) is a fictional rehearsal-room rental at $28 per hour.

1. **Frame the offer.** Identify competing rehearsal spaces and questions to ask musicians about room size, transit, and availability. The bundled panel generates 20 fictional buyer scenarios to help refine those questions.
2. **Model the economics.** With the sample inputs, Studio Slot needs to book two room-hours per day to break even. Use that target to ask what occupancy seems realistic and what a paid booking test should measure.
3. **Review the evidence.** The sample projects a first-year operating profit of $14,448. Its commercial readiness check returns `UNVALIDATED` because there is no evidence case. Actual paid bookings and cost quotes would give a founder evidence to submit for independent review.

## Quick start

Clone the repository and open a terminal in its root folder. With trusted Python 3.11 available as `python`, run the sample.

```sh
python -I -S -B runtime/integration/founder_run.py tool founder-cfo --reference-root runtime -- examples/studio-slot/numbers.json
```

The command prints the fictional business’s margin, break-even point, first-year projection, and sensitivity to price, sales volume, and costs. It works offline with the Python standard library and needs no Codex session or API key. Try the [full Studio Slot walkthrough](examples/studio-slot/README.md) for the fictional panel and the expected blocked readiness check.

## See commercial validation in action

Run all five Studio Slot cases offline from the repository root. The demo replays the actual gate on a fixed fictional timeline for illustration.

```sh
python -I -S -B examples/studio-slot/commercial_demo.py
```

| Fictional case | Observed validation state | Commercial review |
| --- | --- | --- |
| A. Forecast only | `UNVALIDATED` | Blocked |
| B. Exploratory evidence and a registered test | `HYPOTHESIS_SUPPORTED` | Blocked |
| C. 3 of 20 groups paid, below the threshold | `PIVOT_OR_REJECT` | Blocked |
| D. 5 of 20 paid, with financial review still to do | `DEMAND_VALIDATED` | Blocked |
| E. Paid test, cost records, and review fixtures complete | `COMMERCIAL_REVIEW_READY` | Ready |

```text
E | COMMERCIAL_REVIEW_READY | gate: ready | forecast: Profitable | engineering: false
  Paid test, cost records and review fixtures complete.
  Next: Take the case to a human decision-maker.
```

All five forecasts are `Profitable`. Simulated buyer responses help frame questions and cannot establish paid demand. Even a qualifying paid test can leave costs, cash needs, and operating assumptions unresolved. Readiness means a human can review the case. Investment, building, deployment, and launch require separate authorization. The [commercial validation walkthrough](examples/studio-slot/README.md#commercial-validation-demo) explains the cases, the expired-review check, and how to view the raw JSON.

## Codex onboarding

Codex CLI is the intended native integration for this pre-release. Claude Code and OpenCode integrations are unsupported and unverified in this release. The skills are included in the checkout for project-local discovery.

1. Keep the checkout layout intact. From the repository root, change to `runtime/` and run the offline preflight.

   ```sh
   cd runtime
   python -I -S -B integration/founder_run.py preflight --reference-root .
   ```

2. After preflight passes, start Codex CLI with `runtime/` as the working directory in an approved native session. This puts the [project instructions](runtime/AGENTS.md) and [local skills](runtime/.agents/skills/) in scope.
3. Use `/skills` to find the project’s `founder-cfo` entry. Select the one from `runtime/.agents/skills/` if you have a same-named skill elsewhere. A first prompt could be “`$founder-cfo` Use `../examples/studio-slot/numbers.json` and explain what has to be true for this business to break even.”

Preflight checks the twelve packaged skill identities and their pinned resources offline. Native discovery and end-to-end execution remain unverified for this pre-release. [Codex skill discovery and invocation](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills) · [Verification record](docs/VERIFICATION.md#codex-discovery-and-execution)

## Skill catalogue

| Skill | What it helps you do |
| --- | --- |
| `founder-board` | Challenge the idea through three business frameworks and surface the biggest risks |
| `founder-competitors` | Research competitors, substitutes, and their pricing |
| `founder-consumer` | Explore likely objections with fictional buyers |
| `founder-pricing` | Estimate a price range to test from buyer price-sensitivity responses |
| `founder-offer` | Shape the offer and its terms around customer objections |
| `founder-cfo` | Calculate margins, break-even volume, and cash needs from your inputs |
| `founder-marketing` | Plan messaging, channels, and a launch campaign |
| `founder-brand` | Develop brand names, voice, and identity direction |
| `founder-ops` | Plan staffing, suppliers, capacity, and operating routines |
| `founder-launch` | Plan a small real-world test and sequence launch activities |
| `founder-plan` | Compile a business plan and calculate a profitability verdict from its inputs |
| `founder-validation` | Check the evidence, identify gaps, and assess whether the case is ready for human review |

## What Founder System adds

Founder System carries forward Jake Schincariol’s eleven Founder skills and adds `founder-validation`, project-local Codex adapters, and a runner that checks packaged instructions and tools before using them. It also tightens consumer-panel input checks and improves recovery from some report-writing failures. [Original Founder Skill](https://github.com/Jakeschincariol/founder-skill) · [Release notes](docs/RELEASE_NOTES.md)

## Verification, limits, and attribution

For the [v0.2-g-rc3 pre-release](https://github.com/Adityaladi/founder-system/releases/tag/v0.2-g-rc3), hosted Python 3.11.7 CI passed 157 tests on Windows and 156 on Ubuntu, with one Windows-only check skipped on Ubuntu. Both jobs verified all 44 pinned runtime files and passed offline preflight for all twelve project-local skills. [GitHub Actions run](https://github.com/Adityaladi/founder-system/actions/runs/48392327212) · [Detailed verification and limits](docs/VERIFICATION.md)

Jake Schincariol’s original Founder Skill is MIT-licensed. Aditya Shailesh Ladi licenses the Founder System contributions he has rights to license under MIT. [License](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)

## Project documentation

[Validation case format](runtime/founder-validation-upgrade/README.md) · [Changelog](CHANGELOG.md) · [Roadmap](ROADMAP.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Publication audit](PUBLICATION_AUDIT.md)
