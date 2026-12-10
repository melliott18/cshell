#!/usr/bin/env python3
"""Strict CSH-072 filesystem subset; separate --audit retains vendor failures."""
import argparse
import copy
import errno
import json
import locale
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import tarfile

import pty_harness

import smoke
from host_filesystem_cases import UTILITIES, cases, audit_cases, terminal_cases, setup, effect_errors
from host_filesystem_extended import cases as extended_cases
from host_filesystem_remaining import cases as remaining_cases
import host_filesystem_residual_cases as residual
import host_filesystem_isolated as isolated
import host_filesystem_interactive as interactive
import host_filesystem_decisions as decisions
import host_filesystem_metadata as metadata
import host_filesystem_recursive as recursive
import host_filesystem_path_limits as path_limits
import host_filesystem_cwd as cwd_cases
import host_filesystem_creation as creation
import host_filesystem_removal as removal
import host_filesystem_link_graphs as link_graphs
import host_filesystem_link_permissions as link_permissions
import host_filesystem_touch_permissions as touch_permissions
import host_filesystem_touch_current as touch_current
import host_filesystem_touch_objects as touch_objects
import host_filesystem_ls_blocks as ls_blocks
import host_filesystem_ls_totals as ls_totals
import host_filesystem_ls_identity as ls_identity
import host_filesystem_ls_sockets as ls_sockets
import host_filesystem_ls_visibility as ls_visibility
import host_filesystem_ls_recursive as ls_recursive
import host_filesystem_ls_recursive_cycles as ls_recursive_cycles
import host_filesystem_ls_operands as ls_operands
import host_filesystem_ls_names as ls_names
import host_filesystem_ls_output as ls_output
import host_filesystem_ls_utf8 as ls_utf8
import host_filesystem_ls_stream as ls_stream
import host_filesystem_ls_long as ls_long
import host_filesystem_ls_modes as ls_modes
import host_filesystem_ls_dates as ls_dates
import host_filesystem_ls_times as ls_times
import host_filesystem_ls_ctime as ls_ctime
import host_filesystem_ls_time_links as ls_time_links
import host_filesystem_ls_ctime_links as ls_ctime_links
import host_filesystem_ls_selectors as ls_selectors
import host_filesystem_ls_dangling as ls_dangling
import host_filesystem_ls_link_limits as ls_link_limits
import host_filesystem_ls_size_links as ls_size_links
import host_filesystem_ls_size as ls_size
import host_filesystem_output as output_cases
import host_filesystem_magic as magic_cases
import host_filesystem_magic_strings as magic_strings
import host_filesystem_magic_messages as magic_messages
import host_filesystem_magic_types as magic_types
import host_filesystem_magic_defaults as magic_defaults
import host_filesystem_link_bytes as link_bytes
import host_filesystem_calendar as calendar_cases
import host_filesystem_reference as reference_cases
import host_filesystem_datetime as datetime_cases
import host_filesystem_timezone as timezone_cases
import host_filesystem_day_rules as day_rules
import host_filesystem_transition_times as transition_times
from host_filesystem_fault import marker_matches
from host_platform import filesystem_identity
from host_utilities import inventory, match, sanitizer_diagnostic, serial, sha, source_identity


def stdout_matches(expected, output, directory, cwd, row):
    if isinstance(expected, bytes):
        return output == expected
    if expected == 'cwd-renamed':
        return output == os.fsencode(cwd_cases.expected_path(directory, row['cwd_action']) + '\n')
    if expected == 'logical-cwd':
        return output == os.fsencode(str(directory.resolve() / 'logical') + '\n')
    if expected == 'cwd':
        return output == os.fsencode(str(cwd.resolve()) + '\n')
    if expected.startswith('resolved-'):
        return output == os.fsencode(str(directory.resolve() / expected[9:]) + '\n')
    if expected == 'deep-leaf':
        return output == ('deep/' + 'd/' * 64 + 'é\n').encode()
    if expected == 'du-blocks':
        # st_blocks is expressed in 512-byte units; -k rounds up to KiB.
        blocks = ((directory / 'data').stat().st_blocks + 1) // 2
        return re.fullmatch(str(blocks).encode() + rb'[ \t]+data\n', output) is not None
    if expected.startswith('file-'):
        # Descriptive wording is implementation-defined; POSIX requires these
        # classification words and the operand prefix, not vendor magic text.
        name, word = (b'empty', b'empty') if expected == 'file-empty' else (b'tree', b'directory')
        return re.fullmatch(name + rb':[ \t]+[^\n]*\b' + word + rb'\b[^\n]*\n', output) is not None
    if expected == 'df-portable':
        lines = output.splitlines()
        if len(lines) != 2 or lines[0].split() != b'Filesystem 1024-blocks Used Available Capacity Mounted on'.split():
            return False
        fields = re.fullmatch(rb'(\S+)\s+(\d+)\s+(\d+)\s+(-?\d+)\s+(\d+)%\s+(/[^\n]*)', lines[1])
        if not fields:
            return False
        total, used, free, percentage = map(int, fields.group(2, 3, 4, 5))
        # Allocation may race with other filesystem users. Check the normative
        # ceiling relationship, not a snapshot of mutable global free space.
        return total > 0 and (used + free <= 0 or percentage == (100 * used + used + free - 1) // (used + free))
    raise ValueError('unknown stdout oracle: ' + expected)


def stderr_matches(row, output, provider=None):
    if row['stderr'] == 'ls-recursive-cycle-diagnostics':
        return ls_recursive_cycles.diagnostics_match(row, output, provider)
    if row['stderr'] == 'ls-dangling-diagnostics':
        return ls_dangling.diagnostics_match(row, output, provider)
    if row['stderr'] == 'path-limit-diagnostics':
        return path_limits.diagnostics_match(row, output)
    if row['stderr'] == 'dd-records':
        a, b, c, d = row['dd_records']
        prefix = f'{a}+{b} records in\n{c}+{d} records out\n'.encode()
        suffix = output[len(prefix):]
        # STDERR permits diagnostics. Apple emits this exact informational line
        # for an odd swab record; it is not a count/content contract failure.
        if (row['id'] == 'dd/remaining-swab-odd' and platform.system() == 'Darwin'
                and provider == '/bin/dd' and suffix.startswith(b'1 odd length swab record\n')):
            suffix = suffix[len(b'1 odd length swab record\n'):]
        return output.startswith(prefix) and re.fullmatch(
            str(row['dd_bytes']).encode() + rb' bytes[^\n]*\n', suffix) is not None
    if row['stderr'] != 'dd-statistics':
        return match(row['stderr'], output)
    count, size = {'dd/copy': (2, 512), 'dd/skip': (1, 128), 'dd/swab': (2, 8)}[row['id']]
    prefix = f'{count}+0 records in\n{count}+0 records out\n'.encode()
    # Transfer-rate text is an extension, not an exact deterministic byte oracle.
    return output.startswith(prefix) and re.fullmatch(str(size).encode() + rb' bytes[^\n]*\n', output[len(prefix):]) is not None


def read_fault_marker(path):
    """Read only a bounded regular marker through the checked descriptor.

    Markers are child output: a FIFO must not bypass the capture watchdog,
    and a symlink must not redirect the oracle to another file.
    """
    limit = 4096
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
            raise ValueError('fault marker is not a bounded regular file')
        data = os.read(fd, limit + 1)
        if len(data) > limit:
            raise ValueError('fault marker exceeds byte limit')
        marker = json.loads(data)
        if not isinstance(marker, dict):
            raise ValueError('fault marker must be a JSON object')
        return marker
    finally:
        os.close(fd)


def allocation_marker_matches(expected, marker):
    if not isinstance(marker, dict) or set(marker) != {'requested', 'calls', 'triggered'}:
        return False
    if any(type(value) is not int for value in marker.values()):
        return False
    return (marker['requested'] == expected['requested']
            and marker['triggered'] == expected['triggered']
            and expected['calls_min'] <= marker['calls'] <= expected['calls_max'])


def run_case(binary, providers, search_path, row, mode, fixture_root, utf8, timeout=5, sanitizer=False):
    row = copy.deepcopy(row)
    record = dict(id=row['id'], mode=mode, source=row['source'], expected=serial(row), phase='setup', verdict='FAIL')
    temporary = tempfile.mkdtemp(prefix='csh-filesystem-', dir=fixture_root)
    directory = Path(temporary)
    try:
        provider = providers[row['utility']]['path']
        if not provider:
            raise OSError('required executable unavailable: ' + row['utility'])
        if row.get('utf8') and not utf8:
            raise OSError('UTF-8 locale required for deep character oracle')
        cwd = setup(directory, row)
        residual.setup(directory, row)
        creation.setup(directory, row)
        link_graph_environment = link_graphs.setup(directory, row)
        if link_graph_environment is not None:
            record["link_graph_environment"] = serial(link_graph_environment)
        removal_environment = removal.setup(directory, row)
        if removal_environment is not None:
            record["removal_environment"] = removal_environment
        cwd_cases.setup(directory, row)
        if row.get('cwd_action') or 'creation_mask' in row:
            record['expected'] = serial(row)
        link_environment = link_bytes.setup(directory, row)
        if link_environment is not None:
            record['link_environment'] = link_environment
        environment = isolated.setup(directory, row)
        if environment is not None:
            record["isolated_environment"] = environment
        ls_output_environment = ls_output.setup(directory, row)
        if ls_output_environment is not None:
            record['ls_output_environment'] = serial(ls_output_environment)
        ls_selectors_environment = ls_selectors.setup(directory, row)
        if ls_selectors_environment is not None:
            record['ls_selectors_environment'] = serial(ls_selectors_environment)
        ls_ctime_links_environment = ls_ctime_links.setup(directory, row)
        if ls_ctime_links_environment is not None:
            record['ls_ctime_links_environment'] = serial(ls_ctime_links_environment)
        ls_time_links_environment = ls_time_links.setup(directory, row)
        if ls_time_links_environment is not None:
            record['ls_time_links_environment'] = serial(ls_time_links_environment)
        ls_size_links_environment = ls_size_links.setup(directory, row)
        if ls_size_links_environment is not None:
            record['ls_size_links_environment'] = serial(ls_size_links_environment)
        ls_size_environment = ls_size.setup(directory, row)
        if ls_size_environment is not None:
            record['ls_size_environment'] = serial(ls_size_environment)
        ls_ctime_environment = ls_ctime.setup(directory, row)
        if ls_ctime_environment is not None:
            record['ls_ctime_environment'] = serial(ls_ctime_environment)
        ls_times_environment = ls_times.setup(directory, row)
        if ls_times_environment is not None:
            record['ls_times_environment'] = serial(ls_times_environment)
        ls_dates_environment = ls_dates.setup(directory, row)
        if ls_dates_environment is not None:
            record['ls_dates_environment'] = serial(ls_dates_environment)
        ls_modes_environment = ls_modes.setup(directory, row)
        if ls_modes_environment is not None:
            record['ls_modes_environment'] = serial(ls_modes_environment)
        ls_long_environment = ls_long.setup(directory, row)
        if ls_long_environment is not None:
            record['ls_long_environment'] = serial(ls_long_environment)
        ls_stream_environment = ls_stream.setup(directory, row)
        if ls_stream_environment is not None:
            record['ls_stream_environment'] = serial(ls_stream_environment)
        ls_utf8_environment = ls_utf8.setup(directory, row, utf8)
        if ls_utf8_environment is not None:
            record['ls_utf8_environment'] = serial(ls_utf8_environment)
        ls_names_environment = ls_names.setup(directory, row)
        if ls_names_environment is not None:
            record['ls_names_environment'] = serial(ls_names_environment)
        ls_dangling_environment = ls_dangling.setup(directory, row)
        if ls_dangling_environment is not None:
            record['ls_dangling_environment'] = serial(ls_dangling_environment)
        ls_operands_environment = ls_operands.setup(directory, row)
        if ls_operands_environment is not None:
            record['ls_operands_environment'] = serial(ls_operands_environment)
        ls_recursive_cycles_environment = ls_recursive_cycles.setup(directory, row)
        if ls_recursive_cycles_environment is not None:
            record['ls_recursive_cycles_environment'] = serial(ls_recursive_cycles_environment)
        ls_recursive_environment = ls_recursive.setup(directory, row)
        if ls_recursive_environment is not None:
            record['ls_recursive_environment'] = serial(ls_recursive_environment)
        ls_visibility_environment = ls_visibility.setup(directory, row)
        if ls_visibility_environment is not None:
            record['ls_visibility_environment'] = serial(ls_visibility_environment)
        ls_socket_environment = ls_sockets.setup(directory, row)
        if ls_socket_environment is not None:
            record['ls_socket_environment'] = serial(ls_socket_environment)
        ls_identity_environment = ls_identity.setup(directory, row)
        if ls_identity_environment is not None:
            record['ls_identity_environment'] = serial(ls_identity_environment)
        ls_total_environment = ls_totals.setup(directory, row)
        if ls_total_environment is not None:
            record["ls_total_environment"] = serial(ls_total_environment)
        ls_block_environment = ls_blocks.setup(directory, row)
        if ls_block_environment is not None:
            record["ls_block_environment"] = serial(ls_block_environment)
        touch_object_environment = touch_objects.setup(directory, row)
        if touch_object_environment is not None:
            record['touch_object_environment'] = serial(touch_object_environment)
        touch_current_environment = touch_current.setup(directory, row)
        if touch_current_environment is not None:
            record['touch_current_environment'] = serial(touch_current_environment)
        touch_permission_environment = touch_permissions.setup(directory, row)
        if touch_permission_environment is not None:
            record['touch_permission_environment'] = serial(touch_permission_environment)
        reference_environment = reference_cases.setup(directory, row)
        if reference_environment is not None:
            record["reference_environment"] = reference_environment
        datetime_environment = datetime_cases.setup(directory, row)
        if datetime_environment is not None:
            record["datetime_environment"] = datetime_environment
        calendar_environment = calendar_cases.setup(directory, row)
        if calendar_environment is not None:
            record['calendar_environment'] = calendar_environment
        magic_environment = magic_cases.setup(directory, row)
        if magic_environment is not None:
            record['magic_environment'] = magic_environment
        metadata_environment = metadata.setup(directory, row)
        if metadata_environment is not None:
            record['metadata_environment'] = metadata_environment
        path_environment = path_limits.setup(directory, row)
        if path_environment is not None:
            record['path_limit_environment'] = path_environment
            record['expected'] = serial(row)
        env = {'PATH': search_path, 'TZ': 'UTC0', 'LC_ALL': utf8 if row.get('utf8') else 'C'}
        if row.get('ctype_only'):
            env.update(LC_ALL='', LANG='C', LC_CTYPE=utf8, LC_COLLATE='C', LC_MESSAGES='C')
        env.update(row.get('env', {}))
        if row.get('logical_cwd'):
            env['PWD'] = str(directory.resolve() / 'logical')
        if sanitizer:
            env.update(ASAN_OPTIONS='halt_on_error=1' + (':detect_leaks=0' if platform.system() == 'Linux' else ''),
                       UBSAN_OPTIONS='halt_on_error=1')
        argv = [row['utility'], *row['args']]
        direct = [provider, *row['args']]
        action = ('file-size' if row.get('fault') else 'closed-output' if row.get('closed_stdout') else row.get('io_action'))
        if action:
            wrapper = [sys.executable, '-S', str(Path(__file__).with_name('host_filesystem_fault.py')), action]
            argv = wrapper + direct
            direct = argv
        if row.get('cwd_action'):
            argv = [sys.executable, '-S', str(Path(__file__).with_name('host_filesystem_cwd_exec.py')),
                    *(['--logical-fallback'] if row.get('logical_fallback') else []),
                    row['cwd_action'], *direct]
            direct = argv
        if 'creation_mask' in row:
            argv = [sys.executable, '-S', str(Path(__file__).with_name('host_filesystem_creation_exec.py')),
                    format(row['creation_mask'], '03o'), *direct]
            direct = argv
        if row.get('overwrite_prompt'):
            argv = [sys.executable, '-S', str(Path(__file__).with_name('host_filesystem_prompt_exec.py')), *direct]
            direct = argv
        if row.get('link_permission'):
            argv = [sys.executable, '-S', str(Path(__file__).with_name('host_filesystem_link_exec.py')), *direct]
            direct = argv
        if row.get('touch_permission') or row.get('touch_objects'):
            argv = [sys.executable, '-S', str(Path(__file__).with_name('host_filesystem_touch_exec.py')), *direct]
            direct = argv
        if row.get('touch_current'):
            argv = [sys.executable, '-S', str(Path(__file__).with_name('host_filesystem_touch_current_exec.py')),
                    format(row['touch_current']['mask'], '03o'), *direct]
            direct = argv
        script = shlex.join(argv) + '\n'
        invocation = dict(stdin='', env=env)
        executable = binary
        if mode in ('direct', 'pty-direct'):
            executable, invocation['args'] = Path(direct[0]), direct[1:]
        elif mode in ('string', 'pty-string'):
            invocation['args'] = ['-c', script]
        elif mode in ('file', 'pty-file'):
            (cwd / 'script').write_text(script)
            invocation['args'] = ['script']
        elif mode == 'stdin':
            invocation.update(args=[], stdin=script)
        else:
            raise ValueError('unknown invocation mode')
        if mode.startswith('pty-'):
            invocation.update(transport='pty', steps=[{'expect': 'data'}, {'send': (row['response'] or '') + '\n'}])
            if row.get('overwrite_prompt'):
                invocation['steps'] = interactive.steps(row)
            invocation.pop('stdin')
        link_permission_environment = link_permissions.arm(directory, row)
        if link_permission_environment is not None:
            record['link_permission_environment'] = link_permission_environment
        touch_permission_armed = touch_permissions.arm(directory, row)
        if touch_permission_armed is not None:
            record['touch_permission_armed'] = touch_permission_armed
        removal.arm(directory, row, removal_environment)
        permission = residual.arm(directory, row)
        if permission is not None:
            record['permission_environment'] = permission
        record.update(phase='assertion', invocation=invocation, executable=str(executable), fixture=str(directory))
        touch_start = touch_current.clock() if touch_current_environment is not None else None
        status, output, errors = smoke.capture(executable, invocation, cwd, timeout, 65536,
                                               file_size_limit=512 if row.get('fault') else None)
        touch_end = touch_current.clock() if touch_current_environment is not None else None
        output = {k: bytes(v) for k, v in output.items()}
        record['captured'] = serial(dict(status=status, **output, capture_errors=list(errors)))
        if mode.startswith('pty-'):
            # POSIX specifies a prompt on stderr but leaves its wording open.
            # The PTY merges streams; exact selected-vendor prompt plus effects.
            if row.get('overwrite_prompt'):
                if not interactive.output_matches(row, provider, output['output']):
                    errors.append('terminal prompt mismatch')
                record['phase'] = 'terminal-setup'
                marker = json.loads((cwd / '.prompt-environment.json').read_text())
                if marker != dict(phase='armed', provider=provider, stdin_tty=True,
                                  stderr_tty=True, stdout_tty=False, foreground=True):
                    errors.append('owned terminal environment was not independently armed')
                record['phase'] = 'assertion'
                record['prompt_environment'] = marker
                record['terminal_output'] = serial(output['output'])
                output = {'stdout': (cwd / '.prompt-stdout').read_bytes(), 'stderr': b''}
            else:
                prefix = os.fsencode(provider if mode == 'pty-direct' else 'rm')
                # The selected GNU provider can run on Darwin too. Wording is
                # unspecified; accept only the two complete known transcripts.
                prompts = (b'remove data? ', prefix + b": remove regular file 'data'? ")
                if output['output'] not in prompts:
                    errors.append('terminal prompt mismatch')
                record['terminal_output'] = serial(output['output'])
                output = {'stdout': b'', 'stderr': b''}
        if row.get('link_permission'):
            try:
                marker = json.loads((cwd / '.link-exec.json').read_text())
                record['link_exec'] = marker
                if marker != dict(phase='exec', provider=provider, uid=os.getuid(), euid=os.geteuid()):
                    errors.append('link provider exec failed or identity changed')
            except (OSError, ValueError) as error:
                errors.append('missing/invalid link exec marker: ' + str(error))
        if row.get('touch_permission') or row.get('touch_objects'):
            try:
                marker = json.loads((cwd / '.touch-exec.json').read_text())
                record['touch_exec'] = marker
                if marker != dict(phase='exec', provider=provider, uid=os.getuid(), euid=os.geteuid()):
                    errors.append('touch provider exec failed or identity changed')
            except (OSError, ValueError) as error:
                errors.append('missing/invalid touch exec marker: ' + str(error))
        if touch_current_environment is not None:
            try:
                marker = json.loads((cwd / '.touch-current-exec.json').read_text())
                record['touch_current_exec'] = marker
                if not touch_current.marker_matches(marker, row['touch_current'], provider):
                    errors.append('touch current setup/exec failed or identity changed')
            except (OSError, ValueError) as error:
                errors.append('missing/invalid touch current exec marker: ' + str(error))
        if action:
            try:
                marker = read_fault_marker(cwd / '.io-fault.json')
                expected_errno = {'file-size': errno.EFBIG, 'closed-output': errno.EBADF,
                                  'closed-input': errno.EBADF, 'broken-pipe': errno.EPIPE, 'enospc': errno.ENOSPC}[action]
                if not marker_matches(marker, action, provider, expected_errno):
                    errors.append('I/O fault was not independently armed')
                record['kernel_fault'] = marker
            except (OSError, ValueError) as error:
                errors.append('missing/invalid kernel fault marker: ' + str(error))
        if 'allocation_fault' in row or row.get('allocation_probe'):
            try:
                marker = read_fault_marker(cwd / '.allocation-fault.json')
                expected = row.get('allocation_fault', dict(requested=0, triggered=0, calls_min=1, calls_max=128))
                if not allocation_marker_matches(expected, marker):
                    errors.append('allocation fault coverage mismatch')
                record['allocation_fault'] = marker
            except (OSError, ValueError) as error:
                errors.append('missing/invalid allocation marker: ' + str(error))
        if row.get('cwd_action'):
            try:
                marker, cwd_errors = cwd_cases.verify(directory, row, provider)
                record['cwd_environment'] = marker
                errors.extend(cwd_errors)
            except (OSError, ValueError, TypeError) as error:
                errors.append('missing/invalid cwd marker: ' + str(error))
        if 'creation_mask' in row:
            try:
                marker, creation_errors = creation.verify(directory, row, provider)
                record['creation_environment'] = marker
                errors.extend(creation_errors)
            except (OSError, ValueError, TypeError) as error:
                errors.append('missing/invalid creation marker: ' + str(error))
        residual.restore(directory, row)
        output_errors, output_observed = ls_output.verify(directory, ls_output_environment)
        errors.extend(output_errors)
        if output_observed is not None:
            record['ls_output_observed'] = output_observed
        selector_errors, selector_observed = ls_selectors.verify(directory, ls_selectors_environment)
        errors.extend(selector_errors)
        if ls_selectors_environment is not None:
            record['ls_selectors_observed'] = selector_observed
        link_ctime_errors, link_ctime_observed = ls_ctime_links.verify(directory, ls_ctime_links_environment)
        errors.extend(link_ctime_errors)
        if ls_ctime_links_environment is not None:
            record['ls_ctime_links_observed'] = link_ctime_observed
        link_time_errors, link_time_observed = ls_time_links.verify(directory, ls_time_links_environment)
        errors.extend(link_time_errors)
        if ls_time_links_environment is not None:
            record['ls_time_links_observed'] = link_time_observed
        link_size_errors, link_size_observed = ls_size_links.verify(directory, ls_size_links_environment)
        errors.extend(link_size_errors)
        if ls_size_links_environment is not None:
            record['ls_size_links_observed'] = link_size_observed
        size_errors, size_observed = ls_size.verify(directory, ls_size_environment)
        errors.extend(size_errors)
        if ls_size_environment is not None:
            record['ls_size_observed'] = size_observed
        ctime_errors, ctime_observed = ls_ctime.verify(directory, ls_ctime_environment)
        errors.extend(ctime_errors)
        if ls_ctime_environment is not None:
            record['ls_ctime_observed'] = ctime_observed
        time_errors, time_observed = ls_times.verify(directory, ls_times_environment)
        errors.extend(time_errors)
        if ls_times_environment is not None:
            record['ls_times_observed'] = time_observed
        date_errors, date_observed = ls_dates.verify(directory, ls_dates_environment)
        errors.extend(date_errors)
        if ls_dates_environment is not None:
            record['ls_dates_observed'] = date_observed
        mode_errors, mode_observed = ls_modes.verify(directory, ls_modes_environment)
        errors.extend(mode_errors)
        if ls_modes_environment is not None:
            record['ls_modes_observed'] = mode_observed
        long_errors, long_observed = ls_long.verify(directory, ls_long_environment)
        errors.extend(long_errors)
        if long_observed is not None:
            record['ls_long_observed'] = long_observed
        stream_errors, stream_observed = ls_stream.verify(directory, ls_stream_environment)
        errors.extend(stream_errors)
        if stream_observed is not None:
            record['ls_stream_observed'] = stream_observed
        utf8_errors, utf8_observed = ls_utf8.verify(directory, ls_utf8_environment)
        errors.extend(utf8_errors)
        if utf8_observed is not None:
            record['ls_utf8_observed'] = utf8_observed
        names_errors, names_observed = ls_names.verify(directory, ls_names_environment)
        errors.extend(names_errors)
        if names_observed is not None:
            record['ls_names_observed'] = names_observed
        dangling_errors, dangling_observed = ls_dangling.verify(directory, ls_dangling_environment)
        errors.extend(dangling_errors)
        if dangling_observed is not None:
            record['ls_dangling_observed'] = dangling_observed
        operands_errors, operands_observed = ls_operands.verify(directory, ls_operands_environment)
        errors.extend(operands_errors)
        if operands_observed is not None:
            record['ls_operands_observed'] = operands_observed
        cycle_errors, cycle_observed = ls_recursive_cycles.verify(directory, ls_recursive_cycles_environment)
        errors.extend(cycle_errors)
        if cycle_observed is not None:
            record['ls_recursive_cycles_observed'] = cycle_observed
        recursive_errors, recursive_observed = ls_recursive.verify(directory, ls_recursive_environment)
        errors.extend(recursive_errors)
        if recursive_observed is not None:
            record['ls_recursive_observed'] = recursive_observed
        visibility_errors, visibility_observed = ls_visibility.verify(directory, ls_visibility_environment)
        errors.extend(visibility_errors)
        if visibility_observed is not None:
            record['ls_visibility_observed'] = visibility_observed
        socket_errors, socket_observed = ls_sockets.verify(directory, ls_socket_environment)
        errors.extend(socket_errors)
        if socket_observed is not None:
            record['ls_socket_observed'] = socket_observed
        identity_errors, identity_observed = ls_identity.verify(directory, ls_identity_environment)
        errors.extend(identity_errors)
        if identity_observed is not None:
            record['ls_identity_observed'] = identity_observed
        total_errors, total_observed = ls_totals.verify(directory, ls_total_environment)
        errors.extend(total_errors)
        if total_observed is not None:
            record["ls_total_observed"] = total_observed
        block_errors, block_observed = ls_blocks.verify(directory, ls_block_environment)
        errors.extend(block_errors)
        if block_observed is not None:
            record["ls_block_observed"] = block_observed
        object_errors, object_observed = touch_objects.verify(directory, row, touch_object_environment)
        errors.extend(object_errors)
        if object_observed is not None:
            record['touch_object_observed'] = object_observed
        current_errors, current_observed = touch_current.verify(directory, row, touch_current_environment, touch_start, touch_end)
        errors.extend(current_errors)
        if current_observed is not None:
            record['touch_current_observed'] = current_observed
        touch_errors, touch_observed = touch_permissions.verify(directory, row, touch_permission_environment)
        errors.extend(touch_errors)
        if touch_observed is not None:
            record['touch_permission_observed'] = touch_observed
        link_permission_errors, link_permission_observed = link_permissions.verify(directory, row)
        errors.extend(link_permission_errors)
        if link_permission_observed is not None:
            record['link_permission_observed'] = link_permission_observed
        link_graph_errors, link_graph_observed = link_graphs.verify(directory, row, link_graph_environment)
        errors.extend(link_graph_errors)
        if link_graph_observed is not None:
            record["link_graph_observed"] = link_graph_observed
        removal_errors, removal_observed = removal.verify(directory, row, removal_environment)
        errors.extend(removal_errors)
        if removal_observed is not None:
            record["removal_observed"] = removal_observed
        errors.extend(isolated.verify(directory, environment))
        metadata_errors, metadata_observed = metadata.verify(directory, metadata_environment)
        errors.extend(metadata_errors)
        if metadata_environment is not None:
            record['metadata_observed'] = metadata_observed
        reference_errors, reference_observed = reference_cases.verify(directory, reference_environment)
        errors.extend(reference_errors)
        if reference_observed is not None:
            record["reference_observed"] = reference_observed
        datetime_errors, datetime_observed = datetime_cases.verify(directory, datetime_environment)
        errors.extend(datetime_errors)
        if datetime_observed is not None:
            record["datetime_observed"] = datetime_observed
        link_errors, link_observed = link_bytes.verify(directory, link_environment)
        errors.extend(link_errors)
        if link_observed is not None:
            record['link_observed'] = link_observed
        effects, observed = effect_errors(directory, row)
        errors.extend(effects)
        if not match(row['status'], status):
            errors.append('status mismatch')
        stdout_ok = (ls_dangling.output_matches(ls_dangling_environment, output['stdout'])
                     if row['stdout'] == 'ls-dangling' else ls_selectors.output_matches(ls_selectors_environment, output['stdout'])
                     if row['stdout'] == 'ls-time-selectors' else ls_ctime_links.output_matches(ls_ctime_links_environment, output['stdout'])
                     if row['stdout'] == 'ls-ctime-links' else ls_time_links.output_matches(ls_time_links_environment, output['stdout'])
                     if row['stdout'] == 'ls-time-links' else ls_size_links.output_matches(ls_size_links_environment, output['stdout'])
                     if row['stdout'] == 'ls-size-links' else ls_size.output_matches(ls_size_environment, output['stdout'])
                     if row['stdout'] == 'ls-size' else ls_ctime.output_matches(ls_ctime_environment, output['stdout'])
                     if row['stdout'] == 'ls-ctime' else ls_times.output_matches(ls_times_environment, output['stdout'])
                     if row['stdout'] == 'ls-times' else ls_dates.output_matches(ls_dates_environment, output['stdout'])
                     if row['stdout'] == 'ls-dates' else ls_modes.output_matches(ls_modes_environment, output['stdout'])
                     if row['stdout'] == 'ls-modes' else ls_long.output_matches(ls_long_environment, output['stdout'])
                     if row['stdout'] == 'ls-long' else ls_stream.output_matches(ls_stream_environment, output['stdout'])
                     if row['stdout'] == 'ls-stream' else ls_utf8.output_matches(ls_utf8_environment, output['stdout'])
                     if row['stdout'] == 'ls-utf8' else ls_names.output_matches(ls_names_environment, output['stdout'])
                     if row['stdout'] == 'ls-names' else ls_operands.output_matches(ls_operands_environment, output['stdout'])
                     if row['stdout'] == 'ls-operands' else ls_recursive.output_matches(ls_recursive_environment, output['stdout'])
                     if row['stdout'] == 'ls-recursive' else ls_recursive_cycles.output_matches(ls_recursive_cycles_environment, output['stdout'])
                     if row['stdout'] == 'ls-recursive-cycles' else ls_visibility.output_matches(ls_visibility_environment, output['stdout'])
                     if row['stdout'] == 'ls-visibility' else ls_sockets.output_matches(ls_socket_environment, output['stdout'])
                     if row['stdout'] == 'ls-sockets' else ls_identity.output_matches(ls_identity_environment, output['stdout'])
                     if row['stdout'] == 'ls-identity' else
                     ls_totals.output_matches(ls_total_environment, output["stdout"])
                     if row["stdout"] == "ls-totals" else
                     ls_blocks.output_matches(ls_block_environment, output["stdout"])
                     if row["stdout"] == "ls-blocks" else
                     metadata.listing_matches(metadata_environment, output['stdout'])
                     if row['stdout'] == 'metadata-listing' else
                     isolated.accounting_matches(environment, output['stdout'])
                     if row['stdout'] == 'isolated-du' else
                     stdout_matches(row['stdout'], output['stdout'], directory, cwd, row))
        if not stdout_ok:
            errors.append('stdout mismatch')
        if not stderr_matches(row, output['stderr'], provider):
            errors.append('stderr mismatch')
        if sanitizer_diagnostic(output):
            errors.append('sanitizer diagnostic')
        record.update(actual=serial(dict(status=status, **output, effects=observed)), errors=errors,
                      verdict='FAIL' if errors else 'PASS')
    except (OSError, ValueError, subprocess.SubprocessError, tarfile.TarError, pty_harness.PtyUnavailable) as error:
        record.update(error=str(error), errno=getattr(error, 'errno', None))
    finally:
        try:
            residual.restore(directory, row)
            creation.restore(directory, row)
            removal.restore(directory, row)
            link_permissions.restore(directory, row)
            touch_permissions.restore(directory, row)
            touch_objects.restore(directory, row)
            shutil.rmtree(directory)
            record['cleanup'] = not directory.exists()
        except OSError as error:
            record.update(cleanup=False, cleanup_error=str(error), verdict='FAIL')
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--path', default=os.defpath)
    parser.add_argument('--record', type=Path, required=True)
    parser.add_argument('--fixture-root', type=Path, default=Path(tempfile.gettempdir()))
    parser.add_argument('--audit', action='store_true')
    parser.add_argument('--sanitizer', action='store_true')
    parser.add_argument('--provider-audit', action='store_true', help='Require cycle/archive/fault provider contracts; all are mandatory in the selected profile')
    parser.add_argument('--ls-recursive-cycles-only', action='store_true', help='Select CSH-145 recursive directory cycles and continuation')
    parser.add_argument('--ls-link-limits-only', action='store_true', help='Select CSH-142 measured acyclic link-resolution limits')
    parser.add_argument('--ls-cyclic-only', action='store_true', help='Select CSH-141 cyclic link listings and errors')
    parser.add_argument('--ls-dangling-only', action='store_true', help='Select CSH-140 dangling link listings and errors')
    parser.add_argument('--ls-time-selectors-only', action='store_true', help='Select CSH-139 ls time-selector/sort-key interactions')
    parser.add_argument('--ls-sort-precedence-only', action='store_true', help='Select CSH-138 ls size/time sorting option precedence')
    parser.add_argument('--ls-nanosecond-links-only', action='store_true', help='Select CSH-137 ls symlink nanosecond sorting')
    parser.add_argument('--ls-ctime-links-only', action='store_true', help='Select CSH-135 ls symlink change-time sorting')
    parser.add_argument('--ls-time-links-only', action='store_true', help='Select CSH-134 ls symlink time sorting')
    parser.add_argument('--ls-size-links-only', action='store_true', help='Select CSH-133 ls symlink size sorting')
    parser.add_argument('--ls-size-only', action='store_true', help='Select CSH-132 ls size/time sorting precedence')
    parser.add_argument('--ls-ctime-only', action='store_true', help='Select CSH-131 ls change-time selection and sorting')
    parser.add_argument('--ls-times-only', action='store_true', help='Select CSH-130 ls timestamp selection and sorting')
    parser.add_argument('--ls-dates-only', action='store_true', help='Select CSH-128 ls date rendering')
    parser.add_argument('--ls-modes-only', action='store_true', help='Select CSH-127 ls permission rendering')
    parser.add_argument('--ls-long-only', action='store_true', help='Select CSH-126 ls long listings')
    parser.add_argument('--ls-stream-only', action='store_true', help='Select CSH-125 ls stream formatting')
    parser.add_argument('--ls-utf8-only', action='store_true', help='Select CSH-124 UTF-8 ls character rendering')
    parser.add_argument('--ls-output-only', action='store_true', help='Select CSH-123 ls kernel output failures')
    parser.add_argument('--ls-names-only', action='store_true', help='Select CSH-122 literal and -q filename rendering')
    parser.add_argument('--ls-operands-only', action='store_true', help='Select CSH-121 mixed operands and symlink following')
    parser.add_argument('--ls-recursive-only', action='store_true', help='Select CSH-120 recursive hidden and directory-link graphs')
    parser.add_argument('--ls-visibility-only', action='store_true', help='Select CSH-119 hidden and dot entries')
    parser.add_argument('--ls-sockets-only', action='store_true', help='Select CSH-118 measured ls socket rendering')
    parser.add_argument('--ls-identity-only', action='store_true', help='Select CSH-117 measured ls inode/type rendering')
    parser.add_argument('--ls-totals-only', action='store_true', help='Select CSH-116 measured ls directory totals')
    parser.add_argument('--ls-blocks-only', action='store_true', help='Select CSH-115 measured ls block allocation')
    parser.add_argument('--touch-objects-only', action='store_true', help='Select CSH-114 touch object/namespace boundaries')
    parser.add_argument('--touch-current-only', action='store_true', help='Select CSH-113 touch creation/current-time boundaries')
    parser.add_argument('--touch-permissions-only', action='store_true', help='Select CSH-112 touch permission boundaries')
    parser.add_argument('--link-permissions-only', action='store_true', help='Select CSH-111 ln permission boundaries')
    parser.add_argument('--link-graphs-only', action='store_true', help='Select CSH-110 ln destinations and continuation')
    parser.add_argument('--removal-only', action='store_true', help='Select CSH-109 rmdir graphs and ancestor permissions')
    parser.add_argument('--parent-graphs-only', action='store_true', help='Select CSH-108 mkdir parent graphs')
    parser.add_argument('--omitted-who-only', action='store_true', help='Select CSH-107 symbolic creation modes with omitted who')
    parser.add_argument('--link-bytes-only', action='store_true', help='Select CSH-106 opaque link byte and length witnesses')
    parser.add_argument('--magic-defaults-only', action='store_true', help='Select CSH-105 default numeric widths and aliases')
    parser.add_argument('--magic-types-only', action='store_true', help='Select CSH-104 portable numeric magic types')
    parser.add_argument('--magic-messages-only', action='store_true', help='Select CSH-103 printf-style magic messages')
    parser.add_argument('--magic-strings-only', action='store_true', help='Select CSH-102 string escapes and offset boundaries')
    parser.add_argument('--transition-times-only', action='store_true', help='Select CSH-101 explicit transition clocks and sub-hour daylight offsets')
    parser.add_argument('--day-rules-only', action='store_true', help='Select CSH-100 Julian and numbered day rules')
    parser.add_argument('--timezone-only', action='store_true', help='Select CSH-099 explicit daylight-saving rules')
    parser.add_argument('--datetime-only', action='store_true', help='Select CSH-098 date syntax, fractions and fixed timezones')
    parser.add_argument('--reference-only', action='store_true', help='Select CSH-097 reference timestamps and alias graphs')
    parser.add_argument('--calendar-only', action='store_true', help='Select CSH-096 touch calendar boundaries and timestamp selection')
    parser.add_argument('--magic-only', action='store_true', help='Select CSH-095 authored numeric magic boundaries and precedence')
    parser.add_argument('--cwd-logical-only', action='store_true', help='Select CSH-094 inherited-PWD fallback after namespace changes')
    parser.add_argument('--output-only', action='store_true', help='Select CSH-093 independently armed output failures')
    parser.add_argument('--creation-only', action='store_true', help='Select CSH-092 creation masks and symbolic modes')
    parser.add_argument('--cwd-only', action='store_true', help='Select CSH-091 renamed/deleted physical working directories')
    parser.add_argument('--path-limits-only', action='store_true', help='Select CSH-090 measured total pathname byte boundaries')
    parser.add_argument('--recursive-only', action='store_true', help='Select CSH-089 declined-child and nested recursive decisions')
    parser.add_argument('--metadata-only', action='store_true', help='Select CSH-088 measured metadata and timestamp environments')
    parser.add_argument('--decisions-only', action='store_true', help='Select CSH-087 operand and recursive decisions')
    parser.add_argument('--interactive-only', action='store_true', help='Select CSH-086 owned-PTY overwrite decisions')
    parser.add_argument('--isolated-only', action='store_true', help='Select CSH-085 private accounting, magic and timestamp environments')
    parser.add_argument('--residual-only', action='store_true', help='Select CSH-084 private residual environments')
    parser.add_argument('--remaining-only', action='store_true', help='Select CSH-080 ordinary filesystem contracts')
    parser.add_argument('--extended-only', action='store_true', help='Select only traversal/link/metadata/archive/I/O extensions')
    args = parser.parse_args()
    providers = inventory(args.path, UTILITIES)
    utf8 = None
    previous = locale.setlocale(locale.LC_CTYPE)
    for candidate in ('en_US.UTF-8', 'C.UTF-8', 'en_US.utf8'):
        try:
            locale.setlocale(locale.LC_CTYPE, candidate)
            if locale.nl_langinfo(locale.CODESET).lower().replace('-', '') == 'utf8':
                utf8 = candidate
                break
        except locale.Error:
            pass
    locale.setlocale(locale.LC_CTYPE, previous)
    rows = [row for row in extended_cases() if args.provider_audit or not row.get('provider_audit')]
    if args.ls_recursive_cycles_only:
        rows = list(ls_recursive_cycles.cases())
    elif args.ls_link_limits_only:
        rows = list(ls_link_limits.cases())
    elif args.ls_cyclic_only:
        rows = list(ls_dangling.cyclic_cases())
    elif args.ls_dangling_only:
        rows = list(ls_dangling.cases())
    elif args.ls_time_selectors_only:
        rows = list(ls_selectors.cases())
    elif args.ls_sort_precedence_only:
        rows = list(ls_time_links.precedence_cases())
    elif args.ls_nanosecond_links_only:
        rows = list(ls_time_links.nanosecond_cases())
    elif args.ls_ctime_links_only:
        rows = list(ls_ctime_links.cases())
    elif args.ls_time_links_only:
        rows = list(ls_time_links.cases())
    elif args.ls_size_links_only:
        rows = list(ls_size_links.cases())
    elif args.ls_size_only:
        rows = list(ls_size.cases())
    elif args.ls_ctime_only:
        rows = list(ls_ctime.cases())
    elif args.ls_times_only:
        rows = list(ls_times.cases())
    elif args.ls_dates_only:
        rows = list(ls_dates.cases())
    elif args.ls_modes_only:
        rows = list(ls_modes.cases())
    elif args.ls_long_only:
        rows = list(ls_long.cases())
    elif args.ls_stream_only:
        rows = list(ls_stream.cases())
    elif args.ls_utf8_only:
        rows = list(ls_utf8.cases())
    elif args.ls_output_only:
        rows = list(ls_output.cases())
    elif args.ls_names_only:
        rows = list(ls_names.cases())
    elif args.ls_operands_only:
        rows = list(ls_operands.cases())
    elif args.ls_recursive_only:
        rows = list(ls_recursive.cases())
    elif args.ls_visibility_only:
        rows = list(ls_visibility.cases())
    elif args.ls_sockets_only:
        rows = list(ls_sockets.cases())
    elif args.ls_identity_only:
        rows = list(ls_identity.cases())
    elif args.ls_totals_only:
        rows = list(ls_totals.cases())
    elif args.ls_blocks_only:
        rows = list(ls_blocks.cases())
    elif args.touch_objects_only:
        rows = list(touch_objects.cases())
    elif args.touch_current_only:
        rows = list(touch_current.cases())
    elif args.touch_permissions_only:
        rows = list(touch_permissions.cases())
    elif args.link_permissions_only:
        rows = list(link_permissions.cases())
    elif args.link_graphs_only:
        rows = list(link_graphs.cases())
    elif args.removal_only:
        rows = list(removal.cases())
    elif args.parent_graphs_only:
        rows = list(creation.parent_graph_cases())
    elif args.omitted_who_only:
        rows = list(creation.omitted_who_cases())
    elif args.link_bytes_only:
        rows = list(link_bytes.cases())
    elif args.magic_defaults_only:
        rows = list(magic_defaults.cases())
    elif args.magic_types_only:
        rows = list(magic_types.cases())
    elif args.magic_messages_only:
        rows = list(magic_messages.cases())
    elif args.magic_strings_only:
        rows = list(magic_strings.cases())
    elif args.transition_times_only:
        rows = list(transition_times.cases())
    elif args.day_rules_only:
        rows = list(day_rules.cases())
    elif args.timezone_only:
        rows = list(timezone_cases.cases())
    elif args.datetime_only:
        rows = list(datetime_cases.cases())
    elif args.reference_only:
        rows = list(reference_cases.cases())
    elif args.calendar_only:
        rows = list(calendar_cases.cases())
    elif args.magic_only:
        rows = list(magic_cases.cases())
    elif args.cwd_logical_only:
        rows = list(cwd_cases.logical_cases())
    elif args.output_only:
        rows = list(output_cases.cases())
    elif args.creation_only:
        rows = list(creation.cases())
    elif args.cwd_only:
        rows = list(cwd_cases.cases())
    elif args.path_limits_only:
        rows = list(path_limits.cases())
    elif args.recursive_only:
        rows = list(recursive.cases())
    elif args.metadata_only:
        rows = list(metadata.cases())
    elif args.decisions_only:
        rows = list(decisions.cases())
    elif args.interactive_only:
        rows = list(interactive.cases())
    elif args.isolated_only:
        rows = list(isolated.cases())
    elif args.residual_only:
        rows = list(residual.cases())
    elif args.remaining_only:
        rows = list(remaining_cases())
    elif not args.extended_only:
        rows = list(cases()) + list(terminal_cases()) + (list(audit_cases()) if args.audit else []) + rows + list(remaining_cases()) + list(residual.cases()) + list(isolated.cases()) + list(interactive.cases()) + list(decisions.cases()) + list(metadata.cases()) + list(recursive.cases()) + list(path_limits.cases()) + list(cwd_cases.cases()) + list(creation.cases()) + list(output_cases.cases()) + list(cwd_cases.logical_cases()) + list(magic_cases.cases()) + list(calendar_cases.cases()) + list(reference_cases.cases()) + list(datetime_cases.cases()) + list(timezone_cases.cases()) + list(day_rules.cases()) + list(transition_times.cases()) + list(magic_strings.cases()) + list(magic_messages.cases()) + list(magic_types.cases()) + list(magic_defaults.cases()) + list(link_bytes.cases()) + list(creation.omitted_who_cases()) + list(creation.parent_graph_cases()) + list(removal.cases()) + list(link_graphs.cases()) + list(link_permissions.cases()) + list(touch_permissions.cases()) + list(touch_current.cases()) + list(touch_objects.cases()) + list(ls_blocks.cases()) + list(ls_totals.cases()) + list(ls_identity.cases()) + list(ls_sockets.cases()) + list(ls_visibility.cases()) + list(ls_recursive.cases()) + list(ls_operands.cases()) + list(ls_names.cases()) + list(ls_output.cases()) + list(ls_utf8.cases()) + list(ls_stream.cases()) + list(ls_long.cases()) + list(ls_modes.cases()) + list(ls_dates.cases()) + list(ls_times.cases()) + list(ls_ctime.cases()) + list(ls_size.cases()) + list(ls_size_links.cases()) + list(ls_time_links.cases()) + list(ls_ctime_links.cases()) + list(ls_time_links.nanosecond_cases()) + list(ls_time_links.precedence_cases()) + list(ls_selectors.cases()) + list(ls_dangling.cases()) + list(ls_dangling.cyclic_cases()) + list(ls_link_limits.cases()) + list(ls_recursive_cycles.cases())
    records = []
    for row in rows:
        for mode in row.get('modes', ('direct', 'string', 'file', 'stdin')):
            record = run_case(args.binary.resolve(), providers, args.path, row, mode, args.fixture_root, utf8, sanitizer=args.sanitizer)
            records.append(record)
            print(record['verdict'] + ': ' + row['id'] + ' (' + mode + ')', flush=True)
            if record['verdict'] != 'PASS':
                print(json.dumps(record), flush=True)
    totals = {key: sum(r['verdict'] == key for r in records) for key in ('PASS', 'FAIL')}
    result = dict(ticket='CSH-145', predecessor='CSH-144', scope='bounded subset plus required-contract audit' if args.audit else 'bounded subset',
                  full_contracts_qualified=False, selection='ls-recursive-cycles' if args.ls_recursive_cycles_only else 'ls-link-limits' if args.ls_link_limits_only else 'ls-cyclic' if args.ls_cyclic_only else 'ls-dangling' if args.ls_dangling_only else 'ls-time-selectors' if args.ls_time_selectors_only else 'ls-sort-precedence' if args.ls_sort_precedence_only else 'ls-nanosecond-links' if args.ls_nanosecond_links_only else 'ls-ctime-links' if args.ls_ctime_links_only else 'ls-time-links' if args.ls_time_links_only else 'ls-size-links' if args.ls_size_links_only else 'ls-size' if args.ls_size_only else 'ls-ctime' if args.ls_ctime_only else 'ls-times' if args.ls_times_only else 'ls-dates' if args.ls_dates_only else 'ls-modes' if args.ls_modes_only else 'ls-long' if args.ls_long_only else 'ls-stream' if args.ls_stream_only else 'ls-utf8' if args.ls_utf8_only else 'ls-output' if args.ls_output_only else 'ls-names' if args.ls_names_only else 'ls-operands' if args.ls_operands_only else 'ls-recursive' if args.ls_recursive_only else 'ls-visibility' if args.ls_visibility_only else 'ls-sockets' if args.ls_sockets_only else 'ls-identity' if args.ls_identity_only else 'ls-totals' if args.ls_totals_only else 'ls-blocks' if args.ls_blocks_only else 'touch-objects' if args.touch_objects_only else 'touch-current' if args.touch_current_only else 'touch-permissions' if args.touch_permissions_only else 'link-permissions' if args.link_permissions_only else 'link-graphs' if args.link_graphs_only else 'removal' if args.removal_only else 'parent-graphs' if args.parent_graphs_only else 'omitted-who' if args.omitted_who_only else 'link-bytes' if args.link_bytes_only else 'magic-defaults' if args.magic_defaults_only else 'magic-types' if args.magic_types_only else 'magic-messages' if args.magic_messages_only else 'magic-strings' if args.magic_strings_only else 'transition-times' if args.transition_times_only else 'day-rules' if args.day_rules_only else 'timezone' if args.timezone_only else 'datetime' if args.datetime_only else 'reference' if args.reference_only else 'calendar' if args.calendar_only else 'magic' if args.magic_only else 'cwd-logical' if args.cwd_logical_only else 'output' if args.output_only else 'creation' if args.creation_only else 'cwd' if args.cwd_only else 'path-limits' if args.path_limits_only else 'recursive' if args.recursive_only else 'metadata' if args.metadata_only else 'decisions' if args.decisions_only else 'interactive' if args.interactive_only else 'isolated' if args.isolated_only else 'residual' if args.residual_only else 'remaining' if args.remaining_only else 'extensions' if args.extended_only else 'full declared subset', provider_audit=args.provider_audit,
                  unavailable_capabilities=[] if platform.system() == 'Linux' else ['Linux virtual-device ENOSPC'],
                  path=args.path, providers=providers, platform=platform.platform(),
                  libc=platform.libc_ver(), utf8_locale=utf8, uid=os.getuid(), gid=os.getgid(), groups=os.getgroups(),
                  filesystem=filesystem_identity(args.fixture_root),
                  limits=dict(timeout_seconds=5, output_bytes=65536, file_bytes=1048576, fault_file_bytes=512,
                              open_files=64, cpu_seconds=6, umask='077', name_max=os.pathconf(args.fixture_root, 'PC_NAME_MAX'),
                              path_max=os.pathconf(args.fixture_root, 'PC_PATH_MAX')),
                  source_identity=source_identity(), binary_sha256=sha(args.binary), totals=totals, cases=records)
    if platform.system() == 'Linux' and shutil.which('dpkg-query'):
        result['package_versions'] = subprocess.check_output(['dpkg-query', '-W', '-f=${Package} ${Version}\n'], text=True)
    if platform.system() == 'Darwin':
        result['os_build'] = subprocess.check_output(['/usr/bin/sw_vers'], text=True)
    args.record.parent.mkdir(parents=True, exist_ok=True)
    args.record.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(totals))
    return int(bool(totals['FAIL']))


if __name__ == '__main__':
    raise SystemExit(main())
