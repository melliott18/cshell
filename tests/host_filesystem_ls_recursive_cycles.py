"""CSH-145: bounded ancestor cycles, harmless aliases and recursive continuation.

POSIX permits recovery or termination after detecting an ancestor cycle. Complete
continuation and exact diagnostics here qualify the selected GNU provider policy.
The authored traversal and independent inode probes never consult ls output.
"""
import os
import re
import stat

from host_filesystem_cases import case
from host_filesystem_ls_recursive import measurements
from host_filesystem_ls_identity import output_matches as entries_match

ROOT = 'recursive-cycles'
DIRECTORIES = ('tree', 'tree/branch', 'tree/z-branch', 'z-later')
FILES = {'guard': b'outside operands\n', 'tree/file': b'root\n',
         'tree/branch/leaf': b'branch\n', 'tree/z-branch/leaf': b'sibling\n',
         'z-later/leaf': b'later operand\n'}
LINKS = {'tree/.hidden-loop': '.', 'tree/a-alias': 'z-branch',
         'tree/b-alias': 'z-branch', 'tree/self': '.', 'tree/branch/up': '..'}
TARGETS = {'tree/.hidden-loop': 'tree', 'tree/self': 'tree',
           'tree/branch/up': 'tree', 'tree/a-alias': 'tree/z-branch',
           'tree/b-alias': 'tree/z-branch'}
ALIASES = {'tree/a-alias': 'tree/z-branch', 'tree/b-alias': 'tree/z-branch'}
ENTRIES = {'': ('guard', 'tree', 'z-later'),
           'tree': ('.hidden-loop', 'a-alias', 'b-alias', 'branch', 'file', 'self', 'z-branch'),
           'tree/branch': ('leaf', 'up'), 'tree/z-branch': ('leaf',), 'z-later': ('leaf',)}
NAMES = tuple(dict.fromkeys(('', *DIRECTORIES, *FILES, *LINKS,
                            *(d + '/' + n for d in (*DIRECTORIES, *ALIASES)
                              for n in ('.', '..', *ENTRIES[ALIASES.get(d, d)])))))


def cases():
    for follow in ('physical', 'H', 'L', 'HL', 'LH'):
        for selection in ('default', 'A', 'a'):
            for reverse in (False, True):
                for rendering in ('plain', 'inode', 'F', 'p'):
                    spec = dict(follow=follow, selection=selection, reverse=reverse, rendering=rendering)
                    options = ['-1', '-R', *([] if follow == 'physical' else ['-' + c for c in follow]),
                               *([] if selection == 'default' else ['-' + selection]),
                               *(['-r'] if reverse else []),
                               *([] if rendering == 'plain' else ['-i' if rendering == 'inode' else '-' + rendering])]
                    yield case('ls', f'recursive-cycles-{follow}-{selection}-{int(reverse)}-{rendering}',
                               [*options, ROOT + '/z-later', ROOT + '/tree'], ticket='CSH-145',
                               ls_recursive_cycles=spec, out='ls-recursive-cycles',
                               err='ls-recursive-cycle-diagnostics', status='nonzero' if follows(spec) else 0)


def follows(spec):
    return spec['follow'].endswith('L')


def cycle_paths(spec):
    if not follows(spec):
        return []
    return [ROOT + '/' + p for p in ('tree/self', 'tree/branch/up',
            *(() if spec['selection'] == 'default' else ('tree/.hidden-loop',)))]


def expected_sections(before, spec):
    sections = {}
    for path in (*DIRECTORIES, *(ALIASES if follows(spec) else ())):
        names = list(ENTRIES[ALIASES.get(path, path)])
        if spec['selection'] == 'default':
            names = [n for n in names if not n.startswith('.')]
        elif spec['selection'] == 'a':
            names += ['.', '..']
        entries = []
        for name in sorted(names, reverse=spec['reverse']):
            key = path + '/' + name
            info = before[TARGETS[key] if follows(spec) and key in LINKS else key]
            suffix = ''
            if spec['rendering'] in ('F', 'p') and stat.S_ISDIR(info['mode']):
                suffix = '/'
            elif spec['rendering'] == 'F' and stat.S_ISLNK(info['mode']):
                suffix = '@'
            entries.append(dict(name=name + suffix,
                                inode=info['inode'] if spec['rendering'] == 'inode' else None))
        sections[ROOT + '/' + path] = dict(entries=entries)
    return sections


def setup(directory, row):
    if 'ls_recursive_cycles' not in row:
        return None
    if os.getuid() != os.geteuid() or os.geteuid() == 0:
        raise OSError('recursive cycle witnesses require one unprivileged identity')
    root = directory / ROOT
    root.mkdir()
    for name in DIRECTORIES:
        (root / name).mkdir()
    for name, content in FILES.items():
        (root / name).write_bytes(content)
    for name, target in LINKS.items():
        (root / name).symlink_to(target)
    before = measurements(root, NAMES)
    for name, info in before.items():
        kind = stat.S_IFLNK if name in LINKS else stat.S_IFREG if name in FILES or name.endswith('/leaf') else stat.S_IFDIR
        if stat.S_IFMT(info['mode']) != kind or info['inode'] <= 0:
            raise OSError('recursive cycle lstat type/inode mismatch: ' + name)
    identities = [(before[n]['device'], before[n]['inode']) for n in ('', *DIRECTORIES)]
    if len(set(identities)) != len(identities):
        raise OSError('physical fixture directories must have distinct identities')
    probes = {}
    for name, target in TARGETS.items():
        info = (root / name).stat()
        identity = (info.st_dev, info.st_ino, info.st_mode)
        if identity != tuple(before[target][k] for k in ('device', 'inode', 'mode')):
            raise OSError('recursive cycle referent mismatch: ' + name)
        if (info.st_dev, info.st_ino) == (before[name]['device'], before[name]['inode']):
            raise OSError('recursive cycle link must differ from referent')
        probes[name] = dict(target=target, device=info.st_dev, inode=info.st_ino, mode=info.st_mode)
    for name, entries in ENTRIES.items():
        if sorted(os.listdir(root / name)) != sorted(entries):
            raise OSError('recursive cycle namespace mismatch: ' + name)
    return dict(spec=dict(row['ls_recursive_cycles']), before=before, probes=probes,
                sections=expected_sections(before, row['ls_recursive_cycles']),
                uid=os.getuid(), euid=os.geteuid(),
                probe='pre-exec lstat and successful stat identify ancestor cycles and non-ancestor aliases')


def output_matches(environment, output):
    sections, seen = environment['sections'], set()
    blocks = output.split(b'\n\n')
    for index, block in enumerate(blocks):
        header, separator, body = block.partition(b':\n')
        try:
            name = header.decode('ascii')
        except UnicodeDecodeError:
            return False
        # Multiple directory operands require headings, including the first.
        if not separator or name not in sections or name in seen:
            return False
        if index < len(blocks) - 1:
            body += b'\n'
        if not entries_match(sections[name], body):
            return False
        seen.add(name)
    return seen == set(sections)


def diagnostics_match(row, output, provider):
    expected = cycle_paths(row['ls_recursive_cycles'])
    lines, seen = output.splitlines(keepends=True), set()
    if len(lines) != len(expected):
        return False
    program = rb'(?:' + re.escape(os.fsencode(provider)) + rb'|ls)'
    for line in lines:
        found = [name for name in expected if re.fullmatch(
            program + rb": " + re.escape(name.encode()) + rb': not listing already-listed directory\n', line)]
        if len(found) != 1 or found[0] in seen:
            return False
        seen.add(found[0])
    return seen == set(expected)


def verify(directory, environment):
    if environment is None:
        return [], None
    root = directory / ROOT
    after = measurements(root, NAMES)
    errors = []
    if after != environment['before']:
        errors.append('recursive cycle metadata changed')
    for name, content in FILES.items():
        if not stat.S_ISREG((root / name).lstat().st_mode) or (root / name).read_bytes() != content:
            errors.append('recursive cycle bytes changed: ' + name)
    for name, target in LINKS.items():
        if os.readlink(root / name) != target:
            errors.append('recursive cycle link changed: ' + name)
    for name, entries in ENTRIES.items():
        if sorted(os.listdir(root / name)) != sorted(entries):
            errors.append('recursive cycle namespace changed: ' + name)
    return errors, after
