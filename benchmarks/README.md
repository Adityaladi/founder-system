# Benchmarks

The public verification workload is deterministic offline regression with synthetic inputs. Run `python -B tests/run_tests.py` from the repository root for its correctness checks.

The historical RC3 acceptance compared 13 synthetic commercial-gate scenarios with RC2. That comparison is historical evidence. The public integration suite constructs independent temporary cases for gate outcomes, stale and changed evidence, exploration and authorization, and read-only evaluation. The archived benchmark timing, model outputs, raw sessions and captured traces are excluded.

These checks establish exercised behavior for the shipped baseline. They do not measure model quality, token usage, live research or deployment performance.
