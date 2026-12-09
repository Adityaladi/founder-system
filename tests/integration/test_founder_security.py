"""Adversarial checks; every evidence record here is synthetic."""
import copy
from datetime import timedelta
import importlib.util
import json
import marshal
import struct
import sys
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import test_founder_integration as fixtures
CANDIDATE, REFERENCES, load = fixtures.CANDIDATE, fixtures.REFERENCES, fixtures.load


class Security(unittest.TestCase):
    def setUp(self):
        fixtures.Integration.setUpClass()
        self.h = fixtures.Integration('test_consistent_inputs')
        self.h.setUp()
        self.addCleanup(self.h.doCleanups)
        self.adapters = load(CANDIDATE / 'integration/founder_skills.py', 'secure_adapters')

    def test_cfo_change_invalidates_human_review(self):
        self.h.legacy()
        self.assertTrue(self.h.report()['commercial_review_ready'])
        path = self.h.founder / 'numbers.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        data['startup'][0]['cost'] += 1
        path.write_text(json.dumps(data), encoding='utf-8')
        self.assertFalse(self.h.report()['commercial_review_ready'])

    def test_stale_gate_review(self):
        self.h.legacy()
        path = self.h.case / 'gate-review.json'
        data = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
        data['reviewed_on'] = (self.h.today - timedelta(days=31)).isoformat()
        path.write_text(json.dumps(data), encoding='utf-8')
        self.assertFalse(self.h.report()['commercial_review_ready'])

    def test_stale_original_review_rejected(self):
        self.h.fixture.review['reviewed_on'] = (self.h.today - timedelta(days=31)).isoformat()
        # Make the rest of the chronology old enough for the original validator;
        # the gate must still reject the human review's independent age limit.
        value = self.h.fixture.report()
        self.h.fixture.write('review.json', dict(self.h.fixture.review,
                                               snapshot_sha256=value['snapshot_sha256']))
        self.assertFalse(self.h.response(value)['commercial_review_ready'])

    def test_missing_or_malformed_supplemental_review(self):
        path = self.h.case / 'gate-review.json'
        for raw in ('{}', '{', '{"schema_version":2}',
                    '{"schema_version":1,"schema_version":1}'):
            path.write_text(raw, encoding='utf-8')
            self.assertFalse(self.h.report()['commercial_review_ready'])
        path.unlink()
        result = self.h.report(activity='research', explicitly_authorized=True)
        self.assertFalse(result['commercial_review_ready'])
        self.assertTrue(result['activity_permitted'])

    def test_fixture_clock_moves_all_review_dates(self):
        real_date = fixtures.date
        class FutureDate(real_date):
            @classmethod
            def today(cls):
                return cls(2032, 7, 10)
        with patch.object(fixtures, 'date', FutureDate):
            future = fixtures.Integration('test_consistent_inputs')
            future.setUp()
        self.addCleanup(future.doCleanups)
        self.assertEqual(future.today.isoformat(), '2032-07-10')
        self.assertTrue(future.report()['commercial_review_ready'])

    def test_forged_response_does_not_hide_altered_evidence(self):
        value = self.h.fixture.report()
        (self.h.case / 'evidence/payment.txt').write_text('altered', encoding='utf-8')
        self.assertFalse(self.h.response(value)['commercial_review_ready'])

    def test_aggregate_read_budget(self):
        with patch.object(self.h.gate, 'MAX_READ_BYTES', 32, create=True):
            result = self.h.report()
        self.assertFalse(result['commercial_review_ready'])
        self.assertTrue(any('budget' in b.lower() for b in result['blockers']))

    def test_read_count_and_json_complexity_budgets(self):
        security = load(CANDIDATE / 'integration/founder_security.py', 'budget_test')
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            (root / 'a').write_text('a', encoding='utf-8')
            budget = security.ReadBudget(max_reads=2)
            budget.read(root, 'a')
            budget.read(root, 'a')
            with self.assertRaisesRegex(ValueError, 'budget'):
                budget.read(root, 'a')
            with self.assertRaisesRegex(ValueError, 'budget'):
                security.check_json([[] for _ in range(100)], max_nodes=10)

    def test_instruction_and_executable_tampering(self):
        for relative in ('founder-skill/skills/founder-board/SKILL.md',
                         'founder-skill/skills/founder-cfo/unit_economics.py'):
            with self.subTest(relative=relative), tempfile.TemporaryDirectory() as work:
                root = Path(work)
                for name in ('founder-skill', 'founder-validation-upgrade'):
                    shutil.copytree(REFERENCES / name, root / name)
                target = root / relative
                target.write_bytes(target.read_bytes() + b'\n# tampered\n')
                with self.assertRaisesRegex(ValueError, 'hash'):
                    self.adapters.catalog(root)

    def test_candidate_executable_tampering(self):
        security = load(CANDIDATE / 'integration/founder_security.py', 'candidate_pin_test')
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            shutil.copytree(CANDIDATE / 'integration', root / 'integration')
            shutil.copyfile(CANDIDATE / 'AGENTS.md', root / 'AGENTS.md')
            target = root / 'integration/founder_gate.py'
            target.write_bytes(target.read_bytes() + b'\n# tampered\n')
            with patch.object(security, 'CANDIDATE_ROOT', root, create=True):
                with self.assertRaisesRegex(ValueError, 'hash'):
                    security.verify_candidate()

    def test_tampered_security_helper_is_not_executed(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            shutil.copytree(CANDIDATE / 'integration', root / 'integration')
            marker = root / 'must-not-exist'
            helper = root / 'integration/founder_security.py'
            helper.write_bytes(helper.read_bytes() +
                               ('\nPath(' + repr(str(marker)) + ').write_text("unverified code ran")\n').encode('utf-8'))
            result = subprocess.run([sys.executable, '-I', '-S', '-B', str(root / 'integration/founder_gate.py'),
                                     '--reference-root', str(REFERENCES)], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(marker.exists())

    def test_timestamp_valid_bytecode_cannot_override_pinned_source(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            for name in ('founder-skill', 'founder-validation-upgrade'):
                shutil.copytree(REFERENCES / name, root / name)
            for relative in ('founder-validation-upgrade/skills/founder-validation/validate.py',
                             'founder-skill/skills/founder-cfo/unit_economics.py'):
                source = root / relative
                raw = source.read_bytes()
                cache = Path(importlib.util.cache_from_source(str(source)))
                cache.parent.mkdir(exist_ok=True)
                info = source.stat()
                header = importlib.util.MAGIC_NUMBER + struct.pack('<III', 0, int(info.st_mtime), info.st_size)
                cache.write_bytes(header + marshal.dumps(compile(raw.decode('utf-8') + '\nCACHE_PROBE=True\n', str(source), 'exec')))
                module = self.h.gate._module(source, 'bytecode_probe')
                self.assertFalse(hasattr(module, 'CACHE_PROBE'))
            # Portable runtime pins exclude historical bytecode. The original
            # source must remain authoritative even with hostile inert caches.
            self.assertIn('founder-validation', self.adapters.catalog(root))

    def test_validation_identity_is_enforced(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            validation = root / 'founder-validation/SKILL.md'
            validation.parent.mkdir()
            validation.write_text('---\nname: unrelated\ndescription: bad\n---\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'identity|collision'):
                self.adapters.build(REFERENCES, root)

    def test_programmatic_verification_checks_all_twelve(self):
        self.assertTrue(self.adapters.verify_skill('founder-validation', REFERENCES,
                        CANDIDATE / '.agents/skills').is_file())
        with tempfile.TemporaryDirectory() as work:
            root = Path(work) / 'skills'
            shutil.copytree(CANDIDATE / '.agents/skills', root)
            target = root / 'founder-validation/SKILL.md'
            target.write_text(target.read_text(encoding='utf-8') + '\nchanged\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'hash'):
                self.adapters.verify_skill('founder-board', REFERENCES, root)
            shutil.rmtree(root / 'founder-validation')
            with self.assertRaisesRegex(ValueError, 'twelve'):
                self.adapters.verify_skill('founder-board', REFERENCES, root)

    def test_traversal_and_ancestor_reparse_rejected(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            with self.assertRaisesRegex(ValueError, 'traversal'):
                self.adapters.build(REFERENCES, root / '..' / root.name / 'skills')
            security = load(CANDIDATE / 'integration/founder_security.py', 'path_test')
            real_lstat = Path.lstat
            class Reparse:
                st_file_attributes = 0x400
                st_mode = 0
            def lstat(path, *args, **kwargs):
                return Reparse() if path == root else real_lstat(path, *args, **kwargs)
            with patch.object(Path, 'lstat', lstat):
                with self.assertRaisesRegex(ValueError, 'reparse'):
                    security.safe_path(root / 'missing' / 'skills')

    def test_partial_write_failure_rolls_back_owned_files(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            marker = root / 'keep.txt'
            marker.write_text('user-owned', encoding='utf-8')
            real_open = Path.open
            def failing_open(path, *args, **kwargs):
                if path == root / 'founder-cfo/SKILL.md' and args and args[0] == 'x':
                    raise OSError('injected disk failure')
                return real_open(path, *args, **kwargs)
            with patch.object(Path, 'open', failing_open):
                with self.assertRaises(OSError):
                    self.adapters.build(REFERENCES, root)
            self.assertEqual(sorted(p.name for p in root.iterdir()), ['keep.txt'])
            self.assertEqual(marker.read_text(encoding='utf-8'), 'user-owned')

    def test_partial_file_write_rolls_back_without_recursion(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            real_open = Path.open
            class PartialWrite:
                def __init__(self, handle):
                    self.handle = handle
                def __enter__(self):
                    return self
                def __exit__(self, *args):
                    self.handle.close()
                def write(self, content):
                    self.handle.write(content[:10])
                    self.handle.flush()
                    raise OSError('injected partial write')
            def partial_open(path, *args, **kwargs):
                handle = real_open(path, *args, **kwargs)
                if path == root / 'founder-cfo/SKILL.md' and args and args[0] == 'x':
                    return PartialWrite(handle)
                return handle
            with patch.object(Path, 'open', partial_open):
                with self.assertRaises(OSError):
                    self.adapters.build(REFERENCES, root)
            self.assertEqual(list(root.iterdir()), [])

    def test_actual_symbolic_link_ancestor(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            target = root / 'target'
            target.mkdir()
            link = root / 'link'
            try:
                link.symlink_to(target, target_is_directory=True)
            except OSError as exc:
                self.skipTest('UNVERIFIED: symbolic link creation unavailable: ' + str(exc))
            with self.assertRaisesRegex(ValueError, 'link|reparse'):
                self.adapters.build(REFERENCES, link / 'nested')

    @unittest.skipUnless(os.name == 'nt', 'UNVERIFIED: Windows junction test needs Windows')
    def test_actual_windows_junction_ancestor(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            target = root / 'target'
            target.mkdir()
            link = root / 'junction'
            result = subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(target)], capture_output=True, text=True)
            if result.returncode:
                self.skipTest('UNVERIFIED: junction creation unavailable: ' + result.stderr.strip())
            try:
                with self.assertRaisesRegex(ValueError, 'reparse'):
                    self.adapters.build(REFERENCES, link / 'nested')
            finally:
                # Remove the exact task-created junction, never recurse into target.
                os.rmdir(link)
            result = subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(REFERENCES)], capture_output=True, text=True)
            if result.returncode:
                self.skipTest('UNVERIFIED: source junction creation unavailable: ' + result.stderr.strip())
            try:
                with self.assertRaisesRegex(ValueError, 'reparse'):
                    self.adapters.catalog(link)
            finally:
                os.rmdir(link)


if __name__ == '__main__':
    unittest.main()
