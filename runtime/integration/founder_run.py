"""Release entrypoint. Invoke with a trusted Python interpreter: -I -S -B."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.flags.ignore_environment and sys.flags.dont_write_bytecode):
    raise SystemExit('Use trusted Python with -I -S -B; unisolated startup is unsupported')

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import stat

INTEGRATION = Path(__file__).absolute().parent
CANDIDATE = INTEGRATION.parent


class ToolJSON:
    """Keep original tool logic; enforce finite, bounded JSON at its I/O seam."""
    def __init__(self, security):
        self.security = security
        self.bytes = self.reads = 0

    def __getattr__(self, name):
        if name == 'JSONDecoder':
            return self.decoder
        return getattr(json, name)

    def decoder(self, *args, **kwargs):
        facade = self
        class StrictDecoder(json.JSONDecoder):
            def raw_decode(self, value, idx=0):
                facade.charge(value)
                result, end = super().raw_decode(value, idx)
                facade.security.strict_json(value[idx:end].encode('utf-8'))
                facade.security.check_json(result)
                return result, end
        return StrictDecoder(*args, **kwargs)

    def charge(self, value):
        raw = value.encode('utf-8') if isinstance(value, str) else value
        self.bytes += len(raw)
        self.reads += 1
        if len(raw) > 2 * 1024 * 1024 or self.bytes > 8 * 1024 * 1024 or self.reads > 256:
            raise ValueError('Tool JSON resource budget exceeded')
        return raw

    def loads(self, value, *args, **kwargs):
        raw = self.charge(value)
        checked = self.security.strict_json(raw)
        return json.loads(value, *args, **kwargs) if args or kwargs else checked

    def load(self, handle, *args, **kwargs):
        return self.loads(handle.read(2 * 1024 * 1024 + 1), *args, **kwargs)

    def dumps(self, value, *args, **kwargs):
        kwargs['allow_nan'] = False
        return json.dumps(value, *args, **kwargs)

    def dump(self, value, handle, *args, **kwargs):
        handle.write(self.dumps(value, *args, **kwargs))


def source(name):
    path = INTEGRATION / name
    pins_path = INTEGRATION / 'executable-pins.json'
    for target in (path, pins_path):
        for ancestor in (target,) + tuple(target.parents):
            info = ancestor.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
                raise ValueError('Release source reparse point rejected')
    with pins_path.open('rb') as handle:
        pins_raw = handle.read(2 * 1024 * 1024 + 1)
    with path.open('rb') as handle:
        raw = handle.read(2 * 1024 * 1024 + 1)
    if max(len(raw), len(pins_raw)) > 2 * 1024 * 1024:
        raise ValueError('Release source budget exceeded')
    if hashlib.sha256(raw).hexdigest() != json.loads(pins_raw)[name]:
        raise ValueError('Release source hash mismatch: ' + name)
    spec = importlib.util.spec_from_file_location('founder_release_' + path.stem, path)
    module = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module


def gate(reference_root, founder_dir, case_dir, activity='commercial_review', explicitly_authorized=False, today=None):
    """One verified transaction for wrapper identity plus gate evaluation."""
    adapters = source('founder_skills.py')
    validator = source('founder_gate.py')
    with adapters.security.invocation(reference_root):
        adapters.verify_skill('founder-validation', reference_root, CANDIDATE / '.agents/skills')
        return validator.evaluate(reference_root, founder_dir, case_dir, activity, explicitly_authorized, today)


def preflight(reference_root):
    """Check project instructions and the complete local catalog before Codex starts."""
    adapters = source('founder_skills.py')
    override = CANDIDATE / 'AGENTS.override.md'
    if adapters.security.safe_path(override).exists():
        raise ValueError('Unexpected AGENTS.override.md')
    adapters.verify_skill('founder-validation', reference_root, CANDIDATE / '.agents/skills')


def gate_error(code, message):
    print(json.dumps({
        'schema_version': 1,
        'error': {'code': code, 'message': message},
        'commercial_review_ready': False,
        'engineering_authorized': False,
        'activity_permitted': False,
    }, sort_keys=True))
    return 2


class GateArgumentError(Exception):
    pass


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] != ['gate']:
        return _main(argv)
    try:
        return _main(argv)
    except GateArgumentError as exc:
        return gate_error('INVALID_ARGUMENTS', str(exc))
    except Exception:
        # Fail closed on CLI/bootstrap/transaction errors without leaking inputs.
        return gate_error('GATE_EXECUTION_ERROR', 'Gate startup or evaluation failed')


def _main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    if argv[:1] == ['gate']:
        def invalid_arguments(_message):
            raise GateArgumentError('Invalid gate arguments. See gate --help.')
        parser.error = invalid_arguments
    parser.add_argument('command', choices=('preflight', 'verify', 'gate', 'tool'))
    parser.add_argument('skill', nargs='?')
    parser.add_argument('--reference-root', required=True, type=Path)
    parser.add_argument('--founder-dir', type=Path, default=Path('founder'))
    parser.add_argument('--case-dir', type=Path, default=Path('founder/validation'))
    parser.add_argument('--activity', choices=('commercial_review','research','validation_prototype','engineering'), default='commercial_review')
    parser.add_argument('--explicitly-authorized', action='store_true')
    args, tool_args = parser.parse_known_args(argv)
    if args.command == 'preflight':
        if args.skill or tool_args:
            parser.error('Unexpected preflight arguments')
        try:
            preflight(args.reference_root)
        except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
            parser.exit(1, f'Native preflight failed: {exc}\n')
        print('Native preflight verified AGENTS.md and all 12 local skill identities')
        return 0
    if args.command == 'gate':
        if tool_args or args.skill:
            parser.error('Unexpected gate arguments')
        report = gate(args.reference_root, args.founder_dir, args.case_dir, args.activity, args.explicitly_authorized)
        print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
        return 0 if (report['activity_permitted'] if args.activity in ('research','validation_prototype')
                     else args.activity == 'commercial_review' and report['commercial_review_ready']) else 1
    adapters = source('founder_skills.py')
    with adapters.security.invocation(args.reference_root):
        manifest = adapters.verify_skill(args.skill, args.reference_root, CANDIDATE / '.agents/skills')
        if args.command == 'verify':
            if tool_args:
                parser.error('Unexpected verify arguments')
            print(manifest)
            return 0
        names = {'founder-plan':'compile.py', 'founder-cfo':'unit_economics.py',
                 'founder-consumer':'panel.py', 'founder-pricing':'van_westendorp.py'}
        if args.skill not in names:
            parser.error('Skill has no standalone Python tool')
        loader = source('founder_gate.py')
        tool = loader._module(manifest.parent / names[args.skill], 'founder_release_tool')
        tool.json = ToolJSON(adapters.security)
        if hasattr(tool, '_write_json'):
            original_write = tool._write_json
            def checked_write(path, value):
                # Validate before the original writer opens/truncates its target.
                tool.json.security.check_json(value)
                tool.json.dumps(value)
                return original_write(path, value)
            tool._write_json = checked_write
        if args.skill == 'founder-plan':
            tool._load_unit_economics = lambda: loader._module(manifest.parent.parent / 'founder-cfo/unit_economics.py', 'founder_release_cfo')
        previous = sys.argv
        try:
            sys.argv = [str(manifest.parent / names[args.skill])] + (tool_args[1:] if tool_args[:1] == ['--'] else tool_args)
            return tool.main()
        finally:
            sys.argv = previous


if __name__ == '__main__':
    sys.exit(main())
