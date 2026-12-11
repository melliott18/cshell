"""CSH-140: dangling link metadata, failed dereferences and continuation.

Physical link output follows Issue 8 DESCRIPTION/STDOUT. Error-row question
marks and omission of failed operands are the selected GNU provider's explicit
policy, not POSIX-mandated bytes. Kernel probes never invoke ls.
"""
import errno
import grp
import os
import pwd
import re
import stat

from host_filesystem_cases import case
from host_filesystem_ls_blocks import measurements
from host_filesystem_ls_dates import date_fields
from host_filesystem_metadata import stamp, STAMP

FILES = {'a-file': b'first\n', 'z-file': b'last-file\n'}
LINKS = {'b-missing': 'absent', 'c-chain': 'b-missing',
         'd-prefix': 'absent-parent/leaf', 'e-valid': 'z-file'}
BROKEN = ('b-missing', 'c-chain', 'd-prefix')
NAMES = tuple(sorted((*FILES, *LINKS)))
ROOT = 'dangling-list'


def follows(spec):
    option = spec['follow'][-1:]
    return option == 'L' or (option == 'H' and spec['graph'] == 'operands')


def cases():
    for graph in ('operands', 'directory'):
        for follow in ('physical', 'H', 'L', 'HL', 'LH'):
            for form in ('1', 'l', 'n'):
                for style in ('plain', 'F', 'p'):
                    for reverse in (False, True):
                        spec = dict(graph=graph, follow=follow, form=form,
                                    style=style, reverse=reverse)
                        options = ['-' + form, '-i', '-k',
                                   *([] if follow == 'physical' else ['-' + c for c in follow]),
                                   *([] if style == 'plain' else ['-' + style]),
                                   *(['-r'] if reverse else [])]
                        operands = (['-d', *[ROOT + '/' + n for n in reversed(NAMES)]]
                                    if graph == 'operands' else [ROOT])
                        yield case('ls', f'dangling-{graph}-{follow}-{form}-{style}-{int(reverse)}',
                                   options + operands, out='ls-dangling', ticket='CSH-140',
                                   err='ls-dangling-diagnostics' if follows(spec) else b'',
                                   status='nonzero' if follows(spec) else 0,
                                   env={'TZ': 'UTC0'}, ls_dangling=spec)


def missing_probe(path):
    try:
        path.stat()
    except OSError as error:
        if error.errno == errno.ENOENT:
            return error.errno
        raise
    raise OSError('dangling stat probe unexpectedly succeeded: ' + str(path))


def setup(directory, row):
    if 'ls_dangling' not in row:
        return None
    if os.getuid() != os.geteuid() or os.geteuid() == 0:
        raise OSError('dangling witnesses require one unprivileged identity')
    root = directory / ROOT
    root.mkdir()
    for name, content in FILES.items():
        path = root / name
        path.write_bytes(content)
        path.chmod(0o640)
    for name, target in LINKS.items():
        (root / name).symlink_to(target)
    for name in NAMES:
        stamp(root / name, STAMP, STAMP)
    before = measurements(root, NAMES)
    probes = {}
    for name, info in before.items():
        kind = stat.S_IFLNK if name in LINKS else stat.S_IFREG
        if stat.S_IFMT(info['mode']) != kind or info['inode'] <= 0 or info['mtime_ns'] != STAMP:
            raise OSError('dangling lstat type/inode/time mismatch: ' + name)
        if info['size'] != len(LINKS[name].encode() if name in LINKS else FILES[name]):
            raise OSError('dangling size mismatch: ' + name)
        if name in LINKS and os.readlink(root / name) != LINKS[name]:
            raise OSError('dangling link text mismatch: ' + name)
        if name in BROKEN:
            probes[name] = dict(lstat_type='symlink', stat_errno=missing_probe(root / name))
    for name in ('absent', 'absent-parent'):
        try:
            (root / name).lstat()
        except FileNotFoundError:
            continue
        raise OSError('missing namespace component exists: ' + name)
    target = (root / 'e-valid').stat()
    if (target.st_dev, target.st_ino) != (before['z-file']['device'], before['z-file']['inode']):
        raise OSError('valid-link referent identity mismatch')
    if target.st_ino == before['e-valid']['inode']:
        raise OSError('valid-link and referent identity must differ')
    try:
        owners = {n: pwd.getpwuid(i['uid']).pw_name for n, i in before.items()}
        groups = {n: grp.getgrgid(i['gid']).gr_name for n, i in before.items()}
    except KeyError as error:
        raise OSError('fixture account lookup unavailable') from error
    return dict(spec=row['ls_dangling'], before=before, probes=probes,
                owners=owners, groups=groups, uid=os.getuid(), euid=os.geteuid(),
                probe='pre-exec lstat identity/type/size/time, stat ENOENT, absent component lstat and valid referent identity')


def output_matches(environment, output):
    spec, before = environment['spec'], environment['before']
    follow = follows(spec)
    names = sorted(NAMES, reverse=spec['reverse'])
    if follow and spec['graph'] == 'operands':
        names = [n for n in names if n not in BROKEN]
    prefix = ROOT + '/' if spec['graph'] == 'operands' else ''
    pattern = b''
    if spec['graph'] == 'directory' and spec['form'] != '1':
        total = sum(before['z-file' if follow and n == 'e-valid' else n]['blocks']
                    for n in names if not (follow and n in BROKEN))
        pattern += rb'total +' + str((total + 1) // 2).encode() + b'\n'
    for name in names:
        failed = follow and name in BROKEN
        info = before['z-file' if follow and name == 'e-valid' else name]
        fields = [rb'\?' if failed else str(info['inode']).encode()]
        if spec['form'] != '1':
            if failed:
                # GNU preserves the known directory-entry type; other fields
                # are unavailable. Keep this profile policy separate from POSIX.
                fields += [rb'l\?{9}', rb'\?', rb'\?', rb'\?', rb'\?', rb'\?']
            else:
                key = 'z-file' if follow and name == 'e-valid' else name
                owner = str(info['uid']) if spec['form'] == 'n' else environment['owners'][key]
                group = str(info['gid']) if spec['form'] == 'n' else environment['groups'][key]
                fields += [re.escape(stat.filemode(info['mode']).encode()) + rb'[+@.]?',
                           str(info['nlink']).encode(), re.escape(owner.encode()), re.escape(group.encode()),
                           str(info['size']).encode(), *date_fields(dict(age='old', offset_minutes=0), STAMP // 10**9)]
        display = re.escape((prefix + name).encode())
        physical = name in LINKS and not follow
        indicator = b'@' if spec['style'] == 'F' and (physical or (failed and spec['form'] == '1')) else b''
        if physical and spec['form'] != '1':
            # STDOUT's second form omits the link indicator. Its first and
            # third forms include it before the arrow. None of these
            # regular/missing referents has a referent indicator.
            target = re.escape(LINKS[name].encode())
            display += (b'(?:@)? -> ' + target
                        if indicator else b' -> ' + target)
        else:
            display += indicator
        fields.append(display)
        pattern += rb' *' + rb'[ \t]+'.join(fields) + b'\n'
    return re.fullmatch(pattern, output) is not None


def diagnostics_match(row, output, provider):
    if not follows(row['ls_dangling']):
        return output == b''
    # Diagnostic wording is unspecified. Require exactly one ENOENT diagnostic
    # for each broken path, no unrelated paths, no repeats and no stdout text.
    lines = output.splitlines(keepends=True)
    if len(lines) != len(BROKEN):
        return False
    seen = set()
    program = rb'(?:' + re.escape(os.fsencode(provider)) + rb'|ls)'
    for line in lines:
        found = [n for n in BROKEN if (ROOT + '/' + n).encode() in line]
        if len(found) != 1 or found[0] in seen:
            return False
        path = re.escape((ROOT + '/' + found[0]).encode())
        if not re.fullmatch(program + rb": (?:cannot (?:access|stat) )?['\"]?" + path +
                            rb"['\"]?: No such file or directory\n", line):
            return False
        seen.add(found[0])
    return seen == set(BROKEN)


def verify(directory, environment):
    if environment is None:
        return [], None
    root = directory / ROOT
    after = measurements(root, NAMES)
    errors = []
    if after != environment['before']:
        errors.append('dangling fixture metadata changed')
    for name, content in FILES.items():
        if not stat.S_ISREG((root / name).lstat().st_mode) or (root / name).read_bytes() != content:
            errors.append('dangling fixture bytes changed: ' + name)
    for name, target in LINKS.items():
        if os.readlink(root / name) != target:
            errors.append('dangling fixture link changed: ' + name)
    for name in BROKEN:
        missing_probe(root / name)
    if sorted(p.name for p in root.iterdir()) != list(NAMES):
        errors.append('dangling fixture namespace changed')
    return errors, after
