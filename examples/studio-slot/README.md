# Studio Slot — synthetic example

Studio Slot is a fictional hourly rehearsal-room rental. Prices, costs, audience data and the pitch are invented. The files provide example input for local tools and carry no claim about demand or financial viability.

Run from the repository root:

```sh
python -I -S -B runtime/integration/founder_run.py tool founder-cfo --reference-root runtime -- examples/studio-slot/numbers.json
python -I -S -B runtime/integration/founder_run.py tool founder-consumer --reference-root runtime -- --dir .founder-output/studio-slot init --customer examples/studio-slot/customer.json --pitch examples/studio-slot/pitch.md --n 20 --seed 7
python -I -S -B runtime/integration/founder_run.py tool founder-consumer --reference-root runtime -- --dir .founder-output/studio-slot status
```

The first command calculates unit economics in USD. The seed fixes the 20 generated persona cards. Status starts with zero answers and writes no reports. Use a fresh output directory for each initialization. The panel generates synthetic scenarios for exploring objections.

## Check commercial readiness with absolute paths

Run one of these blocks from the checkout root. It enters `runtime/`, the same working directory used for Codex onboarding, and passes absolute paths to the gate. The gate rejects arguments with parent-directory components such as `../examples/studio-slot` even when supplied inside a quoted or absolute path. Use checkout paths without symlink or junction ancestors.

PowerShell

```powershell
cd runtime
$founderDir = Join-Path (Split-Path -Parent (Get-Location).Path) 'examples/studio-slot'
$caseDir = Join-Path $founderDir 'validation'
python -I -S -B integration/founder_run.py gate --reference-root . --founder-dir "$founderDir" --case-dir "$caseDir"
```

Bash

```bash
cd runtime
founder_dir="$(dirname "$(pwd)")/examples/studio-slot"
case_dir="$founder_dir/validation"
python -I -S -B integration/founder_run.py gate --reference-root . --founder-dir "$founder_dir" --case-dir "$case_dir"
```

Expect exit code **1** and JSON with `UNVALIDATED`, `Missing scope.json`, and both `commercial_review_ready` and `engineering_authorized` set to `false`. The fictional project has no validation case. A `Profitable` legacy forecast can appear in the same report. The calculator supports the USD sample, and the integrated gate supports INR only when a scoped case exists. Use the separate five-case demo below to see a fictional case reach readiness.

## Commercial validation demo

Run all five cases from the repository root with Python 3.11. The demo uses only the Python standard library and the bundled runtime.

```sh
python -I -S -B examples/studio-slot/commercial_demo.py
```

The cases share the same rehearsal-room offer, costs, capacity, and sales forecast. The integrated gate in this release accepts INR. The demo therefore scales the sample’s monetary inputs by a fixed illustrative factor of 80, giving a price of INR 2,240 per room-hour. The original USD calculator example above still uses $28. The factor is a fixture choice and carries no exchange-rate claim.

The fictional paid test required at least 20 eligible groups, four paid bookings, and a 20% booking rate. Case B shows what exploratory evidence and a test plan can establish before bookings exist. Case C records three of 20 paid bookings (15%), which falls short. Case D records five of 20 (25%) and clears the registered thresholds. It still lacks the scoped cost and downside analysis. Case E adds those records, the critical operating assumptions, and fictional reviews bound to the evidence and the exact forecast file.

All customers, payments, evidence records, and reviewer roles in the demo are invented. The fixture fields that describe paid activity and review acknowledgments exercise the same checks as a live case. Their contents establish no commercial evidence for an actual business. The demo evaluates December 9, 2026 through the integrated gate’s Python test-clock API. The production `gate` CLI above always uses the current system date.

The negative control replays case E on January 2, 2027, 31 days after the fictional review. The evidence-level state still reads `COMMERCIAL_REVIEW_READY`, and the integrated gate blocks readiness with `stale gate review`. Engineering authorization stays false in every result. The demo displays readiness for review only. Decisions to invest, build, deploy, or launch need separate approval.

To inspect the original gate report objects for all six evaluations, run the same demo with `--json`.

```sh
python -I -S -B examples/studio-slot/commercial_demo.py --json
```

The JSON includes a fictional-fixture notice and the unchanged report objects under `reports`. The legacy report may prefix monetary details with a dollar sign even for the INR fixture. The forecast verdict is still the report’s original verdict. The demo builds cases in a disposable system temporary directory, removes them at exit, and prints results to stdout.
