import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[2]
CANDIDATE = REPO / 'runtime'
ROOT = CANDIDATE


def run(candidate, *args):
    return subprocess.run(
        [sys.executable, '-I', '-S', '-B', str(candidate / 'integration/founder_run.py'), *args],
        capture_output=True, text=True, encoding='utf-8', timeout=15)


class NativeRelease(unittest.TestCase):
    def test_F11_native_preflight_rejects_modified_missing_and_override_policy(self):
        with tempfile.TemporaryDirectory() as temp:
            candidate = Path(temp) / 'candidate'
            shutil.copytree(CANDIDATE, candidate)
            args = ('preflight', '--reference-root', str(ROOT))
            result = run(candidate, *args)
            self.assertEqual(result.returncode, 0, result.stderr)
            policy = candidate / 'AGENTS.md'
            original = policy.read_bytes()
            policy.write_bytes(original + b'\nUnreviewed instructions\n')
            for name in ('modified', 'missing', 'override'):
                with self.subTest(name=name):
                    if name == 'missing':
                        policy.unlink()
                    if name == 'override':
                        policy.write_bytes(original)
                        (candidate / 'AGENTS.override.md').write_bytes(original)
                    result = run(candidate, *args)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('AGENTS', result.stderr)

    def test_F12_nested_skill_manifest_rejected_by_existing_verifier(self):
        with tempfile.TemporaryDirectory() as temp:
            candidate = Path(temp) / 'candidate'
            shutil.copytree(CANDIDATE, candidate)
            nested = candidate / '.agents/skills/founder-plan/nested'
            nested.mkdir()
            shutil.copyfile(nested.parent / 'SKILL.md', nested / 'SKILL.md')
            result = run(candidate, 'verify', 'founder-plan', '--reference-root', str(ROOT))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('nested', result.stderr.lower())

    def test_F13_gate_cli_errors_are_structured_and_fail_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            candidate = Path(temp) / 'candidate'
            shutil.copytree(CANDIDATE, candidate)
            path = candidate / 'integration/founder_skills.py'
            path.write_bytes(path.read_bytes() + b'\n# hash mismatch\n')
            for args, code in [
                ((), 'INVALID_ARGUMENTS'),
                (('--reference-root', str(ROOT), '--activity', 'research',
                  '--explicitly-authorized'), 'GATE_EXECUTION_ERROR'),
            ]:
                with self.subTest(code=code):
                    result = run(candidate, 'gate', *args)
                    self.assertEqual(result.returncode, 2)
                    report = json.loads(result.stdout)
                    self.assertEqual(report['error']['code'], code)
                    for key in ('commercial_review_ready', 'engineering_authorized', 'activity_permitted'):
                        self.assertIs(report[key], False)
                    self.assertNotIn('Traceback', result.stderr)
