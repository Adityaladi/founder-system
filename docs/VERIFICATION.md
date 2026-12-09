# Verification

The original publication checks used a fresh export from the local Git review index. Independent review reproduced the example and blocked gate behavior, verified all 84 files and confirmed the runtime bytes survived staging. The manifest pins 44 runtime files and 39 additional files and omits its own digest.

## Public regression results

| Environment | Passed | Skipped | Failed | Skip reason |
| --- | ---: | ---: | ---: | --- |
| Windows, Python 3.11.7 | 155 | 2 | 0 | The validator and integration symlink checks require link creation privileges unavailable to the process |
| Linux, Python 3.13.5, independent review | 156 | 1 | 0 | The Windows junction check requires Windows |
| Combined test coverage | 157 | 0 | 0 | Both symlink checks ran on Linux, and the junction check ran on Windows |

The Windows run passed 14 panel checks, 29 legacy tool and pipeline checks, 46 of 47 validation checks and 66 of 67 integration checks. The GitHub Actions definition targets Windows and Linux on Python 3.11. The independent Linux result was obtained on Python 3.13.5. Hosted CI and Linux Python 3.11 execution remain unverified.

Run the public checks from the repository root:

```sh
python -B tests/verify_publication.py --snapshot
python -I -S -B runtime/integration/founder_run.py preflight --reference-root runtime
python -B tests/run_tests.py
```

The [Studio Slot commands](../examples/studio-slot/README.md) exercised CFO calculation, consumer panel initialization and status, and the expected blocked commercial gate with exit code 1.

## Codex discovery and execution

- **G-RC3 offline verification.** Isolated preflight verified the pinned policy and twelve project-local identities. The adapter suite exercised inventory, manifest fidelity and lazy loading, and the CFO verification command resolved the original manifest.
- **Historical G-RC1 native discovery.** The V0.2-G native acceptance report records that Codex metadata discovery found all twelve project-local identities. The G-RC3 publication suite did not rerun the opt-in native discovery test.
- **G-RC3 native model execution.** Native model routing, tool approvals and successful native workflows remain unverified for the public snapshot. The historical unattended run had failed shell approvals. Its controlled interactive pilot depended on user-reported outcomes, with no successful interactive traces available for independent verification.

## Historical tests excluded from the public suite

The following **19 tests** belong to the historical layout, installer, Codex discovery harness or recorded-trace replay. The public count of 157 excludes these methods.

<details>
<summary>10 historical repository checks</summary>

These were part of the old Founder skill repository suite, which validated its layout and publishing conventions, including an installer and plugin manifest outside the public snapshot.

- `Repo.test_eleven_skill_folders`
- `Repo.test_frontmatter_name_and_description`
- `Repo.test_no_claude_runtime_contracts_remain`
- `Repo.test_research_citation_policy_is_present_in_every_skill`
- `Repo.test_python_resource_paths_resolve`
- `Repo.test_codex_plugin_manifest`
- `Repo.test_readme_documents_install_invocation_and_limits`
- `Repo.test_installer_preflights_collisions_before_copy`
- `Repo.test_examples_parse`
- `Repo.test_no_em_dashes`

</details>

<details>
<summary>1 installer smoke test and 1 native discovery test</summary>

The installer smoke exercised the archived installer against a disposable destination. The discovery test required a native Codex client and the historical discovery harness.

- `CodexSmoke.test_installer_preserves_unrelated_skills_and_refuses_reinstall`
- `Adapters.test_native_discovery`

</details>

<details>
<summary>7 recorded-trace acceptance tests</summary>

These offline checks used captured noninteractive traces and synthetic controls. The trace archives are excluded from publication.

- `TraceAcceptance.test_all_recorded_turns_fail_without_required_execution`
- `TraceAcceptance.test_every_oracle_passes_in_synthetic_trace_controls`
- `TraceAcceptance.test_wrong_process_or_tool_exit_fails`
- `TraceAcceptance.test_recorded_shell_wrapper_and_expected_negative_gate_exit`
- `TraceAcceptance.test_false_authorization_and_boolean_coercion_fail`
- `TraceAcceptance.test_agent_text_and_wrong_fixture_cannot_substitute_for_tool`
- `TraceAcceptance.test_duplicate_calls_and_invalid_json_fail`

</details>

Separately, historical G-RC3 acceptance covered 13 commercial-gate comparisons against RC2 and a Windows lock on an external Markdown destination. Those historical experiments are outside the public regression count. V0.3-F replay and live model benchmarks are also outside scope.

## Durability and execution boundaries

Report files are staged beside their destinations. Each replacement is atomic for its own file. On a failed second replacement, the runtime restores the first file or removes the newly created JSON output under the tested conditions. Process termination between replacements, power loss and failure during rollback remain outside the verified guarantee.

The runtime assumes trusted Python, a trusted pinned reference tree and no concurrent writers. Commercial readiness is informational and carries no engineering, spending or release authority.
