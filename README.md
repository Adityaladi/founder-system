# Founder System

**A founder’s toolkit for testing an idea, modeling the business, and reviewing the evidence before making a commercial decision.**

*G-RC3 · Inactive release candidate · Local Python tools*

[Quick start](#quick-start) · [Codex onboarding](#codex-onboarding) · [Example workflow](#example-workflow) · [Skill catalogue](#skill-catalogue) · [Verification](#verification-and-limits)

Founder System brings together three views of the same business idea.

- **Customer and market hypotheses.** Explore competitors, offers and pricing, and use a seeded synthetic panel to surface objections worth investigating.
- **Unit economics.** Put price, costs, volume and capacity into a repeatable calculation. See how assumptions affect margin, break-even and cash requirements.
- **Commercial evidence.** Review evidence and independent attestations through a separate gate. Profitability and synthetic demand remain distinct from commercial readiness. A ready result carries no engineering, spending or release authority.

## Quick start

Use trusted Python 3.11 from the repository root. These offline commands work in PowerShell and Linux shells and require only the Python standard library.

```sh
python -B tests/verify_publication.py --snapshot
python -I -S -B runtime/integration/founder_run.py preflight --reference-root runtime
python -I -S -B runtime/integration/founder_run.py tool founder-cfo --reference-root runtime -- examples/studio-slot/numbers.json
```

The last command calculates the economics of a fictional rehearsal-room rental. Continue with the [Studio Slot example](examples/studio-slot/README.md) or run the [offline test suite](docs/VERIFICATION.md).

## Codex onboarding

The adapters are in [`runtime/.agents/skills/`](runtime/.agents/skills) alongside [`runtime/AGENTS.md`](runtime/AGENTS.md). Codex looks for repository skills from its working directory up toward the repository root. For an approved native session, use `runtime/` as the working directory so the project-local adapters and runtime instructions are in scope. Keep the packaged layout together. [Codex skill discovery](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills) · [Project instructions](https://learn.chatgpt.com/docs/agent-configuration/agents-md#how-codex-discovers-guidance)

Before opening a native session, run the following from `runtime/`:

```sh
python -I -S -B integration/founder_run.py preflight --reference-root .
python -I -S -B integration/founder_run.py verify founder-cfo --reference-root .
```

Preflight checks the pinned policy and all twelve identities. The second command returns the original CFO manifest. Its directory is the base for relative resources. In an approved Codex CLI session, use `/skills` to check the list and confirm that the selected adapter is from this project's `runtime/.agents/skills/` before invoking it, for example with `$founder-cfo`. Let the adapter verify and load the invoked manifest, and route supported Python tools through the isolated runner. [Codex skill invocation](https://learn.chatgpt.com/docs/build-skills#how-chatgpt-and-codex-use-skills)

**What was verified.** G-RC3’s offline preflight verified all twelve project-local identities and their pinned resources. Historical G-RC1 evidence separately records successful native Codex metadata discovery of all twelve identities. Native discovery was not rerun on the public G-RC3 snapshot, and native model execution on G-RC3 remains unverified. [Verification record](docs/VERIFICATION.md#codex-discovery-and-execution)

## Example workflow

[Studio Slot](examples/studio-slot/README.md) is a fictional business offering hourly rehearsal-room rentals.

| Step | What a founder does | Result |
| --- | --- | --- |
| Frame the offer | Read the [pitch](examples/studio-slot/pitch.md) and [customer assumptions](examples/studio-slot/customer.json). Identify which assumptions are worth testing with musicians. | A starting hypothesis for customer research |
| Explore objections | Initialize and inspect the seeded `founder-consumer` panel. The documented run creates 20 synthetic buyer scenarios and starts with zero answers. | Fictional scenarios for refining interviews |
| Model the economics | Run `founder-cfo` on the [invented costs and volume](examples/studio-slot/numbers.json). Use the inputs to discuss what the business would need to cover its costs. | An assumption-driven unit economics model |
| Review readiness | Run the commercial gate on the example. It returns exit code 1 because the commercial evidence case is absent. | A blocked assessment that identifies missing evidence |

## Upstream and Founder System

| Layer | What it contains |
| --- | --- |
| Original Founder Skill | Jake Schincariol’s eleven business-planning skills and their original framework material, examples and Python tools. [Upstream project](https://github.com/Jakeschincariol/founder-skill) |
| Founder System | Project-local Codex adapters, hash-pinned dispatch and preflight, the `founder-validation` extension and commercial gate, plus G-RC3 consumer panel hardening and portable offline verification. |
| Research | V0.3-F, documented separately as [inactive offline research](research/v0.3-f/README.md). |

Jake Schincariol’s original Founder Skill remains MIT-licensed. Aditya Shailesh Ladi licenses the Founder System contributions he has rights to license under MIT. The [root license](LICENSE), [third-party notices](THIRD_PARTY_NOTICES.md) and [rightsholder declaration](PUBLICATION_AUDIT.md#licensing) record the scope and attribution.

## Skill catalogue

| Skill | Purpose |
| --- | --- |
| `founder-board` | Evaluate the idea through three attributed business lenses |
| `founder-competitors` | Map competitors and substitutes |
| `founder-consumer` | Create and tally a seeded synthetic buyer panel |
| `founder-pricing` | Summarize price sensitivity with Van Westendorp thresholds |
| `founder-offer` | Develop the offer and its terms |
| `founder-cfo` | Calculate margins, break-even and runway assumptions |
| `founder-marketing` | Plan channels, messaging and acquisition |
| `founder-brand` | Draft positioning, voice and identity direction |
| `founder-ops` | Plan operations, capacity and dependencies |
| `founder-launch` | Sequence launch activities |
| `founder-plan` | Compile findings and surface unresolved assumptions |
| `founder-validation` | Assess a bounded commercial case from evidence and review |

## Verification and limits

All 44 runtime files match the accepted G-RC3 bytes. Windows Python 3.11.7 passed 155 tests with two symlink skips. Independent Linux Python 3.13.5 passed 156 tests with one Windows-specific skip. Together the two runs covered all 157 public tests. The hosted Python 3.11 CI matrix remains unverified. [Detailed results](docs/VERIFICATION.md)

Use a trusted reference tree with exclusive access to case and output files during execution. Consumer panel reports are replaced atomically one file at a time, with rollback for a failed second replacement under the tested conditions. The pair retains an interruption window between replacements. [Execution and durability limits](docs/VERIFICATION.md#durability-and-execution-boundaries)

[Changelog](CHANGELOG.md) · [Roadmap](ROADMAP.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Publication audit](PUBLICATION_AUDIT.md)
