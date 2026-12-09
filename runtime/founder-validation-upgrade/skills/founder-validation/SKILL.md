---
name: founder-validation
description: Evidence-based commercial validation and engineering-review readiness for a priced business idea. Use when deciding whether to invest engineering resources, reviewing demand experiments, assessing commercial evidence, or checking business assumptions. Does not replace the eleven founder skills, real research, human approvals, or project-specific product and release gates.
---

# Founder validation

Use the existing founder-board, founder-competitors, founder-consumer, founder-pricing, founder-offer, founder-cfo, founder-marketing, founder-brand, founder-ops, founder-launch and founder-plan skills as before. Their outputs are inputs to this process, not approvals. Do not invoke every skill automatically: choose only what the current evidence gap needs. A 20-buyer exploratory panel is optional; use a larger panel only if the user explicitly wants it and the extra calls are justified. Simulated buyer results never establish demand or actual conversion.

## Workflow

1. Identify the exact proposed offer, price, customer, geography and unit. Get human approval for scope; write `founder/validation/scope.json` (or a separate case directory per materially different offer). Do not fabricate facts or change approved scope.
2. Extract material claims from existing founder research. Record sources, limitations and owners; label AI simulations and estimates as hypotheses. Create a bounded paid-demand experiment with the user; agree on eligibility, sampling method, price, dates, minimum sample, minimum success count and rate, spend ceiling and rationale **before** running it. Do not contact, charge, publish, launch or spend without separate explicit authorization. A waitlist or interview may be useful discovery, not paid-demand proof. Do not force a free pilot to monetize prematurely: keep its project-specific approval intact; this commercial gate may remain incomplete.
3. Have the human reviewer record actual redacted experiment evidence and net-paid unique successes. No real results means stop at hypothesis. Do not invent payment records, sample sizes, timestamps, hashes or approvals. Preserve rejected, missing and contradictory results; never rerun until success and discard the failures. Archive an old case before materially changing scope or criteria.
4. Run the existing CFO tools. Record independently reviewed, evidence-backed scenario assumptions including recurring costs, acquisition, support and taxes where relevant. Reconcile base/downside inputs with the CFO outputs. This extension uses a simple monthly model and conservative three-month downside cash floor, not a complete financial forecast. It cannot replace SaaS cohort/retention, multi-product, working capital, tax or runway analysis. A free product may require a different monetization validation design.
5. Maintain `assumptions.json`: demand, acquisition, cost, feasibility, constraints and any other material assumptions in those categories. Record criticality, supporting/contradicting evidence, owner and limitations. If a critical claim is unknown or contradicted, keep it unresolved. Have a separate actual human review the source artifacts and financial assumptions. Record an explicit review against the snapshot digest only after that person has reviewed the evidence. The agent must not supply human attestations on its own.
6. Run the validator (resolve the script relative to this skill, use the current project root):

```text
python <skill-directory>/validate.py --dir founder/validation
python <skill-directory>/validate.py --dir founder/validation --check
```

For current decisions use the actual system date. `--as-of` is only for replay/test fixtures and never current approval. Report state, blockers, checks and snapshot. Re-evaluate on every material scope/evidence change. Never use legacy `founder-plan`'s Profitable label, an AI panel or a zero exit code as authority to spend/build/deploy. `COMMERCIAL_REVIEW_READY` means ready for founder review, not approved. Separate discovery, prototype, engineering, security, rights, privacy, budget and launch approval gates remain in force. Every report explicitly sets `engineering_authorized` to false.

See README.md at the extension root for schemas and integration tests. Keep raw personal and financial records outside agent-readable workspaces; use minimal redacted aggregates. Do not commit evidence or secrets. If human verification, real data, or a required integration is missing, report the blocker.
