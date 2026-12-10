# Release notes

## Founder System v0.2-g-rc3

The first public pre-release helps founders model a business idea and review the evidence before investing. It is based on the accepted G-RC3 maintenance runtime. [GitHub pre-release](https://github.com/Adityaladi/founder-system/releases/tag/v0.2-g-rc3)

- Twelve project-local adapters connect eleven upstream-derived Founder skills and the Founder System validation extension.
- Trusted Python dispatch verifies pinned instructions and tooling before running local commands.
- The commercial gate separates validation evidence, legacy profitability and activity permissions.
- Consumer panel handling validates finite inputs and publishes staged per-file reports with tested rollback for a failed second replacement.

Hosted CI on Python 3.11.7 passed all 157 tests on Windows and 156 on Ubuntu, with one Windows-only skip. Both jobs verified all 44 runtime hashes and all twelve skill identities through offline preflight. [GitHub Actions run](https://github.com/Adityaladi/founder-system/actions/runs/48392327212) · [Verification record and historical results](VERIFICATION.md)

Codex is the intended native integration. Native discovery and model execution remain unverified for this pre-release. Claude Code and OpenCode integrations are unsupported and unverified. V0.3-F remains [inactive offline research](../research/v0.3-f/README.md).

Start with the [offline quick start](../README.md#quick-start), [Codex onboarding](../README.md#codex-onboarding) or [Studio Slot example](../examples/studio-slot/README.md).
