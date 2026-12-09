# Founder Validation extension 0.1.0

An additive candidate for the existing Codex port of Founder Skill. No original files are included or replaced. No API, network calls, external dependencies, installation side effects, writes to evidence, or global configuration changes. Python 3.8+ intended; tested in the actual container version recorded below, not yet Windows/Codex. Existing skills and `founder/` files remain authoritative for their original workflows. The new `founder-validation` skill is a separate commercial gate, not a substitute for the CFO tools or product-specific controls.

## Status and safe integration

Run `python -m unittest discover -s tests -v` from this extension root. Then follow `CODEX_INTEGRATION.md` in the actual existing port. Do not activate until original baseline tests pass unchanged and the integrated new tests pass. Keep the original 11 skills, Python tools, license, attribution, installer and existing docs. Check skill discovery, actual live execution, token usage and native Windows behavior separately. The initial implementation makes no changes to any of them. No upstream source code is included in this extension.

## What the gate means

| State | Meaning |
|---|---|
| UNVALIDATED | Missing scope/plan or malformed, changed, stale or inconsistent inputs |
| HYPOTHESIS_SUPPORTED | Scoped exploratory evidence and a registered plan; no qualifying paid test yet |
| PIVOT_OR_REJECT | Adequately sampled real test missed the registered minimums; reconsider, don't discard result |
| DEMAND_VALIDATED | Recorded paid test clears its thresholds; commercial assumptions, cash or review may still be missing |
| COMMERCIAL_REVIEW_READY | All machine checks passed and a separate human review is attested for the exact snapshot |

No state authorizes engineering or spending. `--check` returns 0 only for the last state; normal invocation prints JSON even on blocked cases. This does NOT establish authenticity, representativeness, actual independent identity, or causal proof. Digests detect changes, not falsified source content. Human review must compare records with genuine source systems and confirm chronology (timestamps in JSON are self-attested, not cryptographic time stamps). Never treat fixture data as real. Scope-specific legal, risk, privacy, rights, finance and product-release requirements still apply.

## Data contract (schema version 1)

All files below are UTF-8 JSON objects with `"schema_version": 1`. Use dates `YYYY-MM-DD`, actual ISO-style three-letter currency codes, integer currency minor units (e.g. INR 10000 = ₹100), non-negative integer quantities. All hash fields are lowercase SHA-256 of the **raw file bytes**, so changes including formatting invalidate dependent records. Use `python -c "import hashlib,pathlib; print(hashlib.sha256(pathlib.Path('PATH').read_bytes()).hexdigest())"` or PowerShell `(Get-FileHash -Algorithm SHA256 PATH).Hash.ToLowerInvariant()`.

The directory defaults to `founder/validation/`, separate from legacy outputs. Add a new case directory for each materially distinct offer or experiment; retain archived versions in a protected location. Keep evidence minimized and redacted. No live credentials, private patient data or personal payment details. The validator is read-only, accepts bounded files only (16 MiB each), rejects duplicates, unsafe relative paths, and symlinks within the case. Use a trusted local directory with no concurrent writers. Do not use as a security sandbox.

| File | Required fields (besides schema_version) |
|---|---|
| scope.json | idea_id, customer, problem, offer, market, unit, currency, price_minor (>0) |
| plan.json | scope_sha256, approved_on, starts_on, ends_on, approved_by, sampling_method, metric (`paid_customer`, `paid_pilot`, `paid_preorder`), min_eligible, min_successes, min_rate_bps (1..10000), budget_minor, threshold_rationale, max_evidence_age_days, hypothesis_evidence (array of artifact refs) |
| results.json | plan_sha256, completed_on, metric, currency, price_minor, reviewed_by, limitations, kind (`real_world`), unique_eligible_and_net_paid (true after actual verification), eligible, successes, spent_minor, evidence (array) |
| economics.json | scope_sha256, results_sha256, reviewed_on, reviewed_by, limitations, currency, startup_minor, available_cash_minor, required_reserve_minor, scenarios (base and downside), evidence (array) |
| assumptions.json | scope_sha256, results_sha256, economics_sha256, reviewed_on, reviewed_by, entries (array) |
| review.json | snapshot_sha256 (from validator after all preceding checks), reviewed_on, reviewed_by (separately identified human), decision (`recommend_engineering_review`), verified_real_evidence, verified_financial_assumptions, checked_material_contradictions (each true after genuine review), limitations |

### Artifact reference

`{"path":"evidence/REDACTED_FILE", "sha256":"ACTUAL_DIGEST", "kind":"ACTUAL_KIND", "observed_on":"ACTUAL_DATE", "source":"Actual provenance / reference"}`. Never substitute placeholders or fabricate proof. Hypothesis kinds: public_research, customer_interview, simulation, founder_observation. Result kinds: redacted_payment_record or corresponding redacted_paid_pilot/redacted_paid_preorder. Economics kinds: redacted_invoice, supplier_quote, actual_operating_cost, redacted_payment_record, approved_budget. Result evidence must fall within the registered test window and the freshness limit. All reviewed artifacts must be current and no later than their associated review. Use source metadata and human verification for meaning, ownership, and accuracy; the engine cannot inspect whether text is genuine.

### Financial scenarios

`scenarios` must contain only `base` and `downside`, each with `monthly_units`, `variable_per_unit_minor`, `fixed_monthly_minor`, `monthly_capacity`. Scope price is fixed for both scenarios. Downside cannot increase volumes/capacity or decrease costs, and must differ from base. Base unit contribution and operating profit, plus downside unit contribution, must be positive. Available cash must cover startup + reserve + three months of downside operating loss (or base if larger). The three-month floor is an initial conservative design choice, not a sufficient runway guarantee. Add full cash flow, sensitivity, retention and tax analysis with existing CFO tools and reviewed external evidence; the simple gate does not calculate a price stress or working capital. No automatic projection from simulated conversion rates.

### Assumption register

Each entry requires id, category, claim, owner, limitations, critical (boolean), status (`supported`, `unknown`, `contradicted`), evidence (array; required for supported or contradicted). Five critical categories must appear: demand, acquisition, cost, feasibility, constraints. Supported entries require category-specific evidence. Demand: real paid evidence. Acquisition: redacted_experiment_log, actual_operating_cost, redacted_payment_record. Cost: redacted_invoice, supplier_quote, actual_operating_cost, approved_budget. Feasibility: technical_test, public_research. Constraints: rights_document, public_research, approved_budget, technical_test. Supporting documents may cover more than one entry if genuinely relevant. Unknown or contradicted critical entries block commercial readiness. Human reviewers must add all material assumptions beyond the minimum categories (e.g. churn, retention, channel economics, copyright, service capacity); software cannot discover omitted claims or judge the relevance of a document. A separate reviewer attests that material contradictions were checked.

## Example command

From a project root, `python <path-to-skill>/validate.py --dir founder/validation`. A missing case yields UNVALIDATED. Once all artifacts before review are ready, the output contains `snapshot_sha256`. An actual independent human may use that digest in review.json after reviewing the exact snapshot. Run again. Re-evaluate on scope, plan, result, economics, assumptions or source changes. The previous review will not carry forward. Historical replay with `--as-of` is for testing only; never use it for a current decision. Do not use fixture-generating tests to create a real case.

## Non-regression / remaining work

This is a testable candidate, not a completed integration. The existing local Codex port was not available for inspection; no claim that its prior tests still pass is made. No native discovery, live sub-agent, token, cross-platform, actual payment, or authentic external evidence test was run. The fixture test that exercises the passing branch uses entirely synthetic records intentionally labeled as test data. All other tests are failure-path or determinism/read-only checks. This module cannot prevent an agent from ignoring it until project orchestration explicitly enforces the new gate. Native gating, installation changes, portfolio orchestration, richer financial adapters and actual pilot validation require separate review.
