# Proposed initial commit structure

1. **Import the accepted G-RC3 runtime**. Add `.gitattributes`, `.gitignore`, `LICENSE` and all 44 files under `runtime/`. Check their bytes against the accepted hash inventory before creating the commit.
2. **Add portable verification and examples**. Add `tests/`, `examples/`, `benchmarks/` and the fixture guide. Record any excluded historical suites and preserve synthetic fixture labels.
3. **Document the publication candidate**. Add the README, project policies, GitHub templates, research note and review materials, including the final publication manifest. Add the GitHub CI workflow here so its first run includes the final manifest.

This sequence is a proposal for independent review.
