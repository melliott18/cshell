"""CSH-135: independently ordered symbolic-link and referent change times.

No privileged clock setting; nofollow utime preserves the authored access and
modification dates while requesting a kernel-generated change time.
"""
import re
import stat
import time
import os

from host_filesystem_cases import case
from host_filesystem_ls_ctime import clock_matches
from host_filesystem_ls_dates import date_fields
import host_filesystem_ls_time_links as links

# Different from name, access-time and modification-time orders. Referent aliases
# alpha/delta tie by inode; the four link change times must be strictly distinct.
CHANGE_ORDER = ('links/charlie', 'links/delta', 'links/bravo', 'links/alpha',
                'targets/a', 'targets/ccc', 'targets/bbbbbbb')


def cases():
    for graph in ('operands', 'directory'):
        for form in ('1', 'l', 'n'):
            for follow in ('physical', 'H', 'L'):
                for reverse in (False, True):
                    options = ['-' + form, '-t', '-c', '-k',
                               *([] if follow == 'physical' else ['-' + follow]),
                               *(['-r'] if reverse else [])]
                    operands = (['-d', *['time-links/links/' + n for n in reversed(links.NAMES)]]
                                if graph == 'operands' else ['time-links/links'])
                    yield case('ls', f'ctime-links-{graph}-{form}-{follow}-' +
                               ('reverse' if reverse else 'forward'), options + operands,
                               ticket='CSH-135', out='ls-ctime-links', env={'TZ': 'UTC0'},
                               ls_ctime_links=dict(graph=graph, form=form,
                                                   follow=follow, reverse=reverse))


def advance(path, previous):
    info = path.lstat()
    deadline = time.monotonic() + 2
    while True:
        os.utime(path, ns=(info.st_atime_ns, info.st_mtime_ns), follow_symlinks=False)
        observed = path.lstat()
        if (observed.st_atime_ns, observed.st_mtime_ns) != (info.st_atime_ns, info.st_mtime_ns):
            raise OSError('change-time link probe altered access/modification times')
        if observed.st_ctime_ns > previous:
            return observed.st_ctime_ns
        if time.monotonic() >= deadline:
            raise OSError('private filesystem cannot establish ordered link change times')
        time.sleep(0.001)


def setup(directory, row):
    if 'ls_ctime_links' not in row:
        return None
    spec = row['ls_ctime_links']
    environment = links.setup(directory, dict(ls_time_links=dict(spec, clock='mtime')))
    root = directory / 'time-links'
    previous = 0
    ctimes = {}
    for name in CHANGE_ORDER:
        previous = ctimes[name] = advance(root / name, previous)
    before = links.measurements(root, environment['before'])
    # Read every inode back after all mutations. A mistaken following utime
    # would change the referent and fail this independent final order check.
    if any(before[name]['ctime_ns'] != value for name, value in ctimes.items()):
        raise OSError('link change-time order changed during setup')
    timestamps = {name: dict(atime_ns=(root / name).lstat().st_atime_ns,
                             mtime_ns=(root / name).lstat().st_mtime_ns)
                  for name in CHANGE_ORDER}
    if timestamps != environment['timestamps']:
        raise OSError('link change-time setup changed authored timestamps')
    now = time.time_ns()
    if not clock_matches(ctimes, now):
        raise OSError('link change-time clock category is not recent and nonfuture')
    environment.update(spec=spec, before=before, ctimes=ctimes, clock_before_ns=now,
                       probe='pre-exec nofollow utime/lstat strict link/referent ctime order, unchanged authored atime/mtime, inode aliases and recent UTC clock guard')
    return environment


def ordered_names(spec):
    names = (['bravo', 'charlie', 'alpha', 'delta'] if links.follows(spec) else
             ['alpha', 'bravo', 'delta', 'charlie'])
    return list(reversed(names)) if spec['reverse'] else names


def output_matches(environment, output):
    spec = environment['spec']
    names = ordered_names(spec)
    prefix = 'time-links/links/' if spec['graph'] == 'operands' else ''
    if spec['form'] == '1':
        return output == ''.join(prefix + n + '\n' for n in names).encode('ascii')
    pattern = b''
    if spec['graph'] == 'directory':
        total = (sum(environment['before'][links.selected_path(spec, n)]['blocks'] for n in names) + 1) // 2
        pattern += b'total +' + str(total).encode() + b'\n'
    for name in names:
        path = links.selected_path(spec, name)
        info = environment['before'][path]
        numeric = spec['form'] == 'n'
        owner = str(info['uid']) if numeric else environment['owners'][path]
        group = str(info['gid']) if numeric else environment['groups'][path]
        dates = date_fields(dict(age='recent', offset_minutes=0), environment['ctimes'][path] // 10**9)
        fields = [re.escape(stat.filemode(info['mode']).encode()) + rb'[+@.]?',
                  str(info['nlink']).encode(), re.escape(owner.encode()), re.escape(group.encode()),
                  str(info['size']).encode(), *dates, (prefix + name).encode()]
        pattern += rb'[ \t]+'.join(fields)
        if not links.follows(spec):
            pattern += b' -> ' + re.escape(links.LINKS[name].encode())
        pattern += b'\n'
    return re.fullmatch(pattern, output) is not None


def verify(directory, environment):
    if environment is None:
        return [], None
    errors, after = links.verify(directory, environment)
    now = time.time_ns()
    if not clock_matches(environment['ctimes'], now):
        errors.append('link change-time clock category changed during execution')
    return errors, dict(measurements=after, clock_after_ns=now)
