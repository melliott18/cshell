"""CSH-140/141: failed link resolution, metadata and continuation.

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

CYCLIC_LINKS = {'b-self': 'b-self', 'c-cycle': 'd-cycle',
                'd-cycle': 'c-cycle', 'e-valid': 'z-file'}


def layout(spec):
    if spec.get('chain_limits'):
        from host_filesystem_ls_link_limits import LINKS as chain_links, BROKEN as chain_broken, ROOT as chain_root
        return spec.get('links', chain_links), chain_broken, chain_root, errno.ELOOP
    if spec.get('failure') == 'ELOOP':
        return CYCLIC_LINKS, ('b-self', 'c-cycle', 'd-cycle'), 'cyclic-list', errno.ELOOP
    return LINKS, BROKEN, ROOT, errno.ENOENT


def cyclic_cases():
    return cases(cyclic=True)


def follows(spec):
    option = spec['follow'][-1:]
    return option == 'L' or (option == 'H' and spec['graph'] == 'operands')


def cases(cyclic=False):
    links, _, root, _ = layout({'failure': 'ELOOP'} if cyclic else {})
    names = tuple(sorted((*FILES, *links)))
    for graph in ('operands', 'directory'):
        for follow in ('physical', 'H', 'L', 'HL', 'LH'):
            for form in ('1', 'l', 'n'):
                for style in ('plain', 'F', 'p'):
                    for reverse in (False, True):
                        spec = dict(graph=graph, follow=follow, form=form,
                                    style=style, reverse=reverse)
                        if cyclic:
                            spec['failure'] = 'ELOOP'
                        options = ['-' + form, '-i', '-k',
                                   *([] if follow == 'physical' else ['-' + c for c in follow]),
                                   *([] if style == 'plain' else ['-' + style]),
                                   *(['-r'] if reverse else [])]
                        operands = (['-d', *[root + '/' + n for n in reversed(names)]]
                                    if graph == 'operands' else [root])
                        yield case('ls', f'{"cyclic" if cyclic else "dangling"}-{graph}-{follow}-{form}-{style}-{int(reverse)}',
                                   options + operands, out='ls-dangling', ticket='CSH-141' if cyclic else 'CSH-140',
                                   err='ls-dangling-diagnostics' if follows(spec) else b'',
                                   status='nonzero' if follows(spec) else 0,
                                   env={'TZ': 'UTC0'}, ls_dangling=spec)


def missing_probe(path, expected_errno=errno.ENOENT):
    try:
        path.stat()
    except OSError as error:
        if error.errno == expected_errno:
            return error.errno
        raise
    raise OSError('dangling stat probe unexpectedly succeeded: ' + str(path))


def setup(directory, row):
    if 'ls_dangling' not in row:
        return None
    if os.getuid() != os.geteuid() or os.geteuid() == 0:
        raise OSError('dangling witnesses require one unprivileged identity')
    spec = dict(row['ls_dangling'])
    if spec.get('chain_limits'):
        # Provider paths are relative to its resolved cwd. An absolute probe
        # through Darwin's /var alias would consume an extra symlink hop.
        directory = directory.resolve(strict=True)
    links, broken, root_name, failure = layout(spec)
    names = tuple(sorted((*FILES, *links)))
    root = directory / root_name
    root.mkdir()
    for name, content in FILES.items():
        path = root / name
        path.write_bytes(content)
        path.chmod(0o640)
    chain = None
    if spec.get('chain_limits'):
        from host_filesystem_ls_link_limits import prepare_chain
        links, chain = prepare_chain(directory)
        spec['links'] = links
    for name, target in links.items():
        (root / name).symlink_to(target)
    for name in names:
        stamp(root / name, STAMP, STAMP)
    before = measurements(root, names)
    probes = {}
    for name, info in before.items():
        kind = stat.S_IFLNK if name in links else stat.S_IFREG
        if stat.S_IFMT(info['mode']) != kind or info['inode'] <= 0 or info['mtime_ns'] != STAMP:
            raise OSError('dangling lstat type/inode/time mismatch: ' + name)
        if info['size'] != len(links[name].encode() if name in links else FILES[name]):
            raise OSError('dangling size mismatch: ' + name)
        if name in links and os.readlink(root / name) != links[name]:
            raise OSError('dangling link text mismatch: ' + name)
        if name in broken:
            probes[name] = dict(lstat_type='symlink', stat_errno=missing_probe(root / name, failure))
    for name in (() if failure == errno.ELOOP else ('absent', 'absent-parent')):
        try:
            (root / name).lstat()
        except FileNotFoundError:
            continue
        raise OSError('missing namespace component exists: ' + name)
    for name in links.keys() - set(broken):
        target = (root / name).stat()
        if (target.st_dev, target.st_ino) != (before['z-file']['device'], before['z-file']['inode']):
            raise OSError('valid-link referent identity mismatch')
        if target.st_ino == before[name]['inode']:
            raise OSError('valid-link and referent identity must differ')
    try:
        owners = {n: pwd.getpwuid(i['uid']).pw_name for n, i in before.items()}
        groups = {n: grp.getgrgid(i['gid']).gr_name for n, i in before.items()}
    except KeyError as error:
        raise OSError('fixture account lookup unavailable') from error
    environment = dict(spec=spec, before=before, probes=probes,
                owners=owners, groups=groups, uid=os.getuid(), euid=os.geteuid(),
                probe='pre-exec lstat identity/type/size/time, stat ' + errno.errorcode[failure] + ', namespace and valid referent identity')
    if chain is not None:
        environment['chain'] = chain
    return environment


def output_matches(environment, output):
    spec, before = environment['spec'], environment['before']
    links, broken, root_name, _ = layout(spec)
    follow = follows(spec)
    names = sorted((*FILES, *links), reverse=spec['reverse'])
    if follow and spec['graph'] == 'operands':
        names = [n for n in names if n not in broken]
    prefix = root_name + '/' if spec['graph'] == 'operands' else ''
    pattern = b''
    if spec['graph'] == 'directory' and spec['form'] != '1':
        total = sum(before['z-file' if follow and n in links and n not in broken else n]['blocks']
                    for n in names if not (follow and n in broken))
        pattern += rb'total +' + str((total + 1) // 2).encode() + b'\n'
    for name in names:
        failed = follow and name in broken
        info = before['z-file' if follow and name in links and name not in broken else name]
        fields = [rb'\?' if failed else str(info['inode']).encode()]
        if spec['form'] != '1':
            if failed:
                # GNU preserves the known directory-entry type; other fields
                # are unavailable. Keep this profile policy separate from POSIX.
                fields += [rb'l\?{9}', rb'\?', rb'\?', rb'\?', rb'\?', rb'\?']
            else:
                key = 'z-file' if follow and name in links and name not in broken else name
                owner = str(info['uid']) if spec['form'] == 'n' else environment['owners'][key]
                group = str(info['gid']) if spec['form'] == 'n' else environment['groups'][key]
                fields += [re.escape(stat.filemode(info['mode']).encode()) + rb'[+@.]?',
                           str(info['nlink']).encode(), re.escape(owner.encode()), re.escape(group.encode()),
                           str(info['size']).encode(), *date_fields(dict(age='old', offset_minutes=0), STAMP // 10**9)]
        display = re.escape((prefix + name).encode())
        physical = name in links and not follow
        indicator = b'@' if spec['style'] == 'F' and (physical or (failed and spec['form'] == '1')) else b''
        if physical and spec['form'] != '1':
            # STDOUT's second form omits the link indicator. Its first and
            # third forms include it before the arrow. None of these
            # regular or unresolvable referents has a referent indicator.
            target = re.escape(links[name].encode())
            display += (b'(?:@)? -> ' + target
                        if indicator else b' -> ' + target)
        else:
            display += indicator
        fields.append(display)
        pattern += rb' *' + rb'[ \t]+'.join(fields) + b'\n'
    return re.fullmatch(pattern, output) is not None


def diagnostics_match(row, output, provider):
    _, broken, root_name, failure = layout(row['ls_dangling'])
    diagnostic = (b'Too many levels of symbolic links' if failure == errno.ELOOP
                  else b'No such file or directory')
    if not follows(row['ls_dangling']):
        return output == b''
    # Diagnostic wording is unspecified. Require exactly one expected-errno diagnostic
    # for each broken path, no unrelated paths, no repeats and no stdout text.
    lines = output.splitlines(keepends=True)
    if len(lines) != len(broken):
        return False
    seen = set()
    program = rb'(?:' + re.escape(os.fsencode(provider)) + rb'|ls)'
    for line in lines:
        found = [n for n in broken if (root_name + '/' + n).encode() in line]
        if len(found) != 1 or found[0] in seen:
            return False
        path = re.escape((root_name + '/' + found[0]).encode())
        if not re.fullmatch(program + rb": (?:cannot (?:access|stat) )?['\"]?" + path +
                            rb"['\"]?: " + re.escape(diagnostic) + rb"\n", line):
            return False
        seen.add(found[0])
    return seen == set(broken)


def verify(directory, environment):
    if environment is None:
        return [], None
    if 'chain' in environment:
        directory = directory.resolve(strict=True)
    links, broken, root_name, failure = layout(environment['spec'])
    names = tuple(sorted((*FILES, *links)))
    root = directory / root_name
    after = measurements(root, names)
    errors = []
    if after != environment['before']:
        errors.append('dangling fixture metadata changed')
    for name, content in FILES.items():
        if not stat.S_ISREG((root / name).lstat().st_mode) or (root / name).read_bytes() != content:
            errors.append('dangling fixture bytes changed: ' + name)
    for name, target in links.items():
        if os.readlink(root / name) != target:
            errors.append('dangling fixture link changed: ' + name)
    for name in broken:
        missing_probe(root / name, failure)
    if sorted(p.name for p in root.iterdir()) != list(names):
        errors.append('dangling fixture namespace changed')
    if 'chain' in environment:
        from host_filesystem_ls_link_limits import verify_chain
        errors.extend(verify_chain(directory, environment['chain']))
    return errors, after
