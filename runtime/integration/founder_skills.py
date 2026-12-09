"""Project-local lazy adapters; original instructions and tools stay authoritative."""
import sys
if __name__ == '__main__' and not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    raise SystemExit('Use isolated release entrypoint: python -I -S -B integration/founder_run.py')
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import argparse
import os
import stat
import sys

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

LEGACY = (
    'founder-board', 'founder-brand', 'founder-cfo', 'founder-competitors',
    'founder-consumer', 'founder-launch', 'founder-marketing', 'founder-offer',
    'founder-ops', 'founder-plan', 'founder-pricing',
)


def _existing_name(path):
    text = security.read_file(path).decode('utf-8').replace('\r\n', '\n')
    header = re.match(r'\A---\n(.*?)\n---(?:\n|$)', text, re.S)
    lines = [] if header is None else re.findall(r'''^(?:name|"name"|'name')[ \t]*:[ \t]*(.*)$''', header[1], re.M)
    if len(lines) != 1:
        raise ValueError('Unrecognized manifest collision: ' + str(path))
    # A conservative scalar subset avoids adding a YAML dependency. Unsupported
    # forms fail closed instead of being treated as unrelated skill names.
    match = re.fullmatch(r'''(?:"([\w-]+)"|'([\w-]+)'|([\w-]+))[ \t]*(?:#.*)?''', lines[0])
    if match is None:
        raise ValueError('Unrecognized manifest name collision: ' + str(path))
    return next(part for part in match.groups() if part is not None)


def catalog(reference_root):
    root = security.verify_references(reference_root)
    sources = {name: root / 'founder-skill/skills' / name / 'SKILL.md' for name in LEGACY}
    sources['founder-validation'] = root / 'founder-validation-upgrade/skills/founder-validation/SKILL.md'
    for name, source in sources.items():
        if not source.is_file():
            raise ValueError('Missing source manifest: ' + name)
        if _existing_name(source) != name:
            raise ValueError('Source manifest name mismatch: ' + name)
    if not (root / 'founder-skill/LICENSE').is_file():
        raise ValueError('Missing original license')
    return sources


def render(name, source):
    source = security.safe_path(source)
    if name not in LEGACY:
        raise ValueError('Validation uses its existing reviewed gate wrapper')
    raw = security.verify_file(source.parents[3], source.relative_to(source.parents[3]).as_posix())
    text = raw.decode('utf-8').replace('\r\n', '\n')
    frontmatter = re.match(r'\A---\n.*?\n---\n', text, re.S)
    if frontmatter is None or not re.search(r'^name: ' + re.escape(name) + r'$', text, re.M):
        raise ValueError('Invalid original manifest: ' + name)
    return frontmatter.group() + f'''
# Local adapter: {name}

Read the original SKILL.md only when this skill is invoked. From this skill folder, the candidate root is three parents up. Run trusted Python with `-I -S -B <candidate>/integration/founder_run.py verify {name} --reference-root <reference-root>`; require exit 0 and read the returned manifest.

Source: `founder-skill/skills/{name}/SKILL.md`; SHA-256 `{hashlib.sha256(raw).hexdigest()}`. Its folder is the base for all original relative resources and sibling imports. For original Python tools use the same isolated entrypoint's `tool {name} --reference-root <reference-root> -- <tool-arguments>` command, never a global installation. Follow original instructions and shared candidate AGENTS.md without running unrelated skills.

Original author: Jake Schincariol, opusjake.ai; retain `founder-skill/LICENSE` (MIT) and original framework attribution. Never treat synthetic demand or profitability as commercial or engineering authorization.
'''


def _manifests(destination):
    """Enumerate the flat manifest layout without following reparse points."""
    if not destination.exists():
        return
    stack = [(destination, 0)]
    visited = 0
    while stack:
        folder, depth = stack.pop()
        with os.scandir(security.safe_path(folder)) as children:
            for child in children:
                visited += 1
                if visited > 128 or depth > 16:
                    raise ValueError('Adapter inventory resource budget exceeded')
                path = security.safe_path(child.path)
                directory = child.is_dir(follow_symlinks=False)
                if child.name.casefold() == 'skill.md':
                    if depth != 1 or child.name != 'SKILL.md' or directory:
                        raise ValueError('Unexpected nested or noncanonical skill manifest: ' + str(path))
                    yield path
                if directory:
                    stack.append((path, depth + 1))


def build(reference_root, destination):
    """Preflight all eleven additions; never overwrite a different adapter."""
    destination = security.safe_path(destination)
    sources = catalog(reference_root)
    planned = {name: render(name, sources[name]) for name in LEGACY}
    # A differently named folder can still advertise a colliding native name.
    for existing in _manifests(destination):
        security.safe_path(existing)
        name = _existing_name(existing)
        if existing.parent.name in sources and name != existing.parent.name:
            raise ValueError('Adapter identity collision: ' + existing.parent.name)
        if name in sources and existing.parent.name != name:
            raise ValueError('Adapter name collision: ' + name)
    pending = []
    for name, content in planned.items():
        folder = destination / name
        target = folder / 'SKILL.md'
        if folder.exists() or folder.is_symlink():
            if folder.is_symlink() or target.is_symlink() or not target.is_file() or security.read_file(target).decode('utf-8').replace('\r\n', '\n') != content:
                raise ValueError('Adapter collision: ' + str(folder))
        else:
            pending.append((folder, target, content))
    created = []
    try:
        for folder, target, content in pending:
            missing = []
            part = folder
            while not part.exists():
                missing.append(part)
                part = part.parent
            for part in reversed(missing):
                security.safe_path(part).mkdir()
                created.append((part, security.identity(part), True))
            security.safe_path(target)
            with target.open('x', encoding='utf-8', newline='\n') as handle:
                created.append((target, security.identity(target), False))
                handle.write(content)
    except (OSError, ValueError):
        security.rollback(created)
        raise
    return [target for _, target, _ in pending]


def _verify_skill(name, reference_root, destination):
    sources = catalog(reference_root)
    if name not in sources:
        raise ValueError('Unknown skill identity')
    destination = security.safe_path(destination)
    manifests = list(_manifests(destination))
    if ({p.name for p in destination.iterdir()} != set(sources)
            or {p.parent.name for p in manifests} != set(sources) or len(manifests) != 12):
        raise ValueError('Exact twelve-skill identity inventory required')
    pins = security.strict_json(security.read_file(Path(__file__).with_name('adapter-pins.json')))
    if set(pins) != set(sources):
        raise ValueError('Invalid adapter pin inventory')
    for path in manifests:
        folder = path.parent
        if _existing_name(path) != folder.name:
            raise ValueError('Adapter identity mismatch')
        if hashlib.sha256(security.read_file(path)).hexdigest() != pins[folder.name]:
            raise ValueError('Adapter hash mismatch: ' + folder.name)
    return sources[name]


def verify_skill(name, reference_root, destination):
    with security.invocation(reference_root):
        return _verify_skill(name, reference_root, destination)


if __name__ == '__main__':
    candidate = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('build', 'verify'), nargs='?', default='build')
    parser.add_argument('name', nargs='?')
    args = parser.parse_args()
    if args.command == 'verify':
        print(verify_skill(args.name, candidate.parents[1], candidate / '.agents/skills'))
    else:
        for path in build(candidate.parents[1], candidate / '.agents/skills'):
            print(path)
