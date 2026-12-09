"""Verify the accepted runtime bytes and optionally check the snapshot inventory."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def verify():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot', action='store_true', help='also check every inventoried file')
    args = parser.parse_args()
    manifest = json.loads((ROOT / 'PUBLICATION_MANIFEST.json').read_text(encoding='utf-8'))
    runtime = ROOT / 'runtime'
    expected = manifest['runtime_sha256']
    actual = {path.relative_to(runtime).as_posix() for path in runtime.rglob('*') if path.is_file()}
    errors = []
    if len(expected) != 44:
        errors.append('The G-RC3 inventory must contain exactly 44 entries')
    errors.extend(f'Missing runtime file: {name}' for name in sorted(expected.keys() - actual))
    errors.extend(f'Unexpected runtime file: {name}' for name in sorted(actual - expected.keys()))

    def check_hash(path, expected_hash):
        if path.is_symlink() or not path.is_file():
            errors.append(f'Missing or linked file: {path.relative_to(ROOT)}')
        elif hashlib.sha256(path.read_bytes()).hexdigest() != expected_hash:
            errors.append(f'SHA-256 mismatch: {path.relative_to(ROOT)}')

    for name in sorted(expected.keys() & actual):
        check_hash(runtime / name, expected[name])
    if args.snapshot:
        for name, digest in manifest['additional_files_sha256'].items():
            check_hash(ROOT / name, digest)
    if errors:
        print('\n'.join(errors))
        return 1
    print(f'Verified {len(expected)} G-RC3 runtime SHA-256 hashes')
    if args.snapshot:
        print(f'Verified {len(manifest["additional_files_sha256"])} additional snapshot hashes')
    return 0


if __name__ == '__main__':
    raise SystemExit(verify())
