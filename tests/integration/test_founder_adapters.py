"""Local adapters must preserve original instructions without copying tools."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[2]
CANDIDATE = REPO / 'runtime'
REFERENCE = CANDIDATE
EXPECTED = {'founder-board', 'founder-brand', 'founder-cfo', 'founder-competitors',
            'founder-consumer', 'founder-launch', 'founder-marketing', 'founder-offer',
            'founder-ops', 'founder-plan', 'founder-pricing', 'founder-validation'}


class Adapters(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = CANDIDATE / 'integration/founder_skills.py'
        spec = importlib.util.spec_from_file_location('adapter_under_test', path)
        cls.adapters = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.adapters)

    def test_exact_native_inventory(self):
        entries = list((CANDIDATE / '.agents/skills').glob('*/SKILL.md'))
        self.assertEqual({p.parent.name for p in entries}, EXPECTED)
        self.assertEqual(len(entries), 12)
        self.assertEqual(set(self.adapters.catalog(REFERENCE)), EXPECTED)

    def test_fidelity_and_lazy_loading(self):
        for name, source in self.adapters.catalog(REFERENCE).items():
            with self.subTest(skill=name):
                self.assertTrue(source.is_file())
                target = CANDIDATE / '.agents/skills' / name / 'SKILL.md'
                if name == 'founder-validation':
                    self.assertIn('integration/founder_run.py', target.read_text(encoding='utf-8'))
                    continue
                expected = self.adapters.render(name, source)
                self.assertEqual(target.read_text(encoding='utf-8'), expected)
                original = source.read_text(encoding='utf-8')
                self.assertEqual(expected.split('---', 2)[1], original.split('---', 2)[1])
                self.assertIn('founder-skill/skills/' + name + '/SKILL.md', expected)
                self.assertNotIn(str(REFERENCE).replace('\\', '/'), expected)
                self.assertIn('Read the original SKILL.md only when this skill is invoked', expected)
                self.assertNotIn('$HOME', expected)
                self.assertFalse(list(target.parent.glob('*.py')))
                self.assertIn('LICENSE', expected)

    def test_original_resource_topology(self):
        base = REFERENCE / 'founder-skill/skills'
        for rel in ('founder-board/lenses.md', 'founder-cfo/example.json',
                    'founder-cfo/unit_economics.py', 'founder-consumer/panel.py',
                    'founder-consumer/customer.example.json', 'founder-consumer/pitch.example.md',
                    'founder-pricing/van_westendorp.py', 'founder-plan/compile.py'):
            self.assertTrue((base / rel).is_file(), rel)
        self.assertEqual((base / 'founder-plan/../founder-cfo/unit_economics.py').resolve(),
                         (base / 'founder-cfo/unit_economics.py').resolve())

    def test_collision_preflight_has_no_partial_writes(self):
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary)
            collision = destination / 'founder-pricing/SKILL.md'
            collision.parent.mkdir()
            collision.write_text('user-owned', encoding='utf-8')
            before = {str(p): p.read_bytes() for p in destination.rglob('*') if p.is_file()}
            with self.assertRaisesRegex(ValueError, 'collision'):
                self.adapters.build(REFERENCE, destination)
            self.assertEqual(before, {str(p): p.read_bytes() for p in destination.rglob('*') if p.is_file()})

    def test_fresh_build_and_idempotence(self):
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary)
            self.assertEqual(len(self.adapters.build(REFERENCE, destination)), 11)
            self.assertEqual(self.adapters.build(REFERENCE, destination), [])

    def test_alias_name_collision(self):
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary)
            alias = destination / 'alias/SKILL.md'
            alias.parent.mkdir()
            alias.write_text('---\nname: founder-validation\ndescription: collision\n---\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'name collision'):
                self.adapters.build(REFERENCE, destination)
            self.assertFalse((destination / 'founder-board').exists())

    def test_yaml_scalar_collisions_fail_before_writes(self):
        for declaration in ('"founder-board"', "'founder-board'", 'founder-board  # local alias',
                            'founder-board  ', '|\n  founder-board',
                            'unrelated\n"name": founder-board'):
            with self.subTest(declaration=declaration), tempfile.TemporaryDirectory() as temporary:
                destination = Path(temporary)
                alias = destination / 'alias/SKILL.md'
                alias.parent.mkdir()
                content = '---\nname: ' + declaration + '\ndescription: collision\n---\n'
                alias.write_text(content, encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'collision'):
                    self.adapters.build(REFERENCE, destination)
                self.assertEqual(alias.read_text(encoding='utf-8'), content)
                self.assertFalse((destination / 'founder-board').exists())
