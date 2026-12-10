"""Replay fictional Studio Slot cases through the pinned commercial gate."""

import argparse
from datetime import date, timedelta
from hashlib import sha256
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory


EXAMPLE = Path(__file__).resolve().parent
RUNTIME = EXAMPLE.parents[1] / 'runtime'
AS_OF = date(2026, 12, 9)
REVIEWED_ON = date(2026, 12, 2)
EXPIRED_AS_OF = REVIEWED_ON + timedelta(days=31)
RESULT_DATE = '2026-11-29'
FIXTURE = 'Fictional Studio Slot fixture only. No real customers, payments, or reviews.'
FINANCE_ROLE = 'Fictional Studio Slot finance reviewer'
INDEPENDENT_ROLE = 'Fictional Studio Slot independent reviewer'


def write_record(path, **fields):
    raw = json.dumps(dict(schema_version=1, **fields), sort_keys=True).encode('utf-8')
    path.write_bytes(raw)
    return sha256(raw).hexdigest()


def evidence(case, name, kind, description, observed_on=RESULT_DATE):
    relative = f'evidence/{name}.txt'
    raw = f'{FIXTURE}\n{description}\n'.encode('utf-8')
    (case / relative).write_bytes(raw)
    return dict(path=relative, sha256=sha256(raw).hexdigest(), kind=kind,
                observed_on=observed_on, source=FIXTURE)


def studio_numbers():
    numbers = json.loads((EXAMPLE / 'numbers.json').read_bytes())
    # Illustrative scaling for the INR-only gate. This is not a live exchange rate.
    scale = 80
    numbers['currency'] = 'INR'
    numbers['price'] *= scale
    for key in ('variable', 'fixed_monthly', 'startup'):
        for item in numbers[key]:
            item['cost'] *= scale
    return numbers


def record_experiment(case, numbers, paid_bookings):
    (case / 'evidence').mkdir()
    price_minor = numbers['price'] * 100
    scope = write_record(
        case / 'scope.json', idea_id='studio-slot-fictional-demo',
        customer='Small music groups', problem='Finding a rehearsal room by the hour',
        offer='Furnished rehearsal room with basic audio equipment',
        market='Fictional Studio Slot neighborhood', unit=numbers['unit'],
        currency=numbers['currency'], price_minor=price_minor,
    )
    hypothesis = evidence(
        case, 'exploration', 'simulation',
        'A fictional customer scenario suggests asking about room size and transit.',
        '2026-11-09',
    )
    plan = write_record(
        case / 'plan.json', scope_sha256=scope, approved_on='2026-11-10',
        starts_on='2026-11-11', ends_on='2026-11-30',
        approved_by='Fictional Studio Slot plan reviewer', metric='paid_pilot',
        sampling_method='Count each eligible local music group offered one paid trial booking once.',
        min_eligible=20, min_successes=4, min_rate_bps=2000, budget_minor=400000,
        threshold_rationale='Illustrative minimum of 4 paid bookings and 20% conversion.',
        max_evidence_age_days=90, hypothesis_evidence=[hypothesis],
    )
    if paid_bookings is None:
        return None
    # The schema's real-world kind exercises the paid path using labeled test data.
    payments = evidence(
        case, 'payments', 'redacted_paid_pilot',
        f'Invented tally: {paid_bookings} of 20 distinct eligible groups each paid '
        f'INR {numbers["price"]} for one room-hour. Refund count: zero.',
    )
    result = write_record(
        case / 'results.json', plan_sha256=plan, completed_on='2026-11-30',
        metric='paid_pilot', currency=numbers['currency'], price_minor=price_minor,
        reviewed_by='Fictional Studio Slot results reviewer', limitations=FIXTURE,
        kind='real_world', unique_eligible_and_net_paid=True, eligible=20,
        successes=paid_bookings, spent_minor=240000, evidence=[payments],
    )
    return scope, result, payments


def record_economics_and_assumptions(case, numbers, scope, result, payments):
    variable, fixed, startup = (
        sum(item['cost'] for item in numbers[key]) for key in ('variable', 'fixed_monthly', 'startup')
    )
    days = numbers['days_per_month']
    base = dict(monthly_units=numbers['plan_per_day'] * days,
                variable_per_unit_minor=variable * 100, fixed_monthly_minor=fixed * 100,
                monthly_capacity=numbers['capacity_per_day'] * days)
    downside = dict(base, monthly_units=days)
    quote = evidence(
        case, 'cost-quote', 'supplier_quote',
        f'Invented quote: INR {variable} per hour, INR {fixed} monthly fixed, INR {startup} setup.',
    )
    reviewed = dict(reviewed_on='2026-12-01', reviewed_by=FINANCE_ROLE)
    economics = write_record(
        case / 'economics.json', scope_sha256=scope, results_sha256=result, **reviewed,
        limitations=FIXTURE, currency=numbers['currency'], startup_minor=startup * 100,
        available_cash_minor=32000000, required_reserve_minor=1600000,
        scenarios=dict(base=base, downside=downside), evidence=[quote],
    )
    assumptions = [
        ('demand', 'The pilot crossed the registered paid booking threshold.', payments),
        ('acquisition', 'Local rehearsal-group outreach reached eligible groups.',
         evidence(case, 'outreach', 'redacted_experiment_log',
                  'Invented outreach log: 20 eligible groups reached, INR 2,400 spent.')),
        ('cost', 'The quoted costs cover setup, the room and direct booking costs.', quote),
        ('feasibility', 'The room can make eight slots available per operating day.',
         evidence(case, 'room-trial', 'technical_test',
                  'Invented turnout and scheduling trial: eight room-hours available per day.')),
        ('constraints', 'The fictional venue terms allow paid rehearsal bookings.',
         evidence(case, 'venue-terms', 'rights_document',
                  'Invented venue agreement permits the owner to rent the room by the hour.')),
    ]
    write_record(
        case / 'assumptions.json', scope_sha256=scope, results_sha256=result,
        economics_sha256=economics, **reviewed,
        entries=[dict(id=category, category=category, claim=claim, owner=FINANCE_ROLE,
                      limitations=FIXTURE, critical=True, status='supported', evidence=[artifact])
                 for category, claim, artifact in assumptions],
    )


def record_reviews(case, snapshot, numbers_path):
    common = dict(reviewed_on=REVIEWED_ON.isoformat(), reviewed_by=INDEPENDENT_ROLE,
                  decision='recommend_engineering_review', limitations=FIXTURE)
    write_record(
        case / 'review.json', snapshot_sha256=snapshot, verified_real_evidence=True,
        verified_financial_assumptions=True, checked_material_contradictions=True, **common,
    )
    write_record(
        case / 'gate-review.json', validation_snapshot_sha256=snapshot,
        legacy_cfo_sha256=sha256(numbers_path.read_bytes()).hexdigest(),
        verified_legacy_cfo_inputs=True, **common,
    )


def run_demo():
    gate = runpy.run_path(str(RUNTIME / 'integration/founder_run.py'))['gate']
    with TemporaryDirectory(prefix='studio-slot-demo-') as temporary:
        root = Path(temporary).resolve()
        founder = root / 'founder'
        founder.mkdir()
        numbers = studio_numbers()
        numbers_path = founder / 'numbers.json'
        numbers_path.write_bytes(json.dumps(numbers, sort_keys=True).encode('utf-8'))

        reports = {}
        for label, paid_bookings in [('A', None), ('B', None), ('C', 3), ('D', 5), ('E', 5)]:
            case = root / label
            case.mkdir()
            if label != 'A':
                experiment = record_experiment(case, numbers, paid_bookings)
                if label == 'E':
                    record_economics_and_assumptions(case, numbers, *experiment)
                    draft = gate(RUNTIME, founder, case, today=AS_OF)
                    snapshot = draft['validation']['snapshot_sha256']
                    if snapshot is None:
                        raise RuntimeError(f"Fictional review fixture could not be bound: {draft['blockers']}")
                    record_reviews(case, snapshot, numbers_path)
            reports[label] = gate(RUNTIME, founder, case, today=AS_OF)
        reports['expired_review'] = gate(RUNTIME, founder, root / 'E', today=EXPIRED_AS_OF)
    return reports


def show_summary(reports):
    print(f'Studio Slot commercial validation demo | fictional timeline: {AS_OF}')
    print(FIXTURE)
    scenarios = {
        'A': ('Forecast only', 'Define the offer and agree on a small paid test.'),
        'B': ('Exploration and a registered test plan', 'Run the agreed test and record what happened.'),
        'C': ('3 of 20 groups paid in the fictional test', 'Revisit the offer or stop pursuing it.'),
        'D': ('5 of 20 groups paid in the fictional test', 'Check costs and downside cash, then arrange independent review.'),
        'E': ('Paid test, cost records and review fixtures complete', 'Take the case to a human decision-maker.'),
        'expired_review': (f'Same case E at {EXPIRED_AS_OF}', 'Have an independent reviewer re-check the evidence.'),
    }
    for label, report in reports.items():
        scenario, next_step = scenarios[label]
        validation = report['validation']['state']
        verdict = report['legacy']['verdict']
        authorized = str(report['engineering_authorized']).lower()
        ready = 'ready' if report['commercial_review_ready'] else 'blocked'
        print(f'{label} | {validation} | gate: {ready} | forecast: {verdict} | engineering: {authorized}')
        print(f'  {scenario}.')
        for blocker in report['blockers']:
            print(f'  Gate blocker: {blocker}')
        print(f'  Next: {next_step}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true',
                        help='print the fictional fixture notice and original gate reports as JSON')
    args = parser.parse_args()
    reports = run_demo()
    if args.json:
        print(json.dumps(dict(notice=FIXTURE, reports=reports), indent=2, allow_nan=False))
    else:
        show_summary(reports)


if __name__ == '__main__':
    main()
