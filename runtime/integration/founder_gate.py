"""Read-only orchestration of the protected Founder tools; no business formulas."""
import sys
if __name__ == '__main__' and not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    raise SystemExit('Use isolated release entrypoint: python -I -S -B integration/founder_run.py')
import hashlib
import argparse
from decimal import Decimal
from datetime import date
import importlib.util
import json
import math
import re
from pathlib import Path
import sys
import stat

# Minimal trusted bootstrap: check paths and helper hash BEFORE executing it.
_helper = Path(__file__).absolute().with_name('founder_security.py')
_pin_file = _helper.with_name('executable-pins.json')
for _target in (Path(__file__).absolute(), _helper, _pin_file):
    for _ancestor in (_target,) + tuple(_target.parents):
        _info = _ancestor.lstat()
        if stat.S_ISLNK(_info.st_mode) or getattr(_info, 'st_file_attributes', 0) & 0x400:
            raise ValueError('Bootstrap symbolic link or reparse point rejected')
_bootstrap_bytes = {}
for _target in (_helper, _pin_file):
    with _target.open('rb') as _handle:
        _data = _handle.read(2 * 1024 * 1024 + 1)
    if len(_data) > 2 * 1024 * 1024:
        raise ValueError('Bootstrap resource budget exceeded')
    _bootstrap_bytes[_target.name] = _data
if hashlib.sha256(_bootstrap_bytes[_helper.name]).hexdigest() != json.loads(
        _bootstrap_bytes[_pin_file.name])['founder_security.py']:
    raise ValueError('Security helper hash mismatch')
_key = '_founder_security_' + hashlib.sha256(str(_helper).encode()).hexdigest()
security = sys.modules.get(_key)
if security is None or getattr(security, '_verified_source', None) != hashlib.sha256(_bootstrap_bytes[_helper.name]).hexdigest():
    _spec = importlib.util.spec_from_file_location(_key, _helper)
    security = importlib.util.module_from_spec(_spec)
    exec(compile(_bootstrap_bytes[_helper.name], str(_helper), 'exec'), security.__dict__)
    security._verified_source = hashlib.sha256(_bootstrap_bytes[_helper.name]).hexdigest()
    sys.modules[_key] = security
MAX_READ_BYTES = 8 * 1024 * 1024
MAX_READS = 256


# Deliberately bounded precision support, not an inferred ISO currency registry.
MINOR_EXPONENTS = {'INR': 2}
VALIDATION_CHECKS = (
    'Scope and priced offer specified',
    'Scoped hypothesis evidence and experiment criteria present (not demand proof)',
    'Paid-behaviour evidence meets preregistered thresholds, subject to human verification',
    'Simplified base/downside economics and cash floor pass; full CFO review still required',
    'Required material assumption categories have supporting artifacts',
    'Human review attestation bound to current evidence snapshot',
)


def _require(condition, message):
    if not condition:
        raise ValueError('Validator response contract: ' + message)


def _validation_response(value, validator, case, evaluation_date):
    """Pin the complete schema-1 producer contract before exposing its response."""
    security.check_json(value)
    required = {'schema_version', 'as_of', 'state', 'engineering_authorized',
                'checks', 'blockers', 'snapshot_sha256'}
    _require(type(value) is dict and required <= value.keys()
             and value.keys() <= required | {'economics'}, 'unexpected or missing fields')
    _require(type(value['schema_version']) is int and value['schema_version'] == 1,
             'unsupported schema version')
    _require(value['engineering_authorized'] is False, 'engineering authorization must be false')
    _require(value['as_of'] == evaluation_date.isoformat(), 'evaluation date mismatch')
    state = value['state']
    lengths = {'UNVALIDATED': range(6), 'HYPOTHESIS_SUPPORTED': (2,),
               'PIVOT_OR_REJECT': (2,), 'DEMAND_VALIDATED': (3, 4, 5),
               'COMMERCIAL_REVIEW_READY': (6,)}
    _require(type(state) is str and state in lengths, 'unknown state')
    checks, blockers = value['checks'], value['blockers']
    _require(type(checks) is list and all(type(c) is str for c in checks)
             and len(checks) in lengths[state]
             and checks == list(VALIDATION_CHECKS[:len(checks)]), 'invalid check sequence')
    _require(type(blockers) is list and all(type(b) is str and b.strip() for b in blockers),
             'blockers must be text list')
    ready = state == 'COMMERCIAL_REVIEW_READY'
    _require((not blockers) if ready else bool(blockers), 'state/blocker contradiction')
    snapshot = value['snapshot_sha256']
    _require(snapshot is None or type(snapshot) is str and re.fullmatch('[0-9a-f]{64}', snapshot),
             'invalid snapshot digest')
    _require((snapshot is not None) == (state in ('DEMAND_VALIDATED', 'COMMERCIAL_REVIEW_READY')
                                     and len(checks) >= 5), 'snapshot/state contradiction')
    _require('economics' in value or len(checks) < 4, 'missing economics')
    if 'economics' in value:
        economics = value['economics']
        _require(type(economics) is dict and set(economics) == {'base', 'downside'}, 'economics scenarios')
        fields = {'units', 'variable', 'fixed', 'capacity', 'contribution_minor',
                  'monthly_operating_minor', 'cash_floor_minor'}
        for scenario in economics.values():
            _require(type(scenario) is dict and set(scenario) == fields
                     and all(type(n) is int for n in scenario.values()), 'economics fields/types')
            _require(0 < scenario['units'] <= scenario['capacity']
                     and min(scenario[k] for k in ('variable', 'fixed', 'cash_floor_minor')) >= 0,
                     'economics bounds')
        if len(checks) >= 4:
            _require(economics['base']['contribution_minor'] > 0
                     and economics['base']['monthly_operating_minor'] > 0
                     and economics['downside']['contribution_minor'] > 0, 'economics readiness contradiction')
    if snapshot is not None:
        # Review-less DEMAND_VALIDATED may carry a snapshot, but READY must
        # bind the existing human review to that exact reported digest.
        if ready:
            review, _ = validator.load(case, 'review.json')
            _require(review.get('snapshot_sha256') == snapshot, 'review snapshot mismatch')
            _require(review.get('decision') == 'recommend_engineering_review'
                     and all(review.get(k) is True for k in ('verified_real_evidence',
                         'verified_financial_assumptions', 'checked_material_contradictions')),
                     'missing review attestations')
    return value


def resources(reference_root):
    root = security.verify_references(reference_root)
    paths = {
        'validator': root / 'founder-validation-upgrade/skills/founder-validation/validate.py',
        'validation_manifest': root / 'founder-validation-upgrade/skills/founder-validation/SKILL.md',
        'schema': root / 'founder-validation-upgrade/README.md',
        'plan': root / 'founder-skill/skills/founder-plan/compile.py',
        'cfo': root / 'founder-skill/skills/founder-cfo/unit_economics.py',
    }
    for name, path in paths.items():
        security.safe_path(path)
        if not path.is_file():
            raise ValueError('Missing local resource: ' + name)
    return paths


def _module(path, name):
    path = security.safe_path(path)
    raw = security.verify_file(path.parents[3], path.relative_to(path.parents[3]).as_posix())
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module


def _object(validator, root, name):
    # Reuse bounded, path-checked reads and strict JSON checks from the validator.
    raw = validator.read_bytes(root, name)
    data = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=validator.unique_keys,
                      parse_constant=validator.bad_constant)
    if not isinstance(data, dict):
        raise ValueError(name + ': object required')
    security.check_json(data)
    return data


def _current_snapshot(validator, case):
    hashes, artifacts = {}, {}
    for name in ('scope.json', 'plan.json', 'results.json', 'economics.json', 'assumptions.json'):
        obj, sha = validator.load(case, name)
        hashes[name] = sha
        stack = [obj]
        while stack:
            current = stack.pop()
            if isinstance(current, dict):
                if 'path' in current and 'sha256' in current:
                    path = current['path']
                    if not isinstance(path, str) or not path.startswith('evidence/'):
                        raise ValueError('Invalid snapshot artifact path')
                    actual = validator.digest(validator.read_bytes(case, path))
                    if actual != current['sha256'] or path in artifacts and artifacts[path] != actual:
                        raise ValueError('Current evidence snapshot mismatch')
                    artifacts[path] = actual
                stack.extend(current.values())
            elif isinstance(current, list):
                stack.extend(current)
    return validator.snapshot(hashes, artifacts)


def _review_binding(validator, case, founder, snapshot, evaluation_date):
    path = founder / 'numbers.json'
    legacy_hash = validator.digest(validator.read_bytes(founder, 'numbers.json')) if path.exists() else None
    binding = {'validation_snapshot_sha256': snapshot, 'legacy_cfo_sha256': legacy_hash}
    review, _ = validator.load(case, 'gate-review.json')
    expected = {'schema_version', 'validation_snapshot_sha256', 'legacy_cfo_sha256',
                'reviewed_on', 'reviewed_by', 'verified_legacy_cfo_inputs', 'decision', 'limitations'}
    _require(set(review) == expected, 'gate review fields')
    _require(all(review.get(k) == v for k, v in binding.items()), 'legacy CFO review binding mismatch')
    when = validator.day(review.get('reviewed_on'), 'gate review date')
    source_review, _ = validator.load(case, 'review.json')
    source_day = validator.day(source_review['reviewed_on'], 'review date')
    _require(source_day <= when <= evaluation_date
             and (evaluation_date - source_day).days <= 30
             and (evaluation_date - when).days <= 30, 'stale gate review')
    _require(review.get('reviewed_by') == source_review['reviewed_by']
             and review.get('verified_legacy_cfo_inputs') is True
             and review.get('decision') == 'recommend_engineering_review'
             and type(review.get('limitations')) is str and bool(review['limitations'].strip()),
             'gate human review attestation required')
    return binding


def _finite(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float, str)) or not math.isfinite(float(value)):
        raise ValueError(label + ': finite numeric value required')


def _legacy_numbers(data):
    # Validate representation, not the protected calculator's financial rules.
    for key in ('price', 'days_per_month', 'plan_per_day', 'capacity_per_day'):
        if key in data and not (key == 'capacity_per_day' and data[key] is None):
            _finite(data[key], key)
    for key in ('variable', 'fixed_monthly', 'startup'):
        items = data.get(key)
        if items is not None:
            if not isinstance(items, list):
                raise ValueError(key + ': list required')
            for item in items:
                if not isinstance(item, dict) or 'cost' not in item:
                    raise ValueError(key + ': cost required')
                _finite(item['cost'], key + '.cost')
    ramp = data.get('ramp_per_day')
    if ramp is not None:
        if not isinstance(ramp, list):
            raise ValueError('ramp_per_day: list required')
        for value in ramp:
            _finite(value, 'ramp_per_day')


def _calculated_numbers(data):
    """Reject overflow in existing results without recalculating business rules."""
    def visit(value, path):
        if isinstance(value, float) and not math.isfinite(value):
            # These are deliberate representations in the protected calculator.
            if math.isinf(value) and (
                path == 'breakeven_per_day' and data['contribution'] <= 0
                or path == 'margin_at_plan' and data['plan_per_day'] == 0
            ):
                return
            raise ValueError('non-finite calculated legacy value: ' + path)
        if isinstance(value, dict):
            for key, child in value.items():
                visit(child, path + '.' + key if path else key)
        elif isinstance(value, list):
            for index, child in enumerate(value):
                visit(child, path + '[' + str(index) + ']')
    if data is not None:
        visit(data, '')


def _evaluate(reference_root, founder_dir, case_dir, activity='commercial_review',
             explicitly_authorized=False, today=None):
    """Authorization is supplied by the caller, never established by this report.

    today is an API-only test clock; the CLI always uses the actual system date.
    Missing legacy numbers are Incomplete, not a substitute for scoped evidence.
    """
    evaluation_date = today or date.today()
    report = {
        'schema_version': 1,
        'legacy': {'verdict': 'Unavailable', 'checks': []},
        'validation': {'schema_version': 1, 'as_of': evaluation_date.isoformat(),
                       'state': 'UNVALIDATED', 'engineering_authorized': False,
                       'checks': [], 'blockers': ['Validator result unavailable'],
                       'snapshot_sha256': None},
        'commercial_review_ready': False,
        'engineering_authorized': False,
        'activity': activity,
        'activity_permitted': False,
        'explicit_authorization_supplied': explicitly_authorized is True,
        'consistency_blockers': [],
        'blockers': [],
    }
    if activity not in ('commercial_review', 'research', 'validation_prototype', 'engineering'):
        report['blockers'].append('Unsupported activity')
        return report
    # Discovery and bounded validation prototypes have a separate authorization
    # boundary. This flag never permits engineering, spending, publishing or release.
    report['activity_permitted'] = (
        activity in ('research', 'validation_prototype') and explicitly_authorized is True)
    previous_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        paths = resources(reference_root)
        validator = _module(paths['validator'], 'founder_gate_validation')
        plan = _module(paths['plan'], 'founder_gate_plan')
        plan._load_unit_economics = lambda: _module(paths['cfo'], 'founder_gate_cfo')
        founder = security.safe_path(founder_dir)
        case = security.safe_path(case_dir)
        budget = security.ReadBudget(max_bytes=MAX_READ_BYTES, max_reads=MAX_READS)
        validator.read_bytes = budget.read
        original_load = validator.load
        def bounded_load(root, relative):
            obj, sha = original_load(root, relative)
            security.check_json(obj)
            return obj, sha
        validator.load = bounded_load
        def legacy_read(path):
            target = security.safe_path(path)
            if not target.exists():
                return None
            return budget.read(founder, target.relative_to(founder).as_posix()).decode('utf-8-sig').strip()
        plan._read = legacy_read
        validation = _validation_response(validator.evaluate(case, evaluation_date),
                                          validator, case, evaluation_date)
        report['validation'] = validation
        report['blockers'].extend(validation['blockers'])
        numbers = None
        # Strict preflight prevents the permissive legacy JSON parser from
        # accepting duplicate keys or non-finite values. Legacy formulas stay intact.
        for name in ('numbers.json', 'panel/results.json'):
            path = founder / name
            if path.exists() or path.is_symlink():
                data = _object(validator, founder, name)
                if name == 'numbers.json':
                    numbers = data
                    _legacy_numbers(data)
                else:
                    for key in ('buy_rate', 'buys', 'answered', 'passes'):
                        if key in data:
                            _finite(data[key], 'panel.' + key)
        try:
            verdict, checks, calculated, _ = plan.verdict(str(founder))
        except Exception as exc:
            # Protected tools define their own domain exception classes. Contain
            # ordinary tool failures at this adapter boundary, not BaseException.
            raise ValueError('Legacy evaluation failed: ' + str(exc)) from exc
        report['legacy'] = {'verdict': verdict,
                            'checks': [{'passed': ok, 'detail': detail} for ok, detail in checks]}
        _calculated_numbers(calculated)
        if calculated is not None:
            # These are the existing CFO's financial findings, not the plan's
            # synthetic-panel check. Preserve its verdict while requiring review
            # of contradictions with an optimistic commercial validation record.
            report['consistency_blockers'].extend(
                'Legacy financial contradiction: ' + flag for flag in calculated['flags'])
            for key in ('contribution', 'year1_profit', 'margin_at_plan'):
                if calculated[key] <= 0:
                    report['consistency_blockers'].append('Legacy financial contradiction: non-positive ' + key)
            if calculated['year1_after_startup'] < 0:
                report['consistency_blockers'].append('Legacy financial contradiction: negative year1_after_startup')
        if (case / 'scope.json').exists():
            scope, _ = validator.load(case, 'scope.json')
            if scope.get('currency') not in MINOR_EXPONENTS:
                report['consistency_blockers'].append('Unsupported currency precision: ' + str(scope.get('currency')))
        if numbers is not None and (case / 'scope.json').exists():
            scope, _ = validator.load(case, 'scope.json')
            exponent = MINOR_EXPONENTS.get(scope.get('currency'))
            if exponent is not None and Decimal(str(numbers.get('price'))) * (10 ** exponent) != scope.get('price_minor'):
                report['consistency_blockers'].append('Legacy price differs from scoped minor-unit price')
            if numbers.get('unit') != scope.get('unit'):
                report['consistency_blockers'].append('Legacy unit differs from scoped unit')
            if 'currency' in numbers and numbers['currency'] != scope.get('currency'):
                report['consistency_blockers'].append('Legacy currency differs from scoped currency')
        report['blockers'].extend(report['consistency_blockers'])
        if validation['state'] == 'COMMERCIAL_REVIEW_READY':
            _require(_current_snapshot(validator, case) == validation['snapshot_sha256'], 'current snapshot mismatch')
            report['review_binding'] = _review_binding(validator, case, founder, validation['snapshot_sha256'], evaluation_date)
        report['commercial_review_ready'] = (
            validation['state'] == 'COMMERCIAL_REVIEW_READY' and not report['blockers'])
        budget.unchanged()
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError,
            ArithmeticError, RecursionError, ImportError) as exc:
        report['blockers'].append('Gate evaluation failed: ' + str(exc))
        report['commercial_review_ready'] = False
    finally:
        sys.dont_write_bytecode = previous_bytecode
    return report


def evaluate(reference_root, founder_dir, case_dir, activity='commercial_review',
             explicitly_authorized=False, today=None):
    with security.invocation(reference_root):
        return _evaluate(reference_root, founder_dir, case_dir, activity, explicitly_authorized, today)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference-root', required=True, type=Path)
    parser.add_argument('--founder-dir', type=Path, default=Path('founder'))
    parser.add_argument('--case-dir', type=Path, default=Path('founder/validation'))
    parser.add_argument('--activity', choices=('commercial_review', 'research', 'validation_prototype', 'engineering'), default='commercial_review')
    parser.add_argument('--explicitly-authorized', action='store_true',
                        help='Caller attestation of existing authorization; grants no authority')
    args = parser.parse_args(argv)
    report = evaluate(args.reference_root, args.founder_dir, args.case_dir,
                      args.activity, args.explicitly_authorized)
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
    success = (report['activity_permitted'] if args.activity in ('research', 'validation_prototype')
               else args.activity == 'commercial_review' and report['commercial_review_ready'])
    return 0 if success else 1


if __name__ == '__main__':
    sys.exit(main())
