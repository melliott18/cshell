"""CSH-142: independently measured, finite acyclic link-resolution limits.

The boundary is a kernel stat observation in this private fixture, not a
portable SYMLOOP_MAX claim or a limit inferred from the selected ls provider.
"""
import errno
import os
import stat

from host_filesystem_cases import case
from host_filesystem_ls_blocks import measurements
from host_filesystem_metadata import stamp, STAMP
import host_filesystem_ls_dangling as listings

ROOT = 'link-limit-list'
CHAIN = 'link-limit-chain'
MAX_LINKS = 128
# Names are fixed; setup supplies measured targets without mutating case rows.
LINKS = dict.fromkeys(('b-boundary', 'c-over', 'd-over-two', 'e-valid'))
BROKEN = ('c-over', 'd-over-two')


def cases():
    names = sorted((*listings.FILES, *LINKS))
    for graph in ('operands', 'directory'):
        for follow in ('physical', 'H', 'L', 'HL', 'LH'):
            for form in ('1', 'l', 'n'):
                for style in ('plain', 'F', 'p'):
                    for reverse in (False, True):
                        spec = dict(graph=graph, follow=follow, form=form,
                                    style=style, reverse=reverse, chain_limits=True)
                        options = ['-' + form, '-i', '-k',
                                   *([] if follow == 'physical' else ['-' + c for c in follow]),
                                   *([] if style == 'plain' else ['-' + style]),
                                   *(['-r'] if reverse else [])]
                        operands = (['-d', *[ROOT + '/' + n for n in reversed(names)]]
                                    if graph == 'operands' else [ROOT])
                        yield case('ls', f'link-limits-{graph}-{follow}-{form}-{style}-{int(reverse)}',
                                   options + operands, out='ls-dangling', ticket='CSH-142',
                                   err='ls-dangling-diagnostics' if listings.follows(spec) else b'',
                                   status='nonzero' if listings.follows(spec) else 0,
                                   env={'TZ': 'UTC0'}, ls_dangling=spec)


def resolution(path, identity):
    try:
        target = path.stat()
    except OSError as error:
        if error.errno == errno.ELOOP:
            return errno.ELOOP
        raise
    if (target.st_dev, target.st_ino) != identity or not stat.S_ISREG(target.st_mode):
        raise OSError('chain referent identity/type mismatch')
    return 0


def prepare_chain(directory):
    root = directory / CHAIN
    root.mkdir()
    target = (directory / ROOT / 'z-file').stat()
    identity = (target.st_dev, target.st_ino)
    links, probes = {}, {}
    first_failure = None
    for depth in range(1, MAX_LINKS + 1):
        name = f'{depth:03d}'
        links[name] = '../' + ROOT + '/z-file' if depth == 1 else f'{depth - 1:03d}'
        (root / name).symlink_to(links[name])
        stamp(root / name, STAMP, STAMP)
        probes[name] = resolution(root / name, identity)
        if probes[name] == errno.ELOOP:
            first_failure = depth
            break
    if first_failure is None or first_failure < 3:
        raise OSError('no usable adjacent success/ELOOP boundary within bounded chain')
    limit = first_failure - 1
    # Each listed link adds one resolution to its chain target. The chain is
    # strictly decreasing, so failure cannot be attributed to a graph cycle.
    displayed = {'b-boundary': f'../{CHAIN}/{limit - 1:03d}',
                 'c-over': f'../{CHAIN}/{limit:03d}',
                 'd-over-two': f'../{CHAIN}/{limit + 1:03d}', 'e-valid': 'z-file'}
    before = measurements(root, links)
    for name, info in before.items():
        if (not stat.S_ISLNK(info['mode']) or info['inode'] <= 0 or
                info['size'] != len(links[name].encode()) or info['mtime_ns'] != STAMP or
                os.readlink(root / name) != links[name]):
            raise OSError('chain nofollow metadata/link mismatch')
    return displayed, dict(limit=limit, first_failure=first_failure,
                           max_links=MAX_LINKS, links=links, probes=probes,
                           identity=identity, before=before)


def verify_chain(directory, chain):
    root = directory / CHAIN
    errors = []
    if measurements(root, chain['links']) != chain['before']:
        errors.append('resolution chain metadata changed')
    if sorted(p.name for p in root.iterdir()) != sorted(chain['links']):
        errors.append('resolution chain namespace changed')
    for name, target in chain['links'].items():
        if os.readlink(root / name) != target:
            errors.append('resolution chain link changed: ' + name)
        if resolution(root / name, tuple(chain['identity'])) != chain['probes'][name]:
            errors.append('resolution chain boundary changed: ' + name)
    # Recheck the successful displayed boundary, not just its chain suffix.
    if resolution(directory / ROOT / 'b-boundary', tuple(chain['identity'])) != 0:
        errors.append('displayed boundary no longer resolves')
    return errors
