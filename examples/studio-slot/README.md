# Studio Slot — synthetic example

Studio Slot is a fictional hourly rehearsal-room rental. Prices, costs, audience data and the pitch are invented. The files provide example input for local tools and carry no claim about demand or financial viability.

Run from the repository root:

```sh
python -I -S -B runtime/integration/founder_run.py tool founder-cfo --reference-root runtime -- examples/studio-slot/numbers.json
python -I -S -B runtime/integration/founder_run.py tool founder-consumer --reference-root runtime -- --dir .founder-output/studio-slot init --customer examples/studio-slot/customer.json --pitch examples/studio-slot/pitch.md --n 20 --seed 7
python -I -S -B runtime/integration/founder_run.py tool founder-consumer --reference-root runtime -- --dir .founder-output/studio-slot status
python -I -S -B runtime/integration/founder_run.py gate --reference-root runtime --founder-dir examples/studio-slot --case-dir examples/studio-slot/validation
```

The first command calculates unit economics. The seed fixes the 20 generated persona cards. Status starts with zero answers and writes no reports. Use a fresh output directory for each initialization. The gate returns exit code 1 and a blocked assessment because the example has no commercial validation case. The synthetic panel cannot supply that evidence.
