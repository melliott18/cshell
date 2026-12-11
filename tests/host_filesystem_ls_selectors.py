"""CSH-139: independent time selection and size/time ordering on links."""
import re
import stat

from host_filesystem_ls_dates import date_fields
import host_filesystem_ls_time_links as links
import host_filesystem_ls_ctime_links as changes

# Both selector orders, selectors before/after size, a final -t, and no -t.
SWITCHES = ('uSt', 'cSt', 'tuS', 'tcS', 'tSu', 'tSc', 'Stu', 'Stc',
            'tcSu', 'tuSc', 'tucS', 'tcuS', 'Su', 'Sc', 'uS', 'cS')


def cases():
    for switches in SWITCHES:
        for row in changes.cases():
            spec = row.pop('ls_ctime_links')
            row['id'] = row['id'].replace('ctime-links-', 'time-selectors-' + switches + '-', 1)
            row['ticket'] = 'CSH-139'
            row['stdout'] = 'ls-time-selectors'
            index = row['args'].index('-t')
            row['args'][index:index + 2] = ['-' + c for c in switches]
            spec['switches'] = switches
            row['ls_selectors'] = spec
            yield row


def clock(spec):
    return 'ctime' if spec['switches'].rfind('c') > spec['switches'].rfind('u') else 'atime'


def size_order(spec):
    switches = spec['switches']
    # Issue 8 OPTIONS: when -t is present, -c/-u also compete with -S.
    return 't' not in switches or switches.rfind('S') > max(
        switches.rfind(c) for c in 'tuc')


def setup(directory, row):
    if 'ls_selectors' not in row:
        return None
    environment = changes.setup(directory, dict(ls_ctime_links=row['ls_selectors']))
    environment['probe'] += '; authored size, atime, mtime and ctime orders distinguish selector/sort precedence'
    return environment


def ordered_names(spec):
    if size_order(spec):
        keys = {n: len(links.FILES[links.LINKS[n].rsplit('/', 1)[1]])
                if links.follows(spec) else len(links.LINKS[n]) for n in links.NAMES}
    elif clock(spec) == 'ctime':
        keys = {n: changes.CHANGE_ORDER.index(links.selected_path(spec, n)) for n in links.NAMES}
    else:
        keys = {n: links.TIMES['atime'][links.selected_path(spec, n)] for n in links.NAMES}
    names = sorted(links.NAMES, key=lambda n: (-keys[n], n))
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
        selected = clock(spec)
        ns = (environment['ctimes'][path] if selected == 'ctime'
              else environment['timestamps'][path]['atime_ns'])
        dates = date_fields(dict(age='recent' if selected == 'ctime' else 'old', offset_minutes=0), ns // 10**9)
        fields = [re.escape(stat.filemode(info['mode']).encode()) + rb'[+@.]?',
                  str(info['nlink']).encode(), re.escape(owner.encode()), re.escape(group.encode()),
                  str(info['size']).encode(), *dates, (prefix + name).encode()]
        pattern += rb'[ \t]+'.join(fields)
        if not links.follows(spec):
            pattern += b' -> ' + re.escape(links.LINKS[name].encode())
        pattern += b'\n'
    return re.fullmatch(pattern, output) is not None


def verify(directory, environment):
    return changes.verify(directory, environment)
