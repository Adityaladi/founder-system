import copy
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / 'runtime/founder-validation-upgrade/skills' / 'founder-validation' / 'validate.py'
spec = importlib.util.spec_from_file_location('founder_validation', SCRIPT)
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)
TODAY = date(2026, 12, 9)

class ValidationTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / 'evidence').mkdir()
        self.scope = dict(schema_version=1, idea_id='synthetic-fixture', customer='fixture customers', problem='fixture problem', offer='fixture offer', market='fixture market', unit='sale', currency='INR', price_minor=10000)
        self.plan = dict(schema_version=1, approved_on='2026-11-10', starts_on='2026-11-11', ends_on='2026-11-30', approved_by='Fixture A', sampling_method='unique qualified test exposures', metric='paid_pilot', min_eligible=20, min_successes=4, min_rate_bps=2000, budget_minor=5000, threshold_rationale='synthetic testing only', max_evidence_age_days=90, hypothesis_evidence=[self.evidence('research.txt','simulation','2026-11-09')])
        self.result = dict(schema_version=1, completed_on='2026-11-30', metric='paid_pilot', currency='INR', price_minor=10000, reviewed_by='Fixture B', limitations='synthetic unit test fixture', kind='real_world', unique_eligible_and_net_paid=True, eligible=20, successes=5, spent_minor=3000, evidence=[self.evidence('payment.txt','redacted_paid_pilot','2026-11-29')])
        self.econ = dict(schema_version=1, reviewed_on='2026-12-01', reviewed_by='Fixture C', limitations='synthetic unit test fixture', currency='INR', evidence=[self.evidence('cost.txt','supplier_quote','2026-11-29')], startup_minor=10000, available_cash_minor=100000, required_reserve_minor=10000, scenarios={'base':dict(monthly_units=20,variable_per_unit_minor=4000,fixed_monthly_minor=10000,monthly_capacity=30),'downside':dict(monthly_units=10,variable_per_unit_minor=5000,fixed_monthly_minor=12000,monthly_capacity=25)})
        self.assumptions = dict(schema_version=1, reviewed_on='2026-12-01', reviewed_by='Fixture C', entries=[dict(id='A-'+cat, category=cat, critical=True, claim='Synthetic test claim', owner='Fixture C', limitations='fixture only', status='supported', evidence=[self.evidence(cat+'.txt', kind, '2026-11-29')]) for cat,kind in [('demand','redacted_paid_pilot'),('acquisition','redacted_experiment_log'),('cost','supplier_quote'),('feasibility','technical_test'),('constraints','rights_document')]])
        self.review = dict(schema_version=1, reviewed_on='2026-12-02', reviewed_by='Fixture D', decision='recommend_engineering_review', verified_real_evidence=True, verified_financial_assumptions=True, checked_material_contradictions=True, limitations='synthetic unit test fixture, never use as real evidence')
        self.build()
    def evidence(self, name, kind, when):
        p=self.root/'evidence'/name; p.write_text('SYNTHETIC TEST FIXTURE ONLY '+name,encoding='utf-8')
        return dict(path='evidence/'+name,kind=kind,observed_on=when,source='Synthetic fixture, not real evidence',sha256=v.digest(p.read_bytes()))
    def write(self,name,obj):
        p=self.root/name; p.write_text(json.dumps(obj,sort_keys=True),encoding='utf-8'); return v.digest(p.read_bytes())
    def build(self, review=True):
        (self.root/'review.json').unlink(missing_ok=True)
        self.plan['scope_sha256']=self.write('scope.json',self.scope)
        self.result['plan_sha256']=self.write('plan.json',self.plan)
        self.econ['results_sha256']=self.write('results.json',self.result)
        self.econ['scope_sha256']=self.plan['scope_sha256']
        self.assumptions['economics_sha256']=self.write('economics.json',self.econ)
        self.assumptions['scope_sha256']=self.plan['scope_sha256']
        self.assumptions['results_sha256']=self.econ['results_sha256']
        self.write('assumptions.json',self.assumptions)
        if review:
            snap=self.report()['snapshot_sha256']
            if snap:
                self.review['snapshot_sha256']=snap; self.write('review.json',self.review)
    def report(self, today=TODAY): return v.evaluate(self.root,today)
    def state(self,expected):
        r=self.report(); self.assertEqual(r['state'],expected,r); self.assertFalse(r['engineering_authorized']); return r
    def test_valid(self): self.state('COMMERCIAL_REVIEW_READY')
    def test_deterministic(self): self.assertEqual(self.report(),self.report())
    def test_missing_scope(self): (self.root/'scope.json').unlink(); self.state('UNVALIDATED')
    def test_missing_plan(self): (self.root/'plan.json').unlink(); self.state('UNVALIDATED')
    def test_missing_result(self): (self.root/'results.json').unlink(); self.state('HYPOTHESIS_SUPPORTED')
    def test_missing_econ(self): (self.root/'economics.json').unlink(); self.state('DEMAND_VALIDATED')
    def test_missing_assumptions(self): (self.root/'assumptions.json').unlink(); self.state('DEMAND_VALIDATED')
    def test_unknown_critical(self): self.assumptions['entries'][0]['status']='unknown'; self.build(); self.state('DEMAND_VALIDATED')
    def test_contradicted_critical(self): self.assumptions['entries'][0]['status']='contradicted'; self.build(); self.state('DEMAND_VALIDATED')
    def test_missing_category(self): self.assumptions['entries'].pop(); self.build(); self.state('DEMAND_VALIDATED')
    def test_simulation_support(self): self.assumptions['entries'][0]['evidence'][0]['kind']='simulation'; self.build(); self.state('UNVALIDATED')
    def test_duplicate_assumption(self): self.assumptions['entries'].append(copy.deepcopy(self.assumptions['entries'][0])); self.build(); self.state('UNVALIDATED')
    def test_changed_assumptions(self): self.assumptions['entries'][0]['claim']='changed'; self.write('assumptions.json',self.assumptions); self.state('UNVALIDATED')
    def test_missing_review(self): (self.root/'review.json').unlink(); self.state('DEMAND_VALIDATED')
    def test_synthetic_kind(self): self.result['kind']='simulation'; self.build(); self.state('UNVALIDATED')
    def test_synthetic_evidence(self): self.result['evidence'][0]['kind']='simulation'; self.build(); self.state('UNVALIDATED')
    def test_waitlist_not_paid(self): self.plan['metric']='waitlist'; self.result['metric']='waitlist'; self.build(); self.state('UNVALIDATED')
    def test_low_rate(self): self.result['successes']=3; self.build(); self.state('PIVOT_OR_REJECT')
    def test_small_sample(self): self.result['eligible']=5; self.result['successes']=5; self.build(); self.state('HYPOTHESIS_SUPPORTED')
    def test_bad_counts(self): self.result['successes']=21; self.build(); self.state('UNVALIDATED')
    def test_boolean_counts(self): self.result['successes']=True; self.build(); self.state('UNVALIDATED')
    def test_missing_unique_attestation(self): self.result['unique_eligible_and_net_paid']=False; self.build(); self.state('UNVALIDATED')
    def test_budget(self): self.result['spent_minor']=5001; self.build(); self.state('UNVALIDATED')
    def test_price_changed(self): self.scope['price_minor']=20000; self.write('scope.json',self.scope); self.state('UNVALIDATED')
    def test_plan_changed(self): self.plan['min_successes']=1; self.write('plan.json',self.plan); self.state('UNVALIDATED')
    def test_result_changed(self): self.result['successes']=6; self.write('results.json',self.result); self.state('UNVALIDATED')
    def test_econ_changed(self): self.econ['available_cash_minor']=110000; self.write('economics.json',self.econ); self.state('UNVALIDATED')
    def test_evidence_changed(self): (self.root/'evidence/payment.txt').write_text('changed'); self.state('UNVALIDATED')
    def test_evidence_stale(self): self.assertEqual(self.report(date(2027,4,1))['state'],'UNVALIDATED')
    def test_backdated_plan(self): self.plan['approved_on']='2026-11-12'; self.build(); self.state('UNVALIDATED')
    def test_evidence_predates_start(self): self.result['evidence'][0]['observed_on']='2026-11-10'; self.build(); self.state('UNVALIDATED')
    def test_outside_window(self): self.result['completed_on']='2026-12-01'; self.build(); self.state('UNVALIDATED')
    def test_currency_mismatch(self): self.result['currency']='USD'; self.build(); self.state('UNVALIDATED')
    def test_economic_loss(self): self.econ['scenarios']['base']['fixed_monthly_minor']=200000; self.econ['scenarios']['downside']['fixed_monthly_minor']=200000; self.build(); self.state('DEMAND_VALIDATED')
    def test_cash_floor(self): self.econ['available_cash_minor']=1; self.build(); self.state('DEMAND_VALIDATED')
    def test_downside_not_stressed(self): self.econ['scenarios']['downside']=copy.deepcopy(self.econ['scenarios']['base']); self.build(); self.state('UNVALIDATED')
    def test_capacity(self): self.econ['scenarios']['base']['monthly_capacity']=1; self.build(); self.state('UNVALIDATED')
    def test_review_same_person(self): self.review['reviewed_by']='fixture a'; self.build(); self.state('UNVALIDATED')
    def test_review_no_attestation(self): self.review['checked_material_contradictions']=False; self.build(); self.state('UNVALIDATED')
    def test_review_rejected(self): self.review['decision']='reject'; self.build(); self.state('UNVALIDATED')
    def test_traversal(self): self.result['evidence'][0]['path']='evidence/../scope.json'; self.build(); self.state('UNVALIDATED')
    def test_duplicate_evidence(self): self.result['evidence']*=2; self.build(); self.state('UNVALIDATED')
    def test_symlink(self):
        p=self.root/'evidence/payment.txt'; q=self.root/'evidence/other.txt'; p.rename(q)
        try: p.symlink_to(q)
        except OSError: self.skipTest('symlink unavailable')
        self.state('UNVALIDATED')
    def test_duplicate_json(self): (self.root/'scope.json').write_text('{"schema_version":1,"schema_version":1}'); self.state('UNVALIDATED')
    def test_nonfinite_json(self): (self.root/'scope.json').write_text('{"schema_version":1,"price_minor":NaN}'); self.state('UNVALIDATED')
    def test_cli_exit_codes(self):
        cmd=[sys.executable,str(SCRIPT),'--dir',str(self.root),'--as-of',str(TODAY),'--check']
        self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
        (self.root/'review.json').unlink()
        self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
    def test_read_only(self):
        before={str(p.relative_to(self.root)):p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        self.report(); after={str(p.relative_to(self.root)):p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        self.assertEqual(before,after)

if __name__=='__main__': unittest.main()
