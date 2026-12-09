"""F08 startup isolation, F09 portability, F10 finite JSON regressions."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import hashlib
from unittest.mock import patch
import test_founder_integration as fixtures

REPO = Path(__file__).resolve().parents[2]
CANDIDATE = REPO / 'runtime'
ROOT = CANDIDATE


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    exec(compile(path.read_bytes(), str(path), 'exec'), result.__dict__)
    return result


class Release(unittest.TestCase):
    def test_F08_isolated_startup_does_not_import_shadow_modules(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            copied = root / 'candidate'
            shutil.copytree(CANDIDATE, copied)
            marker = root / 'shadow-ran'
            payload = 'open(' + repr(str(marker)) + ', "w").write("unsafe")\nraise RuntimeError("shadow")\n'
            (copied / 'integration/json.py').write_text(payload, encoding='utf-8')
            (root / 'sitecustomize.py').write_text(payload, encoding='utf-8')
            env = dict(os.environ, PYTHONPATH=str(root))
            subprocess.run([sys.executable, '-B', '-c', 'pass'], cwd=root, env=env, capture_output=True)
            self.assertTrue(marker.exists(), 'Non-isolated control must demonstrate startup exposure')
            marker.unlink()
            result = subprocess.run([sys.executable, '-I', '-S', '-B', str(copied / 'integration/founder_run.py'),
                                     'verify', 'founder-plan', '--reference-root', str(ROOT)],
                                    cwd=root, env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(marker.exists())

    def test_F09_clean_workspace_needs_no_audit_fixtures_or_bytecode(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            copied = root / 'candidate'
            shutil.copytree(CANDIDATE, copied)
            for name in ('founder-board', 'founder-brand', 'founder-cfo', 'founder-competitors',
                         'founder-consumer', 'founder-launch', 'founder-marketing', 'founder-offer',
                         'founder-ops', 'founder-plan', 'founder-pricing', 'founder-validation'):
                result = subprocess.run([sys.executable, '-I', '-S', '-B', str(copied / 'integration/founder_run.py'),
                                         'verify', name, '--reference-root', str(copied)], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, name + ': ' + result.stderr)
                self.assertIn(str(copied), result.stdout)

    def test_F10_json_rejects_exponent_overflow_and_nonfinite_constants(self):
        security = module(CANDIDATE / 'integration/founder_security.py', 'finite_json_test')
        for value in (b'1e999', b'-1e999', b'NaN', b'Infinity', b'{"unused":[1e999]}'):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, 'finite|Nonfinite'):
                    security.strict_json(value)

    def test_F10_overflow_in_unused_legacy_field_is_rejected(self):
        fixtures.Integration.setUpClass()
        h = fixtures.Integration('test_consistent_inputs')
        h.setUp()
        self.addCleanup(h.doCleanups)
        h.legacy()
        path = h.founder / 'numbers.json'
        raw = path.read_text(encoding='utf-8').rstrip()[:-1] + ',"unused":1e999}'
        path.write_text(raw, encoding='utf-8')
        review_path = h.case / 'gate-review.json'
        review = json.loads(review_path.read_text(encoding='utf-8'))
        review['legacy_cfo_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
        review_path.write_text(json.dumps(review), encoding='utf-8')
        result = h.report()
        self.assertFalse(result['commercial_review_ready'])
        self.assertTrue(any('Nonfinite' in b for b in result['blockers']))

    def test_one_transaction_reuses_bytes_and_rechecks_before_exit(self):
        fixtures.Integration.setUpClass()
        h = fixtures.Integration('test_consistent_inputs')
        h.setUp()
        self.addCleanup(h.doCleanups)
        h.legacy()
        adapters = module(CANDIDATE / 'integration/founder_skills.py', 'transaction_test')
        self.assertIs(adapters.security, h.gate.security)
        path = ROOT / 'founder-skill/skills/founder-cfo/unit_economics.py'
        real_open, reads = Path.open, []
        def opened(file, *args, **kwargs):
            if file == path and args[:1] == ('rb',):
                reads.append(file)
            return real_open(file, *args, **kwargs)
        with patch.object(Path, 'open', opened):
            with adapters.security.invocation(ROOT):
                adapters.verify_skill('founder-validation', ROOT, CANDIDATE / '.agents/skills')
                self.assertTrue(h.report()['commercial_review_ready'])
        self.assertEqual(len(reads), 2, 'One initial read plus one final integrity recheck')
        self.assertIsNone(adapters.security._ACTIVE.get())

    def test_isolated_original_tool_dispatch_and_authorization(self):
        for name in ('founder-plan','founder-cfo','founder-consumer','founder-pricing'):
            result = subprocess.run([sys.executable, '-I', '-S', '-B', str(CANDIDATE / 'integration/founder_run.py'),
                                     'tool', name, '--reference-root', str(ROOT), '--', '--help'],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('usage:', result.stdout)
        result = subprocess.run([sys.executable, '-I', '-S', '-B', str(CANDIDATE / 'integration/founder_run.py'),
                                 'gate', '--reference-root', str(ROOT), '--founder-dir', 'absent-fixture',
                                 '--case-dir', 'absent-fixture', '--activity', 'research', '--explicitly-authorized'],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertTrue(report['activity_permitted'])
        self.assertIs(report['engineering_authorized'], False)
        self.assertFalse(report['commercial_review_ready'])

    def test_F10_isolated_tool_dispatch_rejects_unused_overflow(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / 'numbers.json'
            raw = (ROOT / 'founder-skill/skills/founder-cfo/example.json').read_text(encoding='utf-8')
            args = [sys.executable, '-I', '-S', '-B', str(CANDIDATE / 'integration/founder_run.py'),
                    'tool', 'founder-cfo', '--reference-root', str(ROOT), '--', str(path)]
            path.write_text(raw, encoding='utf-8')
            valid = subprocess.run(args, capture_output=True, text=True)
            self.assertEqual(valid.returncode, 0, valid.stderr)
            path.write_text(raw.rstrip()[:-1] + ',"unused":1e999}', encoding='utf-8')
            invalid = subprocess.run(args, capture_output=True, text=True)
            self.assertNotEqual(invalid.returncode, 0)

    def test_F10_panel_decoder_rejection_preserves_existing_answer(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work) / 'panel'
            base = [sys.executable, '-I', '-S', '-B', str(CANDIDATE / 'integration/founder_run.py'),
                    'tool', 'founder-consumer', '--reference-root', str(ROOT), '--', '--dir', str(folder)]
            init = subprocess.run(base + ['init', '--customer', str(ROOT / 'founder-skill/skills/founder-consumer/customer.example.json'),
                                         '--pitch', str(ROOT / 'founder-skill/skills/founder-consumer/pitch.example.md'), '--n', '20', '--seed', '7'],
                                  capture_output=True, text=True)
            self.assertEqual(init.returncode, 0, init.stderr)
            reply = Path(work) / 'reply.json'
            valid = dict(id='P001', buys=False, reason_code='price', reason='SYNTHETIC TEST ONLY',
                         purchases_first_month=0, would_change_my_mind='fixture')
            reply.write_text(json.dumps(valid), encoding='utf-8')
            saved = subprocess.run(base + ['save', 'P001', '--reply-file', str(reply)], capture_output=True, text=True)
            self.assertEqual(saved.returncode, 0, saved.stderr)
            answer = folder / 'answers/P001.json'
            before = answer.read_bytes()
            for extra in ('"unused":1e999', '"unused":NaN', '"unused":1e999,"unused":0'):
                with self.subTest(extra=extra):
                    reply.write_text(json.dumps(valid)[:-1] + ',' + extra + '}', encoding='utf-8')
                    rejected = subprocess.run(base + ['save', 'P001', '--reply-file', str(reply)], capture_output=True, text=True)
                    self.assertNotEqual(rejected.returncode, 0)
                    self.assertEqual(answer.read_bytes(), before)


if __name__ == '__main__':
    unittest.main()
