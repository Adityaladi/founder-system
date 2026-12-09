"""Maintenance regression: run from package root: python -B test_panel_status.py."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1] / 'runtime'
PANEL = ROOT / 'founder-skill/skills/founder-consumer/panel.py'
RUNNER = ROOT / 'integration/founder_run.py'


def invoke(mode, directory, *args):
    command = [str(PANEL)] if mode == 'direct' else [str(RUNNER), 'tool', 'founder-consumer', '--reference-root', str(ROOT), '--']
    return subprocess.run([sys.executable, '-I', '-S', '-B', *command, '--dir', str(directory), *args], capture_output=True, text=True, cwd=ROOT)


def inventory(directory):
    return {p.relative_to(directory).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in directory.rglob('*') if p.is_file()}


class StatusRegression(unittest.TestCase):
    def test_status_progress(self):
        for mode in ('direct', 'guarded'):
            for n in (20, 100):
                with self.subTest(mode=mode, n=n), tempfile.TemporaryDirectory() as temp:
                    d = Path(temp) / 'panel'
                    p = invoke(mode, d, 'status')
                    self.assertEqual(p.returncode, 2, p.stderr)
                    self.assertIn('run init first', p.stderr)
                    self.assertFalse(d.exists())
                    p = invoke(mode, d, 'init', '--customer', str(PANEL.parent / 'customer.example.json'), '--pitch', str(PANEL.parent / 'pitch.example.md'), '--n', str(n), '--seed', '7')
                    self.assertEqual(p.returncode, 0, p.stderr)

                    def status(valid, missing, invalid):
                        before = inventory(d)
                        p = invoke(mode, d, 'status')
                        self.assertEqual(p.returncode, 0, p.stderr)
                        self.assertEqual(p.stdout.strip(), f'Synthetic buyer panel: {valid}/{n} valid answers; {missing} missing; {invalid} invalid.')
                        self.assertEqual(inventory(d), before)

                    def answer(i):
                        pid = f'P{i:03d}'
                        (d/'answers'/f'{pid}.json').write_text(json.dumps({'id':pid,'buys':i%2==0,'reason_code':'price','reason':'Synthetic regression fixture'}), encoding='utf-8')

                    status(0, n, 0)
                    self.assertFalse((d/'results.json').exists())
                    self.assertFalse((d/'results.md').exists())
                    p = invoke(mode, d, 'tally')
                    self.assertEqual(p.returncode, 2, p.stderr)
                    answer(1)
                    (d/'answers/P002.json').write_text('{bad json', encoding='utf-8')
                    (d/'answers/P003.json').write_text('{}', encoding='utf-8')
                    status(1,n-3,2)
                    # Existing check semantics remain unchanged.
                    p=invoke(mode,d,'check')
                    self.assertEqual(p.returncode,1,p.stderr)
                    self.assertIn('P002: not valid JSON',p.stdout)
                    # Repair all answers using synthetic fixtures, not customer data.
                    for i in range(1,n+1): answer(i)
                    status(n,0,0)
                    p=invoke(mode,d,'check');self.assertEqual(p.returncode,0,p.stderr)
                    p=invoke(mode,d,'tally');self.assertEqual(p.returncode,0,p.stderr)
                    result=json.loads((d/'results.json').read_text(encoding='utf-8'))
                    self.assertEqual(result['evidence_type'],'synthetic_scenarios')
                    self.assertEqual((result['dealt'],result['answered'],result['buys'],result['passes']),(n,n,n//2,n//2))
                    status(n,0,0)
                    # Existing tally may be stale: progress is derived from live answer validity, not result files.
                    (d/'answers/P001.json').unlink()
                    status(n-1,1,0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
