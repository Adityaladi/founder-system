# Contributing

Start from a clean checkout with trusted Python 3.11. Run the quick start in the [README](README.md) and the full offline suite before submitting a change.

Use synthetic data in tests, documentation and bug reports. Keep private evidence, session logs and credentials outside the checkout. Describe the observed behavior, expected behavior and verification command.

The G-RC3 snapshot pins 44 runtime paths. Prepare runtime changes as a separately reviewed baseline update and record their provenance, affected pins and regression results. Preserve upstream notices and identify changes to upstream-derived files. The publication manifest records the reviewed snapshot and should be regenerated if that snapshot changes.

Submit contributions for distribution under the [MIT license](LICENSE) only when you have the necessary rights. Retain applicable notices and identify third-party material, its source and its distribution terms. [Third-party notices](THIRD_PARTY_NOTICES.md)

Before proposing a pull request, identify platform-specific checks, skips and cases that were outside scope.
