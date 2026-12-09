# Security

The proposed public baseline is v0.2-g-rc3. Execution assumes trusted Python, a trusted reference tree and exclusive local access to case and output files during a run. The runner uses isolation flags and integrity checks. Hostile concurrent writers and whole-system isolation are outside the verified boundary.

Report suspected vulnerabilities privately through the repository's Security tab when private vulnerability reporting is enabled. If it is unavailable, use a verified private maintainer contact. Include the affected version, impact and minimal synthetic reproduction. Keep sensitive details, credentials and real evidence out of public issues and pull requests.

See the [verification record](docs/VERIFICATION.md) for report recovery and host execution limits.
