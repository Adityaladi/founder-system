"""Small shared path, pin and input-budget checks. Trusted, single-writer use."""
import hashlib
import json
import os
from pathlib import Path
import stat
import math
from contextlib import contextmanager
from contextvars import ContextVar

PINS = Path(__file__).with_name('runtime-pins.json')
CANDIDATE_ROOT = Path(__file__).parent.parent
_ACTIVE = ContextVar('founder_verification', default=None)


@contextmanager
def invocation(root):
    root = safe_path(root)
    active = _ACTIVE.get()
    if active is not None:
        if active['root'] != root:
            raise ValueError('Verification root mismatch')
        yield active
        return
    active = {'root': root, 'budget': ReadBudget(max_bytes=16 * 1024 * 1024, max_reads=512),
              'candidate': False, 'references': False, 'pins': None}
    token = _ACTIVE.set(active)
    try:
        yield active
    finally:
        try:
            active['budget'].unchanged()
        finally:
            _ACTIVE.reset(token)


def verify_candidate():
    active = _ACTIVE.get()
    if active is not None and active['candidate']:
        return
    names = {'founder_gate.py', 'founder_skills.py', 'founder_security.py',
             'founder_run.py', 'runtime-pins.json', 'adapter-pins.json', '../AGENTS.md'}
    integration = safe_path(CANDIDATE_ROOT / 'integration')
    pins = strict_json(read_file(integration / 'executable-pins.json'))
    if type(pins) is not dict or set(pins) != names:
        raise ValueError('Invalid executable pin inventory')
    for name in names:
        path = CANDIDATE_ROOT / 'AGENTS.md' if name == '../AGENTS.md' else integration / name
        if hashlib.sha256(read_file(path)).hexdigest() != pins[name]:
            raise ValueError('Candidate executable/resource hash mismatch: ' + name)
    if active is not None:
        active['candidate'] = True


def safe_path(value):
    path = Path(value)
    if '..' in path.parts:
        raise ValueError('Path traversal rejected: ' + str(path))
    if path.drive and not path.is_absolute():
        raise ValueError('Drive-relative path rejected')
    path = path.absolute()
    for part in reversed((path,) + tuple(path.parents)):
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise ValueError('Symbolic link or reparse point rejected: ' + str(part))
    return path


def strict_json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('Duplicate JSON key')
            result[key] = value
        return result
    def invalid(value):
        raise ValueError('Nonfinite JSON value')
    value = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=unique, parse_constant=invalid)
    check_json(value)
    return value


def check_json(value, max_nodes=20000, max_depth=40):
    stack = [(value, 0)]
    count = 0
    while stack:
        current, depth = stack.pop()
        if isinstance(current, float) and not math.isfinite(current):
            raise ValueError('Nonfinite JSON number')
        count += 1
        if count > max_nodes or depth > max_depth:
            raise ValueError('JSON resource budget exceeded')
        if isinstance(current, (dict, list)):
            values = current.values() if isinstance(current, dict) else current
            if len(current) > max_nodes - count:
                raise ValueError('JSON resource budget exceeded')
            stack.extend((child, depth + 1) for child in values)


class ReadBudget:
    def __init__(self, max_bytes=8 * 1024 * 1024, max_reads=256):
        self.max_bytes, self.max_reads = max_bytes, max_reads
        self.bytes = self.reads = 0
        self.cache = {}

    def read(self, root, relative):
        if not isinstance(relative, str) or not relative or '\\' in relative or ':' in relative:
            raise ValueError('Invalid relative evidence path')
        if any(part in ('', '.', '..') for part in relative.split('/')):
            raise ValueError('Evidence path traversal rejected')
        self.reads += 1
        if self.reads > self.max_reads:
            raise ValueError('Read count budget exceeded')
        path = safe_path(safe_path(root) / relative)
        if path in self.cache:
            return self.cache[path]
        remaining = min(2 * 1024 * 1024, self.max_bytes - self.bytes)
        info = path.stat()
        if not stat.S_ISREG(info.st_mode):
            raise ValueError('Only regular input files are supported')
        if remaining < 0 or info.st_size > remaining:
            raise ValueError('Aggregate evidence byte budget exceeded')
        with path.open('rb') as handle:
            data = handle.read(min(info.st_size + 1, remaining + 1))
        self.bytes += len(data)
        if len(data) > remaining:
            raise ValueError('Aggregate evidence byte budget exceeded')
        self.cache[path] = data
        return data

    def unchanged(self):
        for path, prior in self.cache.items():
            safe_path(path)
            with path.open('rb') as handle:
                current = handle.read(len(prior) + 1)
            if current != prior:
                raise ValueError('Evidence changed during evaluation')


def verify_references(root):
    if _ACTIVE.get() is None:
        with invocation(root):
            return verify_references(root)
    verify_candidate()
    root = safe_path(root)
    active = _ACTIVE.get()
    if active['root'] != root:
        raise ValueError('Verification root mismatch')
    if active['references']:
        return root
    entries = strict_json(read_file(PINS))
    if type(entries) is not list or len(entries) != 24:
        raise ValueError('Invalid pinned reference inventory')
    seen = set()
    for entry in entries:
        relative = entry['Path'].replace('\\', '/')
        if relative in seen or not relative.startswith(('founder-skill/', 'founder-validation-upgrade/')):
            raise ValueError('Invalid pinned path')
        seen.add(relative)
        if hashlib.sha256(read_file(root / relative)).hexdigest() != entry['SHA256']:
            raise ValueError('Pinned reference hash mismatch: ' + relative)
    # Main-script execution can import sibling modules. Forbid added shadow
    # modules and bytecode caches in the protected executable/resource trees.
    visited = 0
    stack = [root / 'founder-skill/skills', root / 'founder-validation-upgrade/skills']
    while stack:
        folder = safe_path(stack.pop())
        with os.scandir(folder) as children:
            for child in children:
                visited += 1
                if visited > 128:
                    raise ValueError('Source inventory resource budget exceeded')
                path = safe_path(child.path)
                if child.is_dir(follow_symlinks=False):
                    stack.append(path)
                elif '__pycache__' in path.parts and path.suffix in ('.pyc', '.pyo'):
                    continue  # Inert: all executable loads use verified source under isolation.
                elif path.relative_to(root).as_posix() not in seen:
                    raise ValueError('Unpinned source resource rejected: ' + str(path))
    active['pins'] = {e['Path'].replace('\\', '/'): e['SHA256'] for e in entries}
    active['references'] = True
    return root


def verify_file(root, relative):
    root = safe_path(root)
    active = _ACTIVE.get()
    if active is not None and active['root'] != root:
        raise ValueError('Verification root mismatch')
    pins = active['pins'] if active is not None else None
    if pins is None:
        entries = strict_json(read_file(PINS))
        pins = {e['Path'].replace('\\', '/'): e['SHA256'] for e in entries}
    raw = read_file(root / relative)
    if relative not in pins or hashlib.sha256(raw).hexdigest() != pins[relative]:
        raise ValueError('Pinned reference hash mismatch: ' + relative)
    return raw


def read_file(path):
    path = safe_path(path)
    active = _ACTIVE.get()
    budget = active['budget'] if active is not None else ReadBudget(max_bytes=2 * 1024 * 1024)
    return budget.read(path.parent, path.name)


def identity(path):
    info = safe_path(path).lstat()
    return info.st_dev, info.st_ino


def rollback(created):
    # Never recurse: remove only unchanged-identity files/directories we created.
    errors = []
    for path, expected, directory in reversed(created):
        try:
            if identity(path) != expected:
                raise ValueError('Rollback ownership changed: ' + str(path))
            path.rmdir() if directory else path.unlink()
        except (OSError, ValueError) as exc:
            errors.append(str(exc))
    if errors:
        raise RuntimeError('Rollback incomplete; preserve and review: ' + '; '.join(errors))
