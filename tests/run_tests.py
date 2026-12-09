"""Run the portable suites in isolation using the current Python interpreter."""
from pathlib import Path
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SUITES = ('tests', 'tests/legacy', 'tests/validation', 'tests/integration')


def main():
    env = dict(os.environ, PYTHONHASHSEED='1', PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')
    failed = False
    for suite in SUITES:
        print(f'\n=== {suite} ===', flush=True)
        result = subprocess.run(
            [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', suite, '-v'],
            cwd=ROOT,
            env=env,
            check=False,
        )
        failed |= result.returncode != 0
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
