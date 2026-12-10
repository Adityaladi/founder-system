# Founder System

**Know what is worth building.**

Research business ideas, challenge assumptions, model the economics, and identify what you need to learn from real customers before investing.

[![Offline regression](https://github.com/Adityaladi/founder-system/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Adityaladi/founder-system/actions/workflows/ci.yml)

[Try the offline calculator](#quick-start) · [Explore five validation outcomes](#see-commercial-validation-in-action) · [Use Founder System in Codex](#codex-onboarding)

Clone the [GitHub repository](https://github.com/Adityaladi/founder-system), keep the folder layout intact, and open a terminal in the checkout root, where this README lives. Use trusted Python 3.11 available as `python`. The two offline examples need only the Python standard library.

## Quick start

How many bookings would a $28-per-hour rehearsal room need to cover its costs? Run the Studio Slot calculator from the checkout root.

```sh
python -I -S -B runtime/integration/founder_run.py tool founder-cfo --reference-root runtime -- examples/studio-slot/numbers.json
```

With the fictional inputs, Studio Slot breaks even at **two booked room-hours per day** and projects **$14,448 in first-year operating profit**. The report also shows how price, volume, and cost changes affect the forecast. [Studio Slot walkthrough](examples/studio-slot/README.md)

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

All five forecasts are `Profitable`. Simulated buyer responses help frame questions. Recorded paid results, costs, and independent human reviews help determine commercial review readiness. Even a qualifying paid test can leave costs, cash needs, and operating assumptions unresolved. Readiness means a human can review the case. Investment, building, deployment, and launch require separate authorization. The offline calculator uses the USD example. The integrated commercial gate supports INR only, so the five-case demo uses fictional INR inputs. [Commercial validation walkthrough and raw JSON](examples/studio-slot/README.md#commercial-validation-demo)

## Codex onboarding

Codex CLI is the intended native integration. Use it in a session approved for this project. The skills are already in the checkout. [Install and sign in to Codex CLI](https://learn.chatgpt.com/docs/codex/cli#get-started-with-codex-cli)

1. From the checkout root, enter `runtime/` and run the required offline preflight.

   ```sh
   cd runtime
   python -I -S -B integration/founder_run.py preflight --reference-root .
   ```

2. After preflight passes, stay in `runtime/` and start a read-only Codex session with on-request approval. This puts the [project instructions](runtime/AGENTS.md) and [local skills](runtime/.agents/skills/) in scope.

   ```sh
   codex --sandbox read-only --ask-for-approval on-request
   ```

3. In Codex, use `/skills` to find `founder-cfo`. In the `$` skill picker, select the entry from this checkout’s `runtime/.agents/skills/` if more than one appears. Send this prompt with that skill selected.

   > $founder-cfo Run the packaged calculator on `../examples/studio-slot/numbers.json`. Explain the break-even point and projected first-year operating profit in chat. Leave the files untouched.

Preflight checks all twelve packaged identities offline. A controlled Windows Codex trial reported success with CFO and validation. Independent verification of the trial traces and native discovery of all twelve skills are still pending. Claude Code and OpenCode are unsupported and unverified. [Ready-to-use founder prompts and troubleshooting](docs/CODEX_ONBOARDING.md) · [Verification record](docs/VERIFICATION.md#codex-discovery-and-execution)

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
