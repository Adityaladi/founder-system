"""Integration checks use synthetic fixtures only; no genuine attestations."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import copy
from datetime import date, timedelta
import hashlib

REPO = Path(__file__).resolve().parents[2]
CANDIDATE = REPO / 'runtime'
REFERENCES = CANDIDATE
SCRIPT = CANDIDATE / 'integration/founder_gate.py'


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gate = load(SCRIPT, 'gate_under_test')
        cls.fixtures = load(REPO / 'tests/validation/test_founder_validation.py', 'fixtures_only')

    def setUp(self):
        self.fixture = self.fixtures.ValidationTest('test_valid')
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.case = self.fixture.root
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.founder = Path(self.temp.name)
        self.today = date.today()
        offset = self.today - date(2026, 12, 9)
        def shift(value):
            if isinstance(value, dict):
                return {k: shift(v) for k, v in value.items()}
            if isinstance(value, list):
                return [shift(v) for v in value]
            if isinstance(value, str):
                try:
                    return (date.fromisoformat(value) + offset).isoformat()
                except ValueError:
                    pass
            return value
        for name in ('scope', 'plan', 'result', 'econ', 'assumptions', 'review'):
            setattr(self.fixture, name, shift(getattr(self.fixture, name)))
        self.fixture.report = lambda today=None: self.fixtures.v.evaluate(self.case, today or self.today)
        self.fixture.build()
        self.gate_review()

    def gate_review(self):
        # Synthetic attestation only, never saved into a real evidence case.
        snapshot = self.fixture.report()['snapshot_sha256']
        numbers = self.founder / 'numbers.json'
        record = dict(schema_version=1, validation_snapshot_sha256=snapshot,
                      legacy_cfo_sha256=hashlib.sha256(numbers.read_bytes()).hexdigest() if numbers.exists() else None,
                      reviewed_on=self.today.isoformat(), reviewed_by=self.fixture.review['reviewed_by'],
                      verified_legacy_cfo_inputs=True, decision='recommend_engineering_review',
                      limitations='SYNTHETIC TEST FIXTURE ONLY')
        (self.case / 'gate-review.json').write_text(json.dumps(record), encoding='utf-8')

    def report(self, **kwargs):
        return self.gate.evaluate(REFERENCES, self.founder, self.case, today=self.today, **kwargs)

    def legacy(self, **changes):
        data = json.loads((REFERENCES / 'founder-skill/skills/founder-cfo/example.json').read_text(encoding='utf-8'))
        data.update(unit='sale', price=100)
        data.update(changes)
        (self.founder / 'numbers.json').write_text(json.dumps(data), encoding='utf-8')
        self.gate_review()

    def test_resources(self):
        resources = self.gate.resources(REFERENCES)
        self.assertTrue(all(path.is_file() for path in resources.values()))
        text = (CANDIDATE / '.agents/skills/founder-validation/SKILL.md').read_text(encoding='utf-8')
        self.assertIn('name: founder-validation', text)
        self.assertIn('integration/founder_run.py', text)
        self.assertNotIn('$HOME', text)

    def test_missing_resources_fail_closed(self):
        report = self.gate.evaluate(self.founder, self.founder, self.case, today=self.today)
        self.assertFalse(report['commercial_review_ready'])
        self.assertTrue(report['blockers'])

    def test_ready_is_not_authorization(self):
        r = self.report(explicitly_authorized=True)
        self.assertTrue(r['commercial_review_ready'])
        self.assertFalse(r['engineering_authorized'])
        self.assertFalse(r['activity_permitted'])
        self.assertEqual(r['legacy']['verdict'], 'Incomplete')

    def test_profitable_is_not_validation(self):
        self.legacy()
        (self.case / 'review.json').unlink()
        r = self.report()
        self.assertEqual(r['legacy']['verdict'], 'Profitable')
        self.assertFalse(r['commercial_review_ready'])

    def test_validation_does_not_change_legacy_verdict(self):
        self.legacy(price=1)
        r = self.report()
        self.assertEqual(r['legacy']['verdict'], 'Not yet')
        self.assertFalse(r['commercial_review_ready'])
        self.assertEqual(r['validation']['state'], 'COMMERCIAL_REVIEW_READY')

    def test_consistent_inputs(self):
        self.legacy()
        self.assertTrue(self.report()['commercial_review_ready'])

    def response(self, value, **kwargs):
        original = self.gate._module
        def module(path, name):
            loaded = original(path, name)
            if name == 'founder_gate_validation':
                loaded.evaluate = lambda *args: copy.deepcopy(value)
            return loaded
        with patch.object(self.gate, '_module', side_effect=module):
            return self.report(**kwargs)

    def test_contradictory_legacy_financials_block_readiness(self):
        for changes in ({'variable': [{'cost': 101}]},
                        {'fixed_monthly': [{'cost': 1e8}]},
                        {'capacity_per_day': 1},
                        {'fixed_monthly': [{'cost': 10000}], 'plan_per_day': 1},
                        {'startup': [{'cost': 1e8}]}):
            with self.subTest(changes=changes):
                self.legacy(currency='INR', **changes)
                r = self.report()
                self.assertEqual(r['validation']['state'], 'COMMERCIAL_REVIEW_READY')
                self.assertFalse(r['commercial_review_ready'])
                self.assertTrue(r['consistency_blockers'])

    def test_synthetic_panel_failure_is_not_financial_failure(self):
        self.legacy(currency='INR')
        (self.founder / 'panel').mkdir()
        (self.founder / 'panel/results.json').write_text(json.dumps(
            dict(buys=0, passes=20, answered=20, buy_rate=0)), encoding='utf-8')
        r = self.report()
        self.assertEqual(r['legacy']['verdict'], 'Not yet')
        self.assertTrue(r['commercial_review_ready'])

    def test_minimal_ready_response_is_rejected(self):
        r = self.response({'state': 'COMMERCIAL_REVIEW_READY', 'blockers': []})
        self.assertFalse(r['commercial_review_ready'])
        self.assertIs(r['validation']['engineering_authorized'], False)

    def test_all_real_producer_states_preserved(self):
        self.assertEqual(self.report()['validation']['state'], 'COMMERCIAL_REVIEW_READY')
        (self.case / 'results.json').unlink()
        self.assertEqual(self.report()['validation']['state'], 'HYPOTHESIS_SUPPORTED')
        self.fixture.result['successes'] = 3
        self.fixture.build()
        self.assertEqual(self.report()['validation']['state'], 'PIVOT_OR_REJECT')
        self.fixture.result['successes'] = 5
        self.fixture.build()
        (self.case / 'economics.json').unlink()
        self.assertEqual(self.report()['validation']['state'], 'DEMAND_VALIDATED')
        (self.case / 'scope.json').unlink()
        self.assertEqual(self.report()['validation']['state'], 'UNVALIDATED')

    def test_response_contract_rejections(self):
        valid = self.fixture.report()
        variants = [None, [], dict(valid, schema_version=2), dict(valid, schema_version=True),
                    dict(valid, engineering_authorized=True), dict(valid, engineering_authorized=0),
                    dict(valid, as_of=(self.today - timedelta(days=1)).isoformat()), dict(valid, checks=[]),
                    dict(valid, blockers=''), dict(valid, state='READY'),
                    dict(valid, snapshot_sha256=None), dict(valid, snapshot_sha256='0'*64),
                    dict(valid, economics={}), dict(valid, authorization={'engineering_authorized': True})]
        for key in ('schema_version', 'as_of', 'engineering_authorized', 'checks', 'snapshot_sha256', 'economics'):
            missing = copy.deepcopy(valid)
            del missing[key]
            variants.append(missing)
        nested = copy.deepcopy(valid)
        nested['economics']['base']['engineering_authorized'] = True
        variants.append(nested)
        for value in variants:
            with self.subTest(value=value):
                r = self.response(value, activity='research', explicitly_authorized=True)
                self.assertFalse(r['commercial_review_ready'])
                self.assertIs(r['engineering_authorized'], False)
                self.assertIs(r['validation']['engineering_authorized'], False)
                self.assertTrue(r['activity_permitted'])
                json.dumps(r, allow_nan=False)

    def test_unsupported_currency_precision_fails_closed(self):
        for currency in ('JPY', 'KWD', 'XXX'):
            with self.subTest(currency=currency):
                self.fixture.scope['currency'] = currency
                self.fixture.result['currency'] = currency
                self.fixture.econ['currency'] = currency
                self.fixture.build()
                r = self.report()
                self.assertFalse(r['commercial_review_ready'])
                self.assertTrue(any('currency precision' in b for b in r['blockers']))

    def test_inconsistent_inputs(self):
        for change in ({'price': 99}, {'unit': 'cup'}, {'currency': 'USD'}):
            with self.subTest(change=change):
                self.legacy(**change)
                r = self.report()
                self.assertFalse(r['commercial_review_ready'])
                self.assertTrue(r['consistency_blockers'])

    def test_malformed_legacy(self):
        for raw in ('{', '{"price":NaN}', '{"price":1,"price":2}', '[]'):
            with self.subTest(raw=raw):
                (self.founder / 'numbers.json').write_text(raw, encoding='utf-8')
                self.assertFalse(self.report()['commercial_review_ready'])

    def test_legacy_domain_error_fails_closed(self):
        self.legacy(variable=[{'label': 'missing cost'}])
        r = self.report()
        self.assertFalse(r['commercial_review_ready'])
        self.assertTrue(r['blockers'])

    def test_legacy_nonfinite_coercions_fail_closed(self):
        for changes in ({'startup': [{'cost': 'Infinity'}]},
                        {'startup': [{'cost': 1e999}]},
                        {'variable': [{'cost': 'NaN'}], 'capacity_per_day': None},
                        {'fixed_monthly': [{'cost': '1e999'}]},
                        {'ramp_per_day': ['Infinity'] * 12}):
            with self.subTest(changes=changes):
                self.legacy(**changes)
                self.assertFalse(self.report()['commercial_review_ready'])

    def test_legacy_missing_required_field_fails_closed(self):
        self.legacy()
        path = self.founder / 'numbers.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        del data['price']
        path.write_text(json.dumps(data), encoding='utf-8')
        r = self.report(activity='research', explicitly_authorized=True)
        self.assertFalse(r['commercial_review_ready'])
        self.assertTrue(r['activity_permitted'])
        self.assertTrue(r['blockers'])

    def test_finite_inputs_overflow_fails_closed(self):
        for changes in ({'startup': [{'cost': 1e308}, {'cost': 1e308}]},
                        {'ramp_per_day': [1e306] * 12, 'capacity_per_day': None},
                        {'days_per_month': 1e308}):
            with self.subTest(changes=changes):
                self.legacy(**changes)
                self.assertFalse(self.report()['commercial_review_ready'])

    def test_legitimate_loss_sentinel_preserves_verdict(self):
        self.legacy(variable=[{'cost': 101}])
        r = self.report()
        self.assertEqual(r['legacy']['verdict'], 'Not yet')
        self.assertFalse(any('non-finite calculated' in b for b in r['blockers']))

    def test_missing_and_malformed_case(self):
        for raw in ('{', '[]', '{"schema_version":1,"schema_version":1}'):
            with self.subTest(raw=raw):
                (self.case / 'scope.json').write_text(raw, encoding='utf-8')
                self.assertEqual(self.report()['validation']['state'], 'UNVALIDATED')
        (self.case / 'scope.json').unlink()
        self.assertFalse(self.report()['commercial_review_ready'])

    def test_simulated_demand_rejected(self):
        self.fixture.result['kind'] = 'simulation'
        self.fixture.build()
        self.assertEqual(self.report()['validation']['state'], 'UNVALIDATED')

    def test_simulated_payment_artifact_rejected(self):
        self.fixture.result['evidence'][0]['kind'] = 'simulation'
        self.fixture.build()
        self.assertFalse(self.report()['commercial_review_ready'])

    def test_changed_linked_record_rejected(self):
        self.fixture.result['successes'] = 6
        self.fixture.write('results.json', self.fixture.result)
        self.assertEqual(self.report()['validation']['state'], 'UNVALIDATED')

    def test_commercial_conditions_remain_unresolved(self):
        self.fixture.result['eligible'] = 5
        self.fixture.build()
        self.assertFalse(self.report()['commercial_review_ready'])
        self.fixture.result['eligible'] = 20
        self.fixture.econ['available_cash_minor'] = 1
        self.fixture.build()
        self.assertFalse(self.report()['commercial_review_ready'])
        self.fixture.econ['available_cash_minor'] = 100000
        self.fixture.assumptions['entries'][0]['status'] = 'unknown'
        self.fixture.build()
        self.assertFalse(self.report()['commercial_review_ready'])

    def test_changed_scope_and_evidence(self):
        (self.case / 'evidence/payment.txt').write_text('changed', encoding='utf-8')
        self.assertFalse(self.report()['commercial_review_ready'])
        self.fixture.scope['price_minor'] = 20000
        self.fixture.write('scope.json', self.fixture.scope)
        self.assertFalse(self.report()['commercial_review_ready'])

    def test_review_boundaries(self):
        self.fixture.review['reviewed_by'] = 'Fixture A'
        self.fixture.build()
        self.assertFalse(self.report()['commercial_review_ready'])
        self.fixture.review['reviewed_by'] = 'Fixture Independent'
        self.fixture.review['snapshot_sha256'] = '0' * 64
        self.fixture.write('review.json', self.fixture.review)
        self.assertFalse(self.report()['commercial_review_ready'])

    def test_authorized_exploration(self):
        (self.case / 'scope.json').unlink()
        for activity in ('research', 'validation_prototype'):
            with self.subTest(activity=activity):
                self.assertFalse(self.report(activity=activity)['activity_permitted'])
                r = self.report(activity=activity, explicitly_authorized=True)
                self.assertTrue(r['activity_permitted'])
                self.assertFalse(r['engineering_authorized'])
        self.assertFalse(self.report(activity='engineering', explicitly_authorized=True)['activity_permitted'])
        self.assertFalse(self.report(activity='research', explicitly_authorized='true')['activity_permitted'])

    def test_unknown_activity_is_blocked(self):
        self.assertFalse(self.report(activity='deploy', explicitly_authorized=True)['activity_permitted'])

    def test_deterministic_and_read_only(self):
        self.legacy()
        def snapshot():
            return {str(p): p.read_bytes() for root in (self.case, self.founder) for p in root.rglob('*') if p.is_file()}
        before = snapshot()
        self.assertEqual(self.report(), self.report())
        self.assertEqual(before, snapshot())

    def test_cli(self):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
        cmd = [sys.executable, '-I', '-S', '-B', str(SCRIPT), '--reference-root', str(REFERENCES), '--founder-dir', str(self.founder), '--case-dir', str(self.case)]
        result = subprocess.run(cmd, capture_output=True, text=True, env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)['commercial_review_ready'])
        (self.case / 'review.json').unlink()
        result = subprocess.run(cmd, capture_output=True, text=True, env=env)
        self.assertEqual(result.returncode, 1)
        self.assertFalse(json.loads(result.stdout)['engineering_authorized'])


if __name__ == '__main__':
    unittest.main()
