#!/usr/bin/env python3
"""Additive business validation gate. Python 3.8+, standard library, read-only.
Does not authenticate external evidence or authorize engineering work.
"""
import argparse
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

VERSION = 1
MAX_BYTES = 16 * 1024 * 1024
HEX = re.compile(r'[0-9a-f]{64}\Z')
ASSUMPTION_KINDS = {
    'demand': {'redacted_payment_record', 'redacted_paid_pilot', 'redacted_paid_preorder'},
    'acquisition': {'redacted_experiment_log', 'actual_operating_cost', 'redacted_payment_record'},
    'cost': {'redacted_invoice', 'supplier_quote', 'actual_operating_cost', 'approved_budget'},
    'feasibility': {'technical_test', 'public_research'},
    'constraints': {'rights_document', 'public_research', 'approved_budget', 'technical_test'},
}

class Invalid(ValueError):
    pass

def require(condition, message):
    if not condition:
        raise Invalid(message)

def integer(value, name, minimum=0):
    require(type(value) is int and minimum <= value <= 10**15, name + ': invalid integer')
    return value

def string(value, name):
    require(isinstance(value, str) and bool(value.strip()), name + ': required text')
    return value.strip()

def day(value, name):
    require(isinstance(value, str) and bool(re.fullmatch(r'\d{4}-\d{2}-\d{2}', value)), name + ': ISO date required')
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise Invalid(name + ': invalid date')

def digest(data):
    return hashlib.sha256(data).hexdigest()

def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, 'duplicate JSON key: ' + key)
        obj[key] = value
    return obj

def bad_constant(value):
    raise Invalid('non-finite JSON number: ' + value)

def read_bytes(root, relative):
    require(isinstance(relative, str) and relative and '\\' not in relative and ':' not in relative, 'invalid relative path')
    parts = relative.split('/')
    require(all(p not in ('', '.', '..') for p in parts), 'unsafe relative path: ' + relative)
    target = root
    for part in parts:
        target = target / part
        require(not target.is_symlink(), 'symlink rejected: ' + relative)
    require(target.resolve().is_relative_to(root) if hasattr(target, 'is_relative_to') else root in target.resolve().parents, 'path escapes case directory')
    require(target.is_file(), 'missing file: ' + relative)
    with target.open('rb') as f:
        data = f.read(MAX_BYTES + 1)
    require(len(data) <= MAX_BYTES, 'file exceeds limit: ' + relative)
    return data

def load(root, relative):
    raw = read_bytes(root, relative)
    try:
        obj = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_keys, parse_constant=bad_constant)
    except (UnicodeError, ValueError, RecursionError) as e:
        raise Invalid(relative + ': ' + str(e))
    require(isinstance(obj, dict), relative + ': object required')
    require(type(obj.get('schema_version')) is int and obj['schema_version'] == VERSION, relative + ': unsupported schema version')
    return obj, digest(raw)

def optional(root, relative):
    p = root / relative
    return load(root, relative) if p.exists() or p.is_symlink() else (None, None)

def match_hash(value, expected, name):
    require(isinstance(value, str) and HEX.fullmatch(value) and value == expected, name + ': changed or incorrect digest')

def artifact(root, ref, observed, today, max_age, allowed, earliest=None):
    require(isinstance(ref, dict), 'artifact reference must be an object')
    path = string(ref.get('path'), 'artifact path')
    require(path.startswith('evidence/'), 'artifact must be under evidence/')
    kind = string(ref.get('kind'), 'artifact kind')
    require(kind in allowed, 'evidence kind not eligible: ' + kind)
    string(ref.get('source'), 'artifact provenance')
    when = day(ref.get('observed_on'), 'artifact observed_on')
    require(when <= observed <= today, 'evidence date exceeds record date or evaluation date')
    require(earliest is None or earliest <= when, 'experiment evidence predates registered start')
    require((today - when).days <= max_age, 'stale evidence: ' + path)
    actual = digest(read_bytes(root, path))
    match_hash(ref.get('sha256'), actual, path)
    return path, actual

def refs(root, values, observed, today, age, allowed, earliest=None):
    require(isinstance(values, list) and bool(values), 'evidence references required')
    out = {}
    for value in values:
        path, sha = artifact(root, value, observed, today, age, allowed, earliest)
        require(path not in out and sha not in out.values(), 'duplicate evidence artifact')
        out[path] = sha
    return out

def merge_artifacts(target, incoming):
    for path, sha in incoming.items():
        require(path not in target or target[path] == sha, 'artifact changed during evaluation')
        target[path] = sha

def snapshot(hashes, artifacts):
    return digest(json.dumps({'files': hashes, 'artifacts': artifacts}, sort_keys=True, separators=(',', ':')).encode('utf-8'))

def evaluate(root, today=None):
    root = Path(root).resolve()
    today = today or date.today()
    report = {'schema_version': VERSION, 'as_of': today.isoformat(), 'state': 'UNVALIDATED',
              'engineering_authorized': False, 'checks': [], 'blockers': [], 'snapshot_sha256': None}
    hashes, artifacts = {}, {}
    def passed(label):
        report['checks'].append(label)
    def block(message):
        report['blockers'].append(message)
        return report
    try:
        scope, scope_hash = optional(root, 'scope.json')
        if scope is None:
            return block('Missing scope.json')
        hashes['scope.json'] = scope_hash
        for key in ('idea_id', 'customer', 'problem', 'offer', 'market', 'unit'):
            string(scope.get(key), 'scope.' + key)
        require(isinstance(scope.get('currency'), str) and re.fullmatch(r'[A-Z]{3}', scope['currency']), 'scope currency must be three uppercase letters')
        price = integer(scope.get('price_minor'), 'scope.price_minor', 1)
        passed('Scope and priced offer specified')
        plan, plan_hash = optional(root, 'plan.json')
        if plan is None:
            return block('Missing human-reviewed, pre-registered experiment plan')
        hashes['plan.json'] = plan_hash
        match_hash(plan.get('scope_sha256'), scope_hash, 'plan scope')
        approved = day(plan.get('approved_on'), 'plan approved_on')
        start = day(plan.get('starts_on'), 'plan starts_on')
        end = day(plan.get('ends_on'), 'plan ends_on')
        require(approved < start <= end and approved <= today, 'plan approval must precede experiment start')
        string(plan.get('approved_by'), 'plan approved_by (human attestation)')
        string(plan.get('sampling_method'), 'sampling method')
        metric = plan.get('metric')
        require(metric in ('paid_customer', 'paid_pilot', 'paid_preorder'), 'primary metric must be paid behaviour; waitlists and simulations are exploratory')
        min_sample = integer(plan.get('min_eligible'), 'plan.min_eligible', 1)
        min_success = integer(plan.get('min_successes'), 'plan.min_successes', 1)
        rate = integer(plan.get('min_rate_bps'), 'plan.min_rate_bps', 1)
        age = integer(plan.get('max_evidence_age_days'), 'plan.max_evidence_age_days', 1)
        require(rate <= 10000 and min_success <= min_sample, 'invalid experiment thresholds')
        budget = integer(plan.get('budget_minor'), 'plan.budget_minor')
        string(plan.get('threshold_rationale'), 'threshold rationale')
        merge_artifacts(artifacts, refs(root, plan.get('hypothesis_evidence'), approved, today, age,
             {'public_research', 'customer_interview', 'simulation', 'founder_observation'}))
        # Hypothesis is intentionally non-commercial; plan provenance is self-attested.
        report['state'] = 'HYPOTHESIS_SUPPORTED'
        passed('Scoped hypothesis evidence and experiment criteria present (not demand proof)')
        result, result_hash = optional(root, 'results.json')
        if result is None:
            return block('No real-world experiment results')
        hashes['results.json'] = result_hash
        match_hash(result.get('plan_sha256'), plan_hash, 'result plan')
        completed = day(result.get('completed_on'), 'result completed_on')
        require(start <= completed <= end and completed <= today, 'result outside registered window')
        require((today - completed).days <= age, 'experiment result stale')
        require(result.get('metric') == metric and result.get('currency') == scope['currency'], 'result metric or currency differs from plan')
        require(integer(result.get('price_minor'), 'result price', 1) == price, 'experiment price differs from scope')
        string(result.get('reviewed_by'), 'result reviewed_by (human attestation)')
        string(result.get('limitations'), 'experiment limitations')
        require(result.get('kind') == 'real_world', 'synthetic or unspecified results cannot establish demand')
        require(result.get('unique_eligible_and_net_paid') is True, 'human attestation of unique eligible buyers and net paid successes required')
        n = integer(result.get('eligible'), 'result eligible', 1)
        k = integer(result.get('successes'), 'result successes')
        require(k <= n, 'successes exceed eligible exposures')
        spent = integer(result.get('spent_minor'), 'experiment spend')
        require(spent <= budget, 'experiment exceeded approved budget; review required')
        merge_artifacts(artifacts, refs(root, result.get('evidence'), completed, today, age,
            {'redacted_payment_record', {'paid_customer': 'redacted_payment_record', 'paid_pilot': 'redacted_paid_pilot', 'paid_preorder': 'redacted_paid_preorder'}[metric]}, earliest=start))
        if n < min_sample:
            return block('Sample below preregistered minimum; demand inconclusive')
        if k < min_success or k * 10000 < rate * n:
            report['state'] = 'PIVOT_OR_REJECT'
            return block('Real experiment missed preregistered success criteria')
        report['state'] = 'DEMAND_VALIDATED'
        passed('Paid-behaviour evidence meets preregistered thresholds, subject to human verification')
        econ, econ_hash = optional(root, 'economics.json')
        if econ is None:
            return block('Missing scoped economics and downside analysis')
        hashes['economics.json'] = econ_hash
        match_hash(econ.get('scope_sha256'), scope_hash, 'economics scope')
        match_hash(econ.get('results_sha256'), result_hash, 'economics demand result')
        when = day(econ.get('reviewed_on'), 'economics reviewed_on')
        require(completed <= when <= today, 'economics review predates experiment or is in the future')
        string(econ.get('reviewed_by'), 'economics reviewed_by (human attestation)')
        string(econ.get('limitations'), 'economics limitations')
        require(econ.get('currency') == scope['currency'], 'economics currency mismatch')
        merge_artifacts(artifacts, refs(root, econ.get('evidence'), when, today, age,
            {'redacted_invoice', 'supplier_quote', 'actual_operating_cost', 'redacted_payment_record', 'approved_budget'}))
        scenarios = econ.get('scenarios')
        require(isinstance(scenarios, dict) and set(scenarios) == {'base', 'downside'}, 'base and downside economics required')
        startup = integer(econ.get('startup_minor'), 'startup spend')
        available = integer(econ.get('available_cash_minor'), 'available cash')
        reserve = integer(econ.get('required_reserve_minor'), 'required reserve')
        model = {}
        for name in ('base', 'downside'):
            sc = scenarios[name]
            require(isinstance(sc, dict), 'scenario object required')
            units = integer(sc.get('monthly_units'), name + ' monthly units', 1)
            variable = integer(sc.get('variable_per_unit_minor'), name + ' variable cost')
            fixed = integer(sc.get('fixed_monthly_minor'), name + ' fixed monthly cost')
            capacity = integer(sc.get('monthly_capacity'), name + ' capacity', 1)
            require(units <= capacity, name + ' exceeds capacity')
            contribution = price - variable
            monthly = units * contribution - fixed
            model[name] = {'units': units, 'variable': variable, 'fixed': fixed, 'capacity': capacity,
                           'contribution_minor': contribution, 'monthly_operating_minor': monthly,
                           'cash_floor_minor': startup + reserve + max(0, -monthly) * 3}
        b, d = model['base'], model['downside']
        require(d['units'] <= b['units'] and d['variable'] >= b['variable'] and d['fixed'] >= b['fixed'] and d['capacity'] <= b['capacity'], 'downside must not improve base assumptions')
        require(any(d[key] != b[key] for key in ('units', 'variable', 'fixed', 'capacity')), 'downside must stress at least one assumption')
        report['economics'] = model
        if b['contribution_minor'] <= 0 or b['monthly_operating_minor'] <= 0 or d['contribution_minor'] <= 0 or available < max(b['cash_floor_minor'], d['cash_floor_minor']):
            return block('Base economics, downside contribution or three-month stress cash floor failed')
        passed('Simplified base/downside economics and cash floor pass; full CFO review still required')
        assumptions, assumptions_hash = optional(root, 'assumptions.json')
        if assumptions is None:
            return block('Missing material assumption register')
        hashes['assumptions.json'] = assumptions_hash
        match_hash(assumptions.get('scope_sha256'), scope_hash, 'assumptions scope')
        match_hash(assumptions.get('results_sha256'), result_hash, 'assumptions demand result')
        match_hash(assumptions.get('economics_sha256'), econ_hash, 'assumptions economics')
        recorded = day(assumptions.get('reviewed_on'), 'assumptions reviewed_on')
        require(when <= recorded <= today, 'assumption register review date invalid')
        string(assumptions.get('reviewed_by'), 'assumptions reviewed_by')
        entries = assumptions.get('entries')
        require(isinstance(entries, list) and bool(entries), 'assumption entries required')
        ids, covered, unresolved = set(), set(), []
        for entry in entries:
            require(isinstance(entry, dict), 'assumption entry must be an object')
            ident = string(entry.get('id'), 'assumption id')
            require(ident not in ids, 'duplicate assumption id: ' + ident)
            ids.add(ident)
            category = entry.get('category')
            require(isinstance(category, str) and category in ASSUMPTION_KINDS, 'invalid assumption category')
            for field in ('claim', 'owner', 'limitations'):
                string(entry.get(field), 'assumption ' + field)
            critical = entry.get('critical')
            require(type(critical) is bool, 'assumption critical must be boolean')
            status = entry.get('status')
            require(status in ('supported', 'unknown', 'contradicted'), 'invalid assumption status')
            if critical:
                covered.add(category)
            if status == 'supported':
                merge_artifacts(artifacts, refs(root, entry.get('evidence'), recorded, today, age, ASSUMPTION_KINDS[category]))
            else:
                ev = entry.get('evidence', [])
                require(isinstance(ev, list), 'assumption evidence must be a list')
                if status == 'contradicted':
                    require(bool(ev), 'contradiction evidence required')
                if ev:
                    merge_artifacts(artifacts, refs(root, ev, recorded, today, age, ASSUMPTION_KINDS[category] | {'simulation', 'customer_interview', 'founder_observation'}))
                if critical:
                    unresolved.append(ident + ': ' + status)
        missing = sorted(set(ASSUMPTION_KINDS) - covered)
        if missing:
            return block('Missing critical assumption categories: ' + ', '.join(missing))
        if unresolved:
            return block('Unresolved critical assumptions: ' + ', '.join(unresolved))
        passed('Required material assumption categories have supporting artifacts')
        report['snapshot_sha256'] = snapshot(hashes, artifacts)
        review, _ = optional(root, 'review.json')
        if review is None:
            return block('Independent human review of this exact evidence snapshot required')
        match_hash(review.get('snapshot_sha256'), report['snapshot_sha256'], 'review snapshot')
        review_day = day(review.get('reviewed_on'), 'review reviewed_on')
        require(recorded <= review_day <= today, 'review date is invalid')
        reviewer = string(review.get('reviewed_by'), 'review reviewed_by')
        require(reviewer.casefold() not in {plan['approved_by'].strip().casefold(), result['reviewed_by'].strip().casefold(), econ['reviewed_by'].strip().casefold(), assumptions['reviewed_by'].strip().casefold()}, 'reviewer must be separately identified from prior attestations')
        require(review.get('decision') == 'recommend_engineering_review', 'review has not recommended engineering review')
        require(review.get('verified_real_evidence') is True and review.get('verified_financial_assumptions') is True and review.get('checked_material_contradictions') is True, 'explicit human attestations required')
        string(review.get('limitations'), 'review limitations')
        report['state'] = 'COMMERCIAL_REVIEW_READY'
        passed('Human review attestation bound to current evidence snapshot')
        return report
    except (Invalid, OSError, UnicodeError, RecursionError) as exc:
        # Never retain an optimistic state on malformed/stale/changed input.
        report['state'] = 'UNVALIDATED'
        report['snapshot_sha256'] = None
        return block(str(exc))

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dir', default='founder/validation', help='case directory')
    parser.add_argument('--as-of', help='ISO date for reproducible testing only; defaults to system date')
    parser.add_argument('--check', action='store_true', help='exit 0 only when commercial review ready; otherwise 1')
    args = parser.parse_args(argv)
    try:
        today = day(args.as_of, '--as-of') if args.as_of else date.today()
    except Invalid as exc:
        parser.error(str(exc))
    report = evaluate(args.dir, today)
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True))
    return 0 if not args.check or report['state'] == 'COMMERCIAL_REVIEW_READY' else 1

if __name__ == '__main__':
    sys.exit(main())
