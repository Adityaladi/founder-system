from contextlib import redirect_stdout
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / 'runtime'
PANEL = ROOT / 'founder-skill/skills/founder-consumer/panel.py'
RUNNER = ROOT / 'integration/founder_run.py'
PRICE_FIELDS = ('price_too_cheap', 'price_cheap', 'price_expensive', 'price_too_expensive')
spec = importlib.util.spec_from_file_location('panel_under_test', PANEL)
panel = importlib.util.module_from_spec(spec)
spec.loader.exec_module(panel)


def reply(pid='P001', **changes):
    return dict(id=pid, buys=True, reason_code='price', reason='Synthetic fixture') | changes


def strict_constant(value):
    raise ValueError('Nonstandard JSON token: ' + value)


class NumericalIntegrity(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.case = self.root / 'panel'
        self.customer = PANEL.parent / 'customer.example.json'
        self.pitch = PANEL.parent / 'pitch.example.md'
        panel.init(self.case, self.customer, self.pitch, n=20, seed=7)

    def cli(self, mode, *args):
        entry = [str(PANEL)] if mode == 'direct' else [
            str(RUNNER), 'tool', 'founder-consumer', '--reference-root', str(ROOT), '--']
        return subprocess.run([sys.executable, '-I', '-S', '-B', *entry,
                               '--dir', str(self.case), *map(str, args)],
                              capture_output=True, text=True, timeout=20)

    def answer_file(self, pid='P001'):
        return self.case / 'answers' / (pid + '.json')

    def reports(self):
        return {p.name: p.read_bytes() for p in self.case.glob('results.*') if p.is_file()}

    def test_save_rejects_bad_counts_and_preserves_existing_answer(self):
        panel.save(self.case, 'P001', json.dumps(reply(purchases_first_month=2)))
        saved = self.answer_file().read_bytes()
        invalid = ('NaN', 'Infinity', '-Infinity', '1e999', -1, True,
                   'two', '1_0', 1.25, '1.00000000000000001', None, 10**400)
        for value in invalid:
            with self.subTest(value=value):
                with self.assertRaises(panel.PanelError):
                    panel.save(self.case, 'P001', json.dumps(reply(purchases_first_month=value)))
                self.assertEqual(self.answer_file().read_bytes(), saved)
        with self.assertRaises(panel.PanelError):
            panel.save(self.case, 'P001', json.dumps(reply(buys=False, purchases_first_month=1)))

    def test_prices_must_be_positive_finite_and_in_order_when_present(self):
        valid = dict(zip(PRICE_FIELDS, (1, '2.5', 3, 3)))
        for field in PRICE_FIELDS:
            for value in ('NaN', 'inf', '-inf', '1e999', -1, 0, True, '3 dollars'):
                with self.subTest(field=field, value=value):
                    with self.assertRaises(panel.PanelError):
                        panel.save(self.case, 'P001', json.dumps(reply(**(valid | {field: value}))))
        with self.assertRaises(panel.PanelError):
            panel.save(self.case, 'P001', json.dumps(reply(price_too_cheap=3, price_expensive=2)))
        panel.save(self.case, 'P001', json.dumps(reply(**valid)))
        self.assertEqual(panel.tally(self.case)['price_answers'], 1)

    def test_nonfinite_raw_tokens_and_exponents_cannot_enter_direct_state(self):
        for literal in ('NaN', 'Infinity', '-Infinity', '1e999'):
            with self.subTest(literal=literal):
                raw = json.dumps(reply(extra='token')).replace('"token"', literal)
                file = self.root / 'reply.json'
                file.write_text(raw, encoding='utf-8')
                result = self.cli('direct', 'save', 'P001', '--reply-file', file)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertFalse(self.answer_file().exists())

    def test_fractional_json_count_does_not_round_to_a_whole_number(self):
        raw = json.dumps(reply(purchases_first_month="token")).replace('"token"', '1.00000000000000001')
        file = self.root / 'reply.json'
        file.write_text(raw, encoding='utf-8')
        for mode in ('direct', 'guarded'):
            with self.subTest(mode=mode):
                result = self.cli(mode, 'save', 'P001', '--reply-file', file)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertFalse(self.answer_file().exists())

    def test_profile_numeric_contracts_reject_before_dealing(self):
        for field, value in [('age', [18, True]), ('age', [-1, 18]), ('age', [20, 19]),
                             ('age', [1.5, 18]), ('age', [18, '1e999']),
                             ('income', [2, 1]), ('income', [-1, 1]),
                             ('income', [0, 'NaN']), ('income', [0, True]),
                             ('share', -0.1), ('share', True), ('share', 'Infinity'),
                             ('share', 'malformed'), ('all_weights_zero', 0)]:
            with self.subTest(field=field, value=value):
                customer = json.loads(self.customer.read_bytes())
                if field == 'age':
                    customer[field] = value
                elif field == 'all_weights_zero':
                    for segment in customer['segments']:
                        segment['share'] = value
                else:
                    customer['segments'][0][field] = value
                with self.assertRaises(panel.PanelError):
                    panel.deal(customer, 20)

    def test_invalid_answer_fails_tally_without_publishing_or_overwriting(self):
        for mode in ('direct', 'guarded'):
            with self.subTest(mode=mode):
                for report in self.case.glob('results.*'):
                    report.unlink()
                valid = reply(purchases_first_month='2')
                invalid = reply(purchases_first_month='NaN')
                for prior in (False, True):
                    with self.subTest(prior_reports=prior):
                        if prior:
                            self.answer_file().write_text(json.dumps(valid), encoding='utf-8')
                            self.assertEqual(self.cli(mode, 'tally').returncode, 0)
                        before = self.reports()
                        self.answer_file().write_text(json.dumps(invalid), encoding='utf-8')
                        result = self.cli(mode, 'tally')
                        self.assertEqual((result.returncode, self.reports()), (2, before))

    def test_status_counts_invalid_numeric_answers_without_writing(self):
        self.answer_file().write_text(json.dumps(reply(purchases_first_month='NaN')), encoding='utf-8')
        before = self.answer_file().read_bytes()
        for mode in ('direct', 'guarded'):
            with self.subTest(mode=mode):
                result = self.cli(mode, 'status')
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(),
                                 'Synthetic buyer panel: 0/20 valid answers; 19 missing; 1 invalid.')
                self.assertEqual(self.answer_file().read_bytes(), before)
                self.assertEqual(self.reports(), {})

    def test_valid_huge_counts_produce_finite_average_and_strict_json(self):
        for pid in ('P001', 'P002'):
            self.answer_file(pid).write_text(json.dumps(reply(pid, purchases_first_month=1e308)),
                                             encoding='utf-8')
        for mode in ('direct', 'guarded'):
            with self.subTest(mode=mode):
                result = self.cli(mode, 'tally')
                self.assertEqual(result.returncode, 0, result.stderr)
                try:
                    output = json.loads(self.reports()['results.json'], parse_constant=strict_constant)
                except ValueError as error:
                    self.fail(str(error))
                self.assertEqual((output['purchases_first_month_per_buyer'], output['buys']), (1e308, 2))

    def test_output_cannot_alias_json(self):
        self.answer_file().write_text(json.dumps(reply()), encoding='utf-8')
        for mode in ('direct', 'guarded'):
            with self.subTest(mode=mode):
                self.assertEqual(self.cli(mode, 'tally').returncode, 0)
                before = self.reports()
                result = self.cli(mode, 'tally', '--out', self.case / 'results.json')
                self.assertEqual((result.returncode, self.reports()), (2, before))

    def test_real_files_rolled_back_when_second_replacement_fails(self):
        self.answer_file().write_text(json.dumps(reply()), encoding='utf-8')
        arguments = ['--dir', str(self.case), 'tally']
        self.assertEqual(panel.main(arguments), 0)
        before = self.reports()
        self.answer_file().write_text(json.dumps(reply(buys=False)), encoding='utf-8')
        names = []
        real_replace = os.replace

        def fail_second(source, destination):
            if Path(destination).name in before:
                names.append(Path(destination).name)
                if len(names) == 2:
                    raise PermissionError('injected second publication failure')
            return real_replace(source, destination)

        with patch.object(panel.os, 'replace', side_effect=fail_second):
            self.assertEqual(panel.main(arguments), 2)
        self.assertEqual(self.reports(), before)
        self.assertGreaterEqual(len(names), 3)

    def test_answer_extras_cannot_override_persona_numbers_or_groups(self):
        value = reply(purchases_first_month=2, income="unknown", segment=["wrong"])
        self.answer_file().write_text(json.dumps(value), encoding='utf-8')
        for mode in ('direct', 'guarded'):
            with self.subTest(mode=mode):
                result = self.cli(mode, 'tally')
                self.assertEqual(result.returncode, 0, result.stderr)
        result = json.loads(self.reports()['results.json'])
        self.assertEqual(result['purchases_first_month_per_buyer'], 2)
        self.assertEqual(result['by_segment'][0][1:], [1, 1.0])

    def test_console_encoding_does_not_turn_successful_tally_into_failure(self):
        self.answer_file().write_text(json.dumps(reply()), encoding='utf-8')
        target = self.root / ('report-' + chr(0x1f9ea) + '.md')
        with io.TextIOWrapper(io.BytesIO(), encoding='ascii') as output, redirect_stdout(output):
            result = panel.main(['--dir', str(self.case), 'tally', '--out', str(target)])
        self.assertEqual(result, 0)
        self.assertTrue(target.is_file())
        self.assertEqual(json.loads((self.case / 'results.json').read_bytes())['buys'], 1)

    def test_destination_directory_leaves_prior_pair_intact(self):
        self.answer_file().write_text(json.dumps(reply()), encoding='utf-8')
        for mode in ('direct', 'guarded'):
            with self.subTest(mode=mode):
                self.assertEqual(self.cli(mode, 'tally').returncode, 0)
                before = self.reports()
                result = self.cli(mode, 'tally', '--out', self.root)
                self.assertEqual((result.returncode, self.reports()), (2, before))


if __name__ == '__main__':
    unittest.main(verbosity=2)
