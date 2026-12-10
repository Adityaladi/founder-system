# Publication audit

**The original publication review covered the staged candidate. The scoped MIT grant is recorded below.**

## Runtime provenance

The release baseline is the accepted, inactive v0.2-g-rc3 maintenance runtime. The release patch manifest, read-only tree and ZIP agreed on the full set of 44 paths and SHA-256 digests. The public runtime preserves the same path topology and bytes, including dot-directories, license and embedded hash pins. Git attributes disable text conversion, filters, ident and working-tree encoding for this subtree. The whitespace check accepts the inherited CRLF line endings without altering runtime bytes.

The runtime snapshot contains its inherited documentation verbatim. The nested validation README mentions historical extension-root tests and integration files. Use the top-level README and public test runner for this repository.

## Public inventory review

The manifest pins 44 runtime files and 39 additional files. The staged inventory contains 84 files, including the manifest itself. The review covered readable content, filenames, archive signatures and types, license notices and fixture provenance. It checked common credential formats and assignments, email addresses, telephone-like strings, private session and customer identifiers, machine-specific references, generated files, and absolute development paths.

- Runtime materials contain acknowledged public attribution, synthetic examples and references to published works. Paths in skill instructions and hash manifests are relative.
- Copied tests use temporary files, fixtures named for their test purpose and fictional evidence. The portable copies retain runtime assertions, adjust repository paths and leave out the archived installer, plugin layout and native discovery checks. These omitted checks belong to the historical package or need the native host.
- Documentation, examples, project policy, templates and the workflow were reviewed as repository-authored materials. The example represents an invented business, with fictional rates and costs.
- The staged inventory contained no detected credential formats, private identifiers, raw session logs, development-machine paths, binary cache artifacts or archive payloads. Pattern checks were combined with review of the source categories and known fixture contents.

## Archive inspection

Reviewed five top-level ZIP files across the protected references and three RAR files. ZIP members were recursively listed and CRC-checked. V0.3-F contained a G-RC1 evidence ZIP and a G-RC1 runtime ZIP. A historical test staging directory contained duplicate copies of those ZIPs. RAR member inventories and integrity checks passed. Raw JSONL records and other session-like entries were identified in the G-RC1 evidence archive and the historical G release RAR. Those archives, their captured traces and all nested archives are excluded. Only explicitly identified regression source files were selected from the older evidence.

## Public archive export

Export a reviewed Git tree with `git archive` in the repository or index that owns that tree. Build release archives from tracked tree contents instead of compressing the checkout directory. Before publication, compare every archive entry to the manifest path inventory plus the manifest itself, confirm the payload hashes, and reject any path segment named `.git`. The polished staged tree was checked as both ZIP and TAR exports. Each contained the 84 staged files without Git metadata.

## Licensing

The [upstream MIT notice](runtime/founder-skill/LICENSE) remains byte-identical, including Jake Schincariol's 2026 copyright. The [root MIT license](LICENSE) retains that copyright line and adds a 2026 notice for Aditya Shailesh Ladi's contributions within the scope of his grant. The upstream project and board references are recorded in [third-party notices](THIRD_PARTY_NOTICES.md).

Aditya Shailesh Ladi supplied this explicit rightsholder declaration for the publication candidate:

> I, Aditya Shailesh Ladi, confirm that I have the necessary rights to distribute and license my Founder System contributions under the MIT License.
>
> This grant applies only to contributions for which I possess the necessary rights. It does not claim ownership of upstream code or separately owned third-party contributions.

No specific separately owned contribution requiring an additional distribution grant was identified in the reviewed inventory. The exact upstream revision used for the port remains unverified. The declaration leaves separately owned contributions outside its scope. If any are identified, their distribution rights must be established from their own terms or rightsholders.

## Verification and remaining review

The original publication review staged the candidate in a separate local review index because the destination's Git metadata was read-only. That review took place before publication and skill activation was outside its scope.

Independent review accounted for the full inventory and all 19 historical test exclusions. The historical Windows and Linux results together cover all 157 public tests. After that review, the hosted Windows and Ubuntu jobs passed for the commit tagged `v0.2-g-rc3`. Native model execution and V0.3 live integration remain unverified. [Hosted run](https://github.com/Adityaladi/founder-system/actions/runs/48392327212) · [Verification record](docs/VERIFICATION.md)
