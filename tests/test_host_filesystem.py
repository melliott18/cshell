"""CSH-072 harness failure and oracle regressions, not provider conformance."""
import copy
from contextlib import nullcontext
import errno
import json
import errno
import os
import stat
from pathlib import Path
import sys
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

import pty_harness

from host_filesystem_extended import cases as extended_cases
from host_filesystem_remaining import cases as remaining_cases
from host_filesystem_residual_cases import cases as residual_cases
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
from host_contract_inventory import utility_owner
from host_filesystem import run_case, stdout_matches, stderr_matches
from host_filesystem_cases import UTILITIES, DATA, case, cases, audit_cases, terminal_cases, effect_errors


class FilesystemHarnessTests(unittest.TestCase):
    def test_link_bytes_cover_nonzero_repertoire_and_growth_boundaries(self):
        rows = list(link_bytes.cases())
        self.assertEqual(len(rows), 1088)
        self.assertEqual(len({r['id'] for r in rows}), len(rows))
        for utf8 in (False, True):
            for no_newline in (False, True):
                selected = [r for r in rows if r['utf8'] == utf8 and ('-n' in r['args']) == no_newline]
                singles = [r['byte_link'][8:-1] for r in selected if '/link-bytes-byte-' in r['id']]
                self.assertEqual(singles, [bytes([i]) for i in range(1, 256)])
                lengths = [len(r['byte_link']) for r in selected if '/link-bytes-length-' in r['id']]
                self.assertEqual(lengths, [255, 256, 257, 511, 512, 513, 1023])
                for row in selected:
                    self.assertNotIn(b'\0', row['byte_link'])
                    self.assertEqual(row['stdout'], row['byte_link'] + (b'' if no_newline else b'\n'))
                    self.assertEqual((row['stderr'], row['status']), (b'', 0))

    def test_link_bytes_require_channels_status_and_unchanged_inode_and_bytes(self):
        row = next(link_bytes.cases())
        original = copy.deepcopy(row)
        for fault in (None, 'stdout', 'stderr', 'status', 'target', 'inode', 'type', 'missing'):
            def capture(binary, invocation, cwd, *args, **kw):
                path = cwd / 'opaque'
                if fault in ('target', 'inode', 'type', 'missing'):
                    # Keep the old inode alive so reuse cannot hide replacement.
                    path.rename(cwd / 'saved-link')
                    if fault in ('target', 'inode'):
                        os.symlink(b'changed' if fault == 'target' else row['byte_link'], os.fsencode(path))
                    elif fault == 'type':
                        path.write_bytes(row['byte_link'])
                return (1 if fault == 'status' else 0,
                        dict(stdout=b'wrong' if fault == 'stdout' else row['stdout'],
                             stderr=b'diagnostic' if fault == 'stderr' else b''), [])
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.smoke.capture', side_effect=capture):
                record = run_case(Path('/bin/sh'), {'readlink': {'path': '/usr/bin/readlink'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'PASS' if fault is None else 'FAIL', record)
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])
        self.assertEqual(row, original)

    def test_link_bytes_setup_failures_prevent_exec_and_clean(self):
        from host_filesystem_residual_cases import setup as real_setup
        row = next(link_bytes.cases())
        for fault in ('readback', 'creation', 'locale'):
            def setup(directory, spec):
                real_setup(directory, spec)
                if fault == 'creation':
                    raise OSError('controlled link creation failure')
                (directory / 'opaque').unlink()
                (directory / 'opaque').symlink_to('wrong')
            spec = dict(row, utf8=fault == 'locale')
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.residual.setup', side_effect=setup), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'readlink': {'path': '/usr/bin/readlink'}},
                                  os.defpath, spec, 'direct', Path(root), None)
                capture.assert_not_called()
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'), record)
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_link_bytes_exec_failure_and_timeout_clean_all_modes(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(link_bytes.cases()))

    def test_transition_times_have_exact_offsets_and_unique_boundaries(self):
        rows = list(transition_times.cases())
        seconds = [1710045934, 1710045935, 1730612444, 1730617865,
                   1709231084, 1709231085, 1730048679, 1730052310,
                   1709159399, 1709159400, 1729991699, 1729995300]
        self.assertEqual(len(rows), 96)
        self.assertEqual(len({r['id'] for r in rows}), 96)
        expected = [s * 10**9 for s in seconds for _ in range(2)]
        self.assertEqual([r['datetime_environment']['target_ns'] for r in rows[::4]], expected)
        self.assertEqual({r['env']['TZ'] for r in rows},
                         {transition_times.WEST, transition_times.EAST, transition_times.ROLLOVER})
        self.assertEqual(sum('-t' in r['args'] for r in rows), 48)
        for offset, advance in zip(range(0, 12, 4), (2710, 1815, 1800)):
            self.assertEqual(seconds[offset+1] - seconds[offset], 1)
            self.assertEqual(seconds[offset+3] - seconds[offset+2], 2*advance + 1)
        for offset, value in enumerate(expected):
            for row, stamps in zip(rows[offset*4:offset*4+4],
                                   [(value, value), (value, 1000000000250000000),
                                    (900000000125000000, value), (value, value)]):
                effect = row['effects']['target']
                self.assertEqual((effect['atime_ns'], effect['mtime_ns']), stamps)

    def test_transition_times_channels_fields_and_contents_are_required(self):
        self.check_datetime_channels(list(transition_times.cases())[:4])

    def test_transition_times_unrepresentable_or_failed_setup_never_executes(self):
        self.check_datetime_setup(next(transition_times.cases()))

    def test_transition_times_exec_failure_and_timeout_clean_all_modes(self):
        self.check_datetime_cleanup(next(transition_times.cases()))

    def test_day_rules_expected_values_distinguish_leap_day_counting(self):
        rows = list(day_rules.cases())
        seconds = [1677635999, 1677636000, 1709208000, 1709258399,
                   1709258400, 1677635999, 1677636000, 1709171999,
                   1709172000, 1709290800, 1729987199, 1729994400,
                   1729900799, 1729908000, 1698372000, 1698372000]
        self.assertEqual(len(rows), 128)
        self.assertEqual(len({r['id'] for r in rows}), 128)
        expected = [s * 10**9 for s in seconds for _ in range(2)]
        self.assertEqual([r['datetime_environment']['target_ns'] for r in rows[::4]], expected)
        self.assertEqual({r['env']['TZ'] for r in rows}, {day_rules.JULIAN, day_rules.NUMBERED})
        self.assertEqual(sum('-t' in r['args'] for r in rows), 64)
        for offset, value in enumerate(expected):
            for row, stamps in zip(rows[offset*4:offset*4+4],
                                   [(value, value), (value, 1000000000250000000),
                                    (900000000125000000, value), (value, value)]):
                effect = row['effects']['target']
                self.assertEqual((effect['atime_ns'], effect['mtime_ns']), stamps)

    def test_day_rules_channels_fields_and_contents_are_required(self):
        self.check_datetime_channels(list(day_rules.cases())[:4])

    def test_day_rules_unrepresentable_or_failed_setup_never_executes(self):
        self.check_datetime_setup(next(day_rules.cases()))

    def test_day_rules_exec_failure_and_timeout_clean_all_modes(self):
        self.check_datetime_cleanup(next(day_rules.cases()))

    def test_timezone_expected_values_are_independent_of_local_conversion(self):
        rows = list(timezone_cases.cases())
        # Literal Epoch seconds, independently checked against UTC dates. This
        # catches daylight offset signs, southern year wrap and transition dates.
        seconds = [1705338000, 1721059200, 1710053999, 1710054000,
                   1730609999, 1730617200, 1705280400, 1721008800,
                   1728143999, 1728144000, 1712415599, 1712422800]
        expected = [s * 1000000000 for s in seconds for _ in range(2)]
        expected += [1721044800000000000, 1705320000000000000]
        self.assertEqual(len(rows), 104)
        self.assertEqual([r['datetime_environment']['target_ns'] for r in rows[::4]], expected)
        for offset, value in enumerate(expected):
            for row, stamps in zip(rows[offset*4:offset*4+4],
                                   [(value, value), (value, 1000000000250000000),
                                    (900000000125000000, value), (value, value)]):
                effect = row['effects']['target']
                self.assertEqual((effect['atime_ns'], effect['mtime_ns']), stamps)
        self.assertEqual({r['env']['TZ'] for r in rows}, {timezone_cases.NORTH, timezone_cases.SOUTH})
        self.assertEqual(sum('-t' in r['args'] for r in rows), 48)

    def test_reference_oracle_distinguishes_fields_and_aliases(self):
        rows = list(reference_cases.cases())
        self.assertEqual(len(rows), 28)
        expected = {'both': (1000000000125000000, 1100000000250000000),
                    'access': (1000000000125000000, 950000000500000000),
                    'modify': (900000000375000000, 1100000000250000000),
                    'explicit-both': (1000000000125000000, 1100000000250000000)}
        for row in rows:
            selection = next(n for n, flags in reference_cases.SELECTIONS
                             if row['args'][:len(flags)] == flags and
                             (row['args'][len(flags)] in ('-r', '-c')))
            self.assertEqual(row['reference_environment']['target_ns'], expected[selection])
        self.assertEqual(sum(r['reference_environment']['no_create'] for r in rows), 4)
        self.assertEqual({r['reference_environment']['reference'] for r in rows},
                         {'reference', 'reference-link', 'reference-chain'})

    def test_reference_oracle_rejects_wrong_fields_graphs_channels_and_contents(self):
        # Include all selections and the no-create branch. Metadata must be
        # captured before a content read through either hard-linked name.
        for row in list(reference_cases.cases())[-4:]:
            original = copy.deepcopy(row)
            for fault in (None, 'atime', 'mtime', 'reference-time', 'reference-content',
                          'target-content', 'inode', 'link', 'created', 'stdout', 'stderr', 'status'):
                def capture(binary, invocation, cwd, *args, **kw):
                    stamps = row['reference_environment']['target_ns']
                    if fault == 'inode':
                        (cwd / 'target').unlink()
                        (cwd / 'target').write_bytes(reference_cases.FILES['target'])
                    if fault in ('reference-content', 'target-content'):
                        (cwd / fault.split('-')[0]).write_bytes(b'changed')
                    os.utime(cwd / 'target', ns=(stamps[0] + (fault == 'atime'),
                                                stamps[1] + (fault == 'mtime')))
                    ref = reference_cases.REFERENCE
                    os.utime(cwd / 'reference', ns=(ref[0], ref[1] + (fault == 'reference-time')))
                    if fault == 'link':
                        (cwd / 'target-chain').unlink()
                        (cwd / 'target-chain').symlink_to('reference')
                    if fault == 'created':
                        (cwd / 'missing-target').touch()
                    return (1 if fault == 'status' else 0,
                            dict(stdout=b'wrong' if fault == 'stdout' else b'',
                                 stderr=b'wrong' if fault == 'stderr' else b''), [])
                with self.subTest(case=row['id'], fault=fault), tempfile.TemporaryDirectory() as root, \
                        patch('host_filesystem.smoke.capture', side_effect=capture):
                    record = run_case(Path('/bin/sh'), {'touch': {'path': '/usr/bin/touch'}},
                                      os.defpath, row, 'direct', Path(root), None)
                    self.assertEqual(record['verdict'], 'PASS' if fault is None else 'FAIL', record)
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(row, original)

    def test_reference_setup_failure_prevents_exec_and_cleans(self):
        row = next(reference_cases.cases())
        real_utime = os.utime
        for fault in ('link', 'timestamp', 'rounded', 'baseline'):
            def utime(path, ns):
                if fault == 'timestamp' or (fault == 'baseline' and ns == reference_cases.BASELINE):
                    raise OSError(errno.EIO, 'synthetic timestamp setup failure')
                real_utime(path, ns=(ns[0] + (fault == 'rounded'), ns[1]))
            control = patch('host_filesystem_reference.os.link', side_effect=OSError(errno.EPERM, 'link')) \
                if fault == 'link' else patch('host_filesystem_reference.utime', side_effect=utime)
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, control, \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'touch': {'path': '/usr/bin/touch'}},
                                  os.defpath, row, 'direct', Path(root), None)
                capture.assert_not_called()
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_reference_exec_failure_and_timeout_clean_all_modes(self):
        row = next(reference_cases.cases())
        for mode in ('direct', 'string', 'file', 'stdin'):
            for fault in ('exec', 'timeout'):
                with self.subTest(mode=mode, fault=fault), tempfile.TemporaryDirectory() as root:
                    root = Path(root)
                    provider, pidfile = root / 'touch', root / 'pid'
                    provider.write_text('#!/nonexistent-csh097-interpreter\n' if fault == 'exec' else
                                        '#!/bin/sh\necho $$ > "' + str(pidfile) + '"\nexec /bin/sleep 60\n')
                    provider.chmod(0o700)
                    record = run_case(Path('/bin/sh'), {'touch': {'path': str(provider)}},
                                      str(root), row, mode, root, None, timeout=1)
                    self.assertEqual(record['verdict'], 'FAIL', record)
                    self.assertTrue(record['cleanup'])
                    self.assertFalse(list(root.glob('csh-filesystem-*')))
                    if fault == 'timeout':
                        self.assertTrue(any('timeout' in e for e in record['errors']), record)
                        pid = int(pidfile.read_text())
                        deadline = time.monotonic() + 2
                        while True:
                            try:
                                os.kill(pid, 0)
                            except ProcessLookupError:
                                break
                            if time.monotonic() >= deadline:
                                self.fail('reference timeout child survived cleanup')
                            time.sleep(0.01)

    def test_calendar_oracle_has_independent_epoch_and_century_boundaries(self):
        rows = {r['id']: r for r in calendar_cases.cases()}
        self.assertEqual(len(rows), 40)
        for name, seconds in [('epoch', 0), ('year-70', 1), ('year-99', 946684799),
                              ('year-00-default-seconds', 946684800),
                              ('second-60-rollover', 946684800),
                              ('leap-day', 951868799), ('after-signed32', 2147483648),
                              ('year-68', 3124223999)]:
            row = rows['touch/calendar-' + name + '-both']
            self.assertEqual(row['calendar_environment']['target_ns'], seconds * 10**9)
        for row in rows.values():
            self.assertEqual(row['env'], {'TZ': 'UTC0'})
            self.assertNotEqual(row['calendar_environment']['target_ns'], calendar_cases.BASELINE[0])
            self.assertNotEqual(row['calendar_environment']['target_ns'], calendar_cases.BASELINE[1])

    def test_datetime_expected_values_do_not_parse_provider_inputs(self):
        rows = list(datetime_cases.cases())
        self.assertEqual(len(rows), 64)
        # Independent epoch constants catch sign, rollover and fraction scaling errors.
        expected = [946684800100000000, 946684800100000000, 946684800000000001,
                    946684800999999999, 946684800123456789, 946684800000001000,
                    946684800000000000, 946684800250000000, 946701000500000000,
                    951849900125000000, 946697400000000000, 946664100000000000,
                    946684800125000000, 946684800500000000, 946701000000000000,
                    951849900000000000]
        self.assertEqual([r['datetime_environment']['target_ns'] for r in rows[::4]], expected)
        for group, value in zip((rows[n:n+4] for n in range(0, 64, 4)), expected):
            for row, stamps in zip(group, [(value, value), (value, 1000000000250000000),
                                          (900000000125000000, value), (value, value)]):
                effect = row['effects']['target']
                self.assertEqual((effect['atime_ns'], effect['mtime_ns']), stamps)
        self.assertEqual({r['env']['TZ'] for r in rows},
                         {'UTC0', 'FST5', 'FST-5:30', 'FST3:30', 'FST-5:45'})

    def test_datetime_channels_fields_and_contents_are_required(self):
        self.check_datetime_channels(list(datetime_cases.cases())[:4])

    def test_timezone_channels_fields_and_contents_are_required(self):
        self.check_datetime_channels(list(timezone_cases.cases())[24:28])

    def check_datetime_channels(self, rows):
        for row in rows:
            original = copy.deepcopy(row)
            for fault in (None, 'atime', 'mtime', 'content', 'mode', 'inode', 'stdout', 'stderr', 'status'):
                def capture(binary, invocation, cwd, *args, **kw):
                    expected = row['effects']['target']
                    if fault == 'content':
                        (cwd / 'target').write_bytes(b'changed')
                    if fault == 'mode':
                        (cwd / 'target').chmod(0o700)
                    if fault == 'inode':
                        (cwd / 'target').rename(cwd / 'original')
                        (cwd / 'target').write_bytes(datetime_cases.CONTENT)
                    stamps = (expected['atime_ns'] + (fault == 'atime'),
                              expected['mtime_ns'] + (fault == 'mtime'))
                    os.utime(cwd / 'target', ns=stamps)
                    return (1 if fault == 'status' else 0,
                            dict(stdout=b'wrong' if fault == 'stdout' else b'',
                                 stderr=b'wrong' if fault == 'stderr' else b''), [])
                with self.subTest(case=row['id'], fault=fault), tempfile.TemporaryDirectory() as root, \
                        patch('host_filesystem.smoke.capture', side_effect=capture):
                    record = run_case(Path('/bin/sh'), {'touch': {'path': '/usr/bin/touch'}},
                                      os.defpath, row, 'direct', Path(root), None)
                    self.assertEqual(record['verdict'], 'PASS' if fault is None else 'FAIL', record)
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])
            self.assertEqual(row, original)

    def test_datetime_unrepresentable_or_failed_setup_never_executes(self):
        self.check_datetime_setup(next(datetime_cases.cases()))

    def test_timezone_unrepresentable_or_failed_setup_never_executes(self):
        self.check_datetime_setup(next(timezone_cases.cases()))

    def check_datetime_setup(self, row):
        real_utime = os.utime
        for failure in ('error', 'rounded', 'baseline'):
            def utime(path, *, ns):
                if failure == 'error' or (failure == 'baseline' and ns == datetime_cases.BASELINE):
                    raise OSError(errno.EIO, 'synthetic timestamp setup error')
                actual = (ns[0] + 1000000000, ns[1]) if failure == 'rounded' else ns
                real_utime(path, ns=actual)
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem_datetime.utime', side_effect=utime), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'touch': {'path': '/usr/bin/touch'}},
                                  os.defpath, row, 'direct', Path(root), None)
                capture.assert_not_called()
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_datetime_exec_failure_and_timeout_clean_all_modes(self):
        self.check_datetime_cleanup(next(datetime_cases.cases()))

    def test_timezone_exec_failure_and_timeout_clean_all_modes(self):
        self.check_datetime_cleanup(next(timezone_cases.cases()))

    def check_datetime_cleanup(self, row):
        for mode in ('direct', 'string', 'file', 'stdin'):
            for fault in ('exec', 'timeout'):
                with self.subTest(mode=mode, fault=fault), tempfile.TemporaryDirectory() as root:
                    root = Path(root)
                    provider, pidfile = root / 'touch', root / 'pid'
                    provider.write_text('#!/nonexistent-csh098-interpreter\n' if fault == 'exec' else
                                        '#!/bin/sh\necho $$ > "' + str(pidfile) + '"\nexec /bin/sleep 60\n')
                    provider.chmod(0o700)
                    record = run_case(Path('/bin/sh'), {'touch': {'path': str(provider)}},
                                      str(root), row, mode, root, None, timeout=1)
                    self.assertEqual(record['verdict'], 'FAIL', record)
                    self.assertTrue(record['cleanup'])
                    self.assertFalse(list(root.glob('csh-filesystem-*')))
                    if fault == 'timeout':
                        self.assertTrue(any('timeout' in e for e in record['errors']), record)
                        pid = int(pidfile.read_text())
                        deadline = time.monotonic() + 2
                        while True:
                            try:
                                os.kill(pid, 0)
                            except ProcessLookupError:
                                break
                            if time.monotonic() >= deadline:
                                self.fail('datetime timeout child survived cleanup')
                            time.sleep(0.01)

    def test_calendar_channels_fields_and_contents_are_required(self):
        rows = list(calendar_cases.cases())[:4]
        for row in rows:
            original = copy.deepcopy(row)
            for fault in (None, 'atime', 'mtime', 'content', 'stdout', 'stderr', 'status'):
                def capture(binary, invocation, cwd, *args, **kw):
                    expected = row['effects']['target']
                    if fault == 'content':
                        (cwd / 'target').write_bytes(b'changed')
                    stamps = (expected['atime_ns'] + (fault == 'atime'),
                              expected['mtime_ns'] + (fault == 'mtime'))
                    os.utime(cwd / 'target', ns=stamps)
                    return (1 if fault == 'status' else 0,
                            dict(stdout=b'wrong' if fault == 'stdout' else b'',
                                 stderr=b'wrong' if fault == 'stderr' else b''), [])
                with self.subTest(case=row['id'], fault=fault), tempfile.TemporaryDirectory() as root, \
                        patch('host_filesystem.smoke.capture', side_effect=capture):
                    record = run_case(Path('/bin/sh'), {'touch': {'path': '/usr/bin/touch'}},
                                      os.defpath, row, 'direct', Path(root), None)
                    self.assertEqual(record['verdict'], 'PASS' if fault is None else 'FAIL', record)
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])
            self.assertEqual(row, original)

    def test_calendar_unrepresentable_or_failed_setup_never_executes(self):
        row = next(calendar_cases.cases())
        real_utime = os.utime
        for failure in ('error', 'rounded', 'baseline'):
            def utime(path, *, ns):
                if failure == 'error' or (failure == 'baseline' and ns == calendar_cases.BASELINE):
                    raise OSError(errno.EIO, 'synthetic timestamp setup error')
                actual = (ns[0] + 1000000000, ns[1]) if failure == 'rounded' else ns
                real_utime(path, ns=actual)
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem_calendar.utime', side_effect=utime), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'touch': {'path': '/usr/bin/touch'}},
                                  os.defpath, row, 'direct', Path(root), None)
                capture.assert_not_called()
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_calendar_exec_failure_and_timeout_clean_all_modes(self):
        row = next(calendar_cases.cases())
        for mode in ('direct', 'string', 'file', 'stdin'):
            for fault in ('exec', 'timeout'):
                with self.subTest(mode=mode, fault=fault), tempfile.TemporaryDirectory() as root:
                    root = Path(root)
                    provider, pidfile = root / 'touch', root / 'pid'
                    provider.write_text('#!/nonexistent-csh096-interpreter\n' if fault == 'exec' else
                                        '#!/bin/sh\necho $$ > "' + str(pidfile) + '"\nexec /bin/sleep 60\n')
                    provider.chmod(0o700)
                    record = run_case(Path('/bin/sh'), {'touch': {'path': str(provider)}},
                                      str(root), row, mode, root, None, timeout=1)
                    self.assertEqual(record['verdict'], 'FAIL', record)
                    self.assertTrue(record['cleanup'])
                    self.assertFalse(list(root.glob('csh-filesystem-*')))
                    if fault == 'timeout':
                        self.assertTrue(any('timeout' in e for e in record['errors']), record)
                        pid = int(pidfile.read_text())
                        deadline = time.monotonic() + 2
                        while True:
                            try:
                                os.kill(pid, 0)
                            except ProcessLookupError:
                                break
                            if time.monotonic() >= deadline:
                                self.fail('calendar timeout child survived cleanup')
                            time.sleep(0.01)

    def test_magic_defaults_independent_widths_predicates_and_truncations(self):
        import ctypes
        rows = list(magic_defaults.cases())
        widths = {kind: ctypes.sizeof(ctype) for kind, ctype, _ in magic_defaults.TYPES}
        self.assertEqual(len(rows), sum(2 * (16 + (2 if kind == 'u' else 0) +
                                          2 * (width + 1) + 2)
                                        for kind, width in widths.items()))
        self.assertEqual(len({r['id'] for r in rows}), len(rows))
        for row in rows:
            facts = row['magic_environment']
            kind = facts['kind'].split('&')[0]
            self.assertEqual(facts['bytes'], widths[kind])
            payload = row['files']['sample'][facts['offset']:]
            if 'value' in facts:
                value = int.from_bytes(payload[:widths[kind]], sys.byteorder,
                                       signed=facts['signed'])
                self.assertEqual(value, facts['value'])
                self.assertEqual(len(payload), widths[kind] + facts.get('trailing', 0))
                if '&' in facts['kind']:
                    value &= 127
                op, raw = facts['predicate'][0], facts['predicate'][1:]
                constant = int(raw, 16 if raw.startswith('0x') else
                               8 if raw.startswith('0') and len(raw) > 1 else 10)
                expected = {'=': value == constant, '<': value < constant,
                            '>': value > constant, '&': value & constant == constant,
                            '^': value & constant != constant}[op]
            else:
                expected = len(payload) >= widths[kind]
            self.assertEqual(facts['matches'], expected, row['id'])
        for kind, width in widths.items():
            for placement in ('top', 'continuation'):
                for predicate in ('x', '=0'):
                    self.assertEqual({r['magic_environment']['available'] for r in rows
                                      if r['magic_environment']['kind'] == kind
                                      and r['magic_environment']['placement'] == placement
                                      and r['magic_environment']['predicate'] == predicate
                                      and 'available' in r['magic_environment']},
                                     set(range(width + 1)))

    def test_magic_defaults_channels_status_and_immutable_inputs_are_required(self):
        self.check_magic_channels_status_and_immutable_inputs_are_required(next(magic_defaults.cases()))

    def test_magic_defaults_setup_failure_prevents_execution_and_cleans(self):
        self.check_magic_setup_failure_prevents_execution_and_cleans(next(magic_defaults.cases()))

    def test_magic_defaults_exec_failure_and_timeout_clean_all_modes(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(magic_defaults.cases()))

    def test_magic_types_independent_predicates_and_native_widths(self):
        import ctypes
        rows = list(magic_types.cases())
        self.assertEqual(len(rows), 360)
        self.assertEqual(len({r['id'] for r in rows}), len(rows))
        widths = {letter: ctypes.sizeof(ctype) for letter, ctype in magic_types.TYPES}
        for row in rows:
            facts = row['magic_environment']
            payload = row['files']['sample'][facts['offset']:]
            self.assertEqual(facts['bytes'], widths[facts['c_type']])
            if 'value' in facts:
                value = int.from_bytes(payload, sys.byteorder, signed=facts['signed'])
                self.assertEqual(value, facts['value'])
                if '&' in facts['kind']:
                    # Both authored mask spellings denote 127.
                    value &= 127
                op, raw = facts['predicate'][0], facts['predicate'][1:]
                constant = int(raw, 16 if raw.startswith('0x') else
                               8 if raw.startswith('0') and len(raw) > 1 else 10)
                expected = {'=': value == constant, '<': value < constant,
                            '>': value > constant, '&': value & constant == constant,
                            '^': value & constant != constant}[op]
            else:
                expected = len(payload) == facts['bytes']
            self.assertEqual(facts['matches'], expected, row['id'])
        # High unsigned values must distinguish unsigned from signed comparison.
        high = next(r for r in rows if r['id'] == 'file/magic-types-unsigned-L-native-maximum-yes')
        self.assertEqual(high['files']['sample'][6:], b'\xff' * widths['L'])

    def test_magic_types_channels_status_and_immutable_inputs_are_required(self):
        self.check_magic_channels_status_and_immutable_inputs_are_required(next(magic_types.cases()))

    def test_magic_types_setup_failure_prevents_execution_and_cleans(self):
        self.check_magic_setup_failure_prevents_execution_and_cleans(next(magic_types.cases()))

    def test_magic_types_exec_failure_and_timeout_clean_all_modes(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(magic_types.cases()))

    def test_magic_messages_literal_oracles_and_native_arguments(self):
        rows = list(magic_messages.cases())
        self.assertEqual(len(rows), 108)
        self.assertEqual(len({r['id'] for r in rows}), 108)
        for row in rows:
            facts = row['magic_environment']
            data = row['files']['sample'][facts['offset']:]
            if 'value' in facts:
                self.assertEqual(int.from_bytes(data, sys.byteorder, signed=True), facts['value'])
                self.assertEqual(len(data), facts['bytes'])
            else:
                self.assertEqual(data, b'AlphaTRAILING')
                self.assertEqual(facts['matched_hex'], b'Alpha'.hex())
            prefix = b'fixture ' if facts['placement'] == 'continuation' else b''
            self.assertEqual(row['stdout'], b'sample: ' + prefix + b'[' +
                             bytes.fromhex(facts['rendered_hex']) + b']\n')
        # Distinguish widths, precision, signs, case, prefixes and literal %.
        expected = {r['id']: r['stdout'] for r in rows}
        self.assertEqual(expected['file/magic-messages-short-width-precision-top'], b'sample: [   -0007]\n')
        self.assertEqual(expected['file/magic-messages-byte-hex-zero-pad-top'], b'sample: [0x00002a]\n')
        self.assertEqual(expected['file/magic-messages-string-percent-top'], b'sample: [%:Alpha:%]\n')

    def test_magic_messages_channels_status_and_immutable_inputs_are_required(self):
        self.check_magic_channels_status_and_immutable_inputs_are_required(next(magic_messages.cases()))

    def test_magic_messages_setup_failure_prevents_execution_and_cleans(self):
        self.check_magic_setup_failure_prevents_execution_and_cleans(next(magic_messages.cases()))

    def test_magic_messages_exec_failure_and_timeout_clean_all_modes(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(magic_messages.cases()))

    def test_magic_strings_authored_bytes_offsets_and_eof(self):
        rows = list(magic_strings.cases())
        self.assertEqual(len(rows), 91)
        self.assertEqual(len({r['id'] for r in rows}), 91)
        exact = {r['id'].removeprefix('file/magic-strings-').removesuffix('-exact'):
                 r['files']['sample'][16:] for r in rows if r['id'].endswith('-exact')}
        for name, byte in [('alert', 7), ('backspace', 8), ('formfeed', 12),
                           ('newline', 10), ('return', 13), ('tab', 9),
                           ('vertical-tab', 11), ('octal-nul', 0), ('octal-high', 255)]:
            self.assertEqual(exact[name], b'A' + bytes([byte]) + b'B')
        self.assertEqual(exact['octal-three'], b'AA2')
        self.assertEqual(exact['octal-one'], b'A\x07Z')
        self.assertEqual(exact['octal-two'], b'A\x0aZ')
        self.assertEqual(exact['space'], b'left right')
        self.assertEqual(exact['backslash'], b'left\\right')
        for name in ('decimal', 'octal', 'hex', 'hex-upper'):
            self.assertEqual(exact['offset-' + name], b'AB')
        for row in rows:
            facts = row['magic_environment']
            decoded = bytes.fromhex(facts['decoded_hex'])
            observed = row['files']['sample'][16:16+len(decoded)]
            self.assertEqual(observed == decoded, facts['matches'])
            self.assertEqual(row['stdout'], b'sample: fixture' +
                             (b' matched' if facts['matches'] else b'') + b'\n')
            self.assertEqual(row['stderr'], b'')
            self.assertEqual(row['status'], 0)
        self.assertEqual(sum(r['magic_environment']['matches'] for r in rows), 34)

    def test_magic_numeric_samples_use_native_signed_values(self):
        rows = list(magic_cases.cases())
        self.assertEqual(len(rows), 46)
        for row in rows:
            facts = row['magic_environment']
            sample = row['files']['sample'][5:]
            if 'value' in facts:
                self.assertEqual(int.from_bytes(sample, sys.byteorder, signed=True), facts['value'])
                self.assertEqual(len(sample), facts['bytes'])
            if 'complete' in facts:
                self.assertEqual(len(sample), facts['bytes'] - (not facts['complete']))
        # Distinct boundary witnesses must not collapse to the same bytes.
        for kind in ('byte', 'short'):
            minimum = next(r for r in rows if r['id'] == 'file/magic-' + kind + '-minimum-yes')
            maximum = next(r for r in rows if r['id'] == 'file/magic-' + kind + '-maximum-yes')
            self.assertNotEqual(minimum['files']['sample'], maximum['files']['sample'])

    def test_magic_channels_status_and_immutable_inputs_are_required(self):
        self.check_magic_channels_status_and_immutable_inputs_are_required(next(magic_cases.cases()))

    def test_magic_strings_channels_status_and_immutable_inputs_are_required(self):
        self.check_magic_channels_status_and_immutable_inputs_are_required(next(magic_strings.cases()))

    def check_magic_channels_status_and_immutable_inputs_are_required(self, row):
        original = copy.deepcopy(row)
        for fault in (None, 'stdout', 'stderr', 'status', 'sample', 'magic'):
            def capture(binary, invocation, cwd, *args, **kw):
                if fault in ('sample', 'magic'):
                    (cwd / fault).write_bytes(b'changed')
                return (1 if fault == 'status' else 0,
                        dict(stdout=b'wrong' if fault == 'stdout' else row['stdout'],
                             stderr=b'diagnostic' if fault == 'stderr' else b''), [])
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.smoke.capture', side_effect=capture):
                record = run_case(Path('/bin/sh'), {'file': {'path': '/usr/bin/file'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'PASS' if fault is None else 'FAIL', record)
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])
        self.assertEqual(row, original)

    def test_magic_setup_failure_prevents_execution_and_cleans(self):
        self.check_magic_setup_failure_prevents_execution_and_cleans(next(magic_cases.cases()))

    def test_magic_strings_setup_failure_prevents_execution_and_cleans(self):
        self.check_magic_setup_failure_prevents_execution_and_cleans(next(magic_strings.cases()))

    def check_magic_setup_failure_prevents_execution_and_cleans(self, row):
        from host_filesystem_cases import setup
        def corrupt(directory, spec):
            cwd = setup(directory, spec)
            (directory / 'sample').write_bytes(b'wrong')
            return cwd
        with tempfile.TemporaryDirectory() as root, \
                patch('host_filesystem.setup', side_effect=corrupt), \
                patch('host_filesystem.smoke.capture') as capture:
            record = run_case(Path('/bin/sh'), {'file': {'path': '/usr/bin/file'}},
                              os.defpath, row, 'direct', Path(root), None)
            capture.assert_not_called()
            self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
            self.assertIn('readback mismatch', record['error'])
            self.assertTrue(record['cleanup'])
            self.assertEqual(list(Path(root).iterdir()), [])

    def test_magic_exec_failure_and_timeout_clean_all_modes(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(magic_cases.cases()))

    def test_magic_strings_exec_failure_and_timeout_clean_all_modes(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(magic_strings.cases()))

    def check_fixture_exec_failure_and_timeout_clean_all_modes(self, row, utf8=None):
        for mode in ('direct', 'string', 'file', 'stdin'):
            for fault in ('exec', 'timeout'):
                with self.subTest(mode=mode, fault=fault), tempfile.TemporaryDirectory() as root:
                    root = Path(root)
                    provider = root / row['utility']
                    pidfile = root / 'pid'
                    provider.write_text('#!/nonexistent-csh095-interpreter\n' if fault == 'exec' else
                                        '#!/bin/sh\necho $$ > "' + str(pidfile) + '"\nexec /bin/sleep 60\n')
                    provider.chmod(0o700)
                    # A missing interpreter can make shells continue PATH search.
                    # Exclude the real utility from this failure fixture.
                    record = run_case(Path('/bin/sh'), {row['utility']: {'path': str(provider)}},
                                      str(root), row, mode, root, utf8, timeout=1)
                    self.assertEqual(record['verdict'], 'FAIL', record)
                    self.assertTrue(record['cleanup'])
                    if fault == 'timeout':
                        self.assertTrue(any('timeout' in e for e in record['errors']), record)
                        pidfile.chmod(0o600)  # Child may deliberately inherit umask 777.
                        pid = int(pidfile.read_text())
                        deadline = time.monotonic() + 2
                        while True:
                            try:
                                os.kill(pid, 0)
                            except ProcessLookupError:
                                break
                            self.assertLess(time.monotonic(), deadline, 'provider was not reaped')
                            time.sleep(.02)
                        pidfile.unlink()
                    self.assertEqual(list(root.iterdir()), [provider])

    def test_logical_cwd_cases_preserve_spec_and_inherited_environment(self):
        rows = list(cwd_cases.logical_cases())
        self.assertEqual(len(rows), 12)
        for row in rows:
            original = copy.deepcopy(row)
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root:
                    record = run_case(Path('/bin/sh'), {'pwd': {'path': '/bin/pwd'}},
                                      os.defpath, row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'PASS', record)
                    marker = record['cwd_environment']
                    self.assertEqual(marker['pwd'], marker['pwd_after'])
                    self.assertNotEqual(marker['pwd_identity'], marker['after'])
                    self.assertEqual(marker['pwd'], None if mode == 'direct' else str(Path(record['fixture']).resolve()))
                    self.assertEqual(row, original)
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])

    def test_logical_cwd_rejects_corrupt_environment_and_error_results(self):
        from smoke import capture as real_capture
        faults = ('missing-marker', 'missing-pwd', 'pwd', 'pwd_after', 'pwd_identity',
                  'logical_fallback', 'getcwd_errno', 'status', 'stdout', 'stderr', 'effect')
        for fault in faults:
            def capture(binary, invocation, cwd, *args, **kw):
                status, output, errors = real_capture(binary, invocation, cwd, *args, **kw)
                path = cwd / cwd_cases.MARKER
                marker = json.loads(path.read_text())
                if fault == 'missing-marker':
                    path.unlink()
                elif fault == 'effect':
                    (cwd / 'cwd-parent').mkdir()
                elif fault in ('stdout', 'stderr'):
                    output[fault] = b'unexpected\n' if fault == 'stdout' else b''
                elif fault == 'status':
                    status = 0
                else:
                    if fault == 'missing-pwd':
                        del marker['pwd']
                    else:
                        marker[fault] = (False if fault == 'getcwd_errno' else
                                         marker['after'] if fault == 'pwd_identity' else 'corrupt')
                    path.write_text(json.dumps(marker))
                return status, output, errors
            row = next(r for r in cwd_cases.logical_cases() if r['cwd_action'] == 'delete-parent')
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.smoke.capture', side_effect=capture):
                record = run_case(Path('/bin/sh'), {'pwd': {'path': '/bin/pwd'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL', record)
                self.assertTrue(record['cleanup'])

    def test_logical_cwd_setup_and_exec_errors_cannot_pass(self):
        for mode in ('direct', 'string', 'file', 'stdin'):
            for fault in ('setup', 'exec'):
                with self.subTest(mode=mode, fault=fault), tempfile.TemporaryDirectory() as root:
                    root = Path(root)
                    provider = root / 'pwd'
                    provider.write_text('#!/nonexistent-csh094-interpreter\n')
                    provider.chmod(0o700)
                    row = next(r for r in cwd_cases.logical_cases() if r['cwd_action'] == 'delete-parent')
                    with patch('host_filesystem_cwd.setup') if fault == 'setup' else nullcontext():
                        record = run_case(Path('/bin/sh'), {'pwd': {'path': str(provider)}},
                                          os.defpath, row, mode, root, None)
                    self.assertEqual(record['verdict'], 'FAIL', record)
                    self.assertEqual(record['cwd_environment']['phase'], fault + '-failure')
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(root.iterdir()), [provider])

    def test_logical_cwd_helper_rejects_a_valid_or_foreign_pwd_before_mutation(self):
        import subprocess
        helper = str(Path(__file__).with_name('host_filesystem_cwd_exec.py').resolve())
        for value in ('cwd-parent/cwd-leaf', 'other'):
            with self.subTest(value=value), tempfile.TemporaryDirectory() as root:
                root = Path(root).resolve()
                leaf = root / 'cwd-parent/cwd-leaf'
                leaf.mkdir(parents=True)
                # Deliberately corrupt the inherited input to test the harness;
                # this is never a utility qualification assertion.
                result = subprocess.run([sys.executable, '-S', helper, '--logical-fallback',
                                         'rename-leaf', '/bin/true'], cwd=root,
                                        env={'PWD': str(root / value)}, capture_output=True, timeout=5)
                self.assertEqual(result.returncode, 125)
                marker = json.loads((root / cwd_cases.MARKER).read_text())
                self.assertEqual(marker['phase'], 'setup-failure')
                self.assertTrue(leaf.is_dir())
                self.assertFalse((root / 'cwd-renamed').exists())

    def test_logical_cwd_timeout_reaps_provider_and_cleans_all_modes(self):
        for mode in ('direct', 'string', 'file', 'stdin'):
            for action in ('rename-parent', 'delete-parent'):
                with self.subTest(mode=mode, action=action), tempfile.TemporaryDirectory() as root:
                    root = Path(root)
                    provider = root / 'pwd'
                    provider.write_text('#!/bin/sh\nexec /bin/sleep 60\n')
                    provider.chmod(0o700)
                    row = next(r for r in cwd_cases.logical_cases() if r['cwd_action'] == action)
                    record = run_case(Path('/bin/sh'), {'pwd': {'path': str(provider)}},
                                      os.defpath, row, mode, root, None, timeout=1)
                    self.assertEqual(record['verdict'], 'FAIL')
                    self.assertTrue(any('timeout' in e for e in record['errors']), record)
                    self.assertTrue(record['cleanup'])
                    pid = record['cwd_environment']['pid']
                    deadline = time.monotonic() + 2
                    while True:
                        try:
                            os.kill(pid, 0)
                        except ProcessLookupError:
                            break
                        self.assertLess(time.monotonic(), deadline, 'timed-out provider was not reaped')
                        time.sleep(.02)
                    self.assertEqual(list(root.iterdir()), [provider])

    def test_output_cases_and_immutable_spec(self):
        import shutil
        self.assertEqual(len(list(output_cases.cases('Darwin'))), 8)
        self.assertEqual(len(list(output_cases.cases('Linux'))), 14)
        for row in output_cases.cases():
            original = copy.deepcopy(row)
            provider = shutil.which(row['utility'], path=os.defpath)
            with self.subTest(case=row['id']), tempfile.TemporaryDirectory() as root:
                record = run_case(Path('/bin/sh'), {row['utility']: {'path': provider}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'PASS', record)
                self.assertTrue(record['cleanup'])
                self.assertEqual(row, original)
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_output_marker_channels_status_and_effect_corruption(self):
        from smoke import capture as real_capture
        row = next(output_cases.cases())
        for fault in ('missing', 'malformed', 'list', 'phase', 'provider', 'action',
                      'errno', 'pid', 'stdout', 'stderr', 'status', 'effect'):
            def capture(binary, invocation, cwd, *args, **kw):
                status, output, errors = real_capture(binary, invocation, cwd, *args, **kw)
                marker = cwd / '.io-fault.json'
                if fault == 'missing':
                    marker.unlink()
                elif fault in ('malformed', 'list'):
                    marker.write_text('{' if fault == 'malformed' else '[]')
                elif fault == 'effect':
                    (cwd / 'data').write_bytes(b'changed')
                elif fault in ('stdout', 'stderr'):
                    output[fault] = b'corrupt' if fault == 'stdout' else b''
                elif fault == 'status':
                    status = 0
                else:
                    data = json.loads(marker.read_text())
                    data[fault] = 'corrupt'
                    marker.write_text(json.dumps(data))
                return status, output, errors
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.smoke.capture', side_effect=capture):
                record = run_case(Path('/bin/sh'), {'pwd': {'path': '/bin/pwd'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL', record)
                self.assertTrue(record['cleanup'], record)

    def test_output_exec_failure_and_missing_setup_do_not_pass(self):
        row = next(output_cases.cases())
        for mode in ('direct', 'string', 'file', 'stdin'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root:
                provider = Path(root) / 'pwd'
                provider.write_text('#!/nonexistent-csh093-interpreter\n')
                provider.chmod(0o700)
                record = run_case(Path('/bin/sh'), {'pwd': {'path': str(provider)}},
                                  os.defpath, row, mode, Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL', record)
                self.assertEqual(record['kernel_fault']['phase'], 'exec-failure')
                self.assertTrue(record['cleanup'])
            with tempfile.TemporaryDirectory() as root, patch('host_filesystem.smoke.capture',
                    return_value=(125, {'stdout': b'', 'stderr': b'setup failed'}, [])):
                record = run_case(Path('/bin/sh'), {'pwd': {'path': '/bin/pwd'}},
                                  os.defpath, row, mode, Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL', record)
                self.assertTrue(record['cleanup'])

    def test_output_wrong_kernel_probe_and_device_marker(self):
        import subprocess
        from host_filesystem_fault import marker_matches
        helper = str(Path(__file__).with_name('host_filesystem_fault.py').resolve())
        # A successful write probe must abort before exec, even with the right action.
        script = ('import os,runpy,sys; os.write=lambda *args: 1; '
                  'sys.argv=[sys.argv[1],"broken-pipe","/bin/pwd","-P"]; '
                  'runpy.run_path(sys.argv[0],run_name="__main__")')
        with tempfile.TemporaryDirectory() as root:
            result = subprocess.run([sys.executable, '-c', script, helper], cwd=root,
                                    capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 125)
            marker = json.loads((Path(root) / '.io-fault.json').read_text())
            self.assertEqual(marker['phase'], 'setup-failure')
            self.assertFalse(marker_matches(marker, 'broken-pipe', '/bin/pwd', errno.EPIPE))
        marker = dict(phase='armed', action='enospc', provider='/bin/pwd',
                      errno=errno.ENOSPC, pid=123, device=dict(path='/dev/full', major=1, minor=7))
        self.assertTrue(marker_matches(marker, 'enospc', '/bin/pwd', errno.ENOSPC))
        for key, value in [('device', {}), ('pid', True), ('pid', 0), ('errno', str(errno.ENOSPC))]:
            corrupted = dict(marker, **{key: value})
            self.assertFalse(marker_matches(corrupted, 'enospc', '/bin/pwd', errno.ENOSPC))

    def test_output_timeout_reaps_provider_and_cleans_fixture(self):
        for mode in ('direct', 'string', 'file', 'stdin'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root:
                root = Path(root)
                provider = root / 'pwd'
                provider.write_text('#!/bin/sh\nexec /bin/sleep 60\n')
                provider.chmod(0o700)
                record = run_case(Path('/bin/sh'), {'pwd': {'path': str(provider)}},
                                  os.defpath, next(output_cases.cases()), mode, root, None, timeout=1)
                self.assertEqual(record['verdict'], 'FAIL')
                self.assertTrue(any('timeout' in e for e in record['errors']), record)
                self.assertTrue(record['cleanup'])
                pid = record['kernel_fault']['pid']
                deadline = time.monotonic() + 2
                while True:
                    try:
                        os.kill(pid, 0)
                    except ProcessLookupError:
                        break
                    self.assertLess(time.monotonic(), deadline, 'timed-out provider was not reaped')
                    time.sleep(.02)
                self.assertEqual(list(root.iterdir()), [provider])

    def test_ls_output_matrix_and_all_modes(self):
        self.assertEqual(len(list(ls_output.cases('Darwin'))), 16)
        self.assertEqual(len(list(ls_output.cases('Linux'))), 24)
        rows = list(ls_output.cases())
        self.assertEqual(len({r['id'] for r in rows}), len(rows))
        for row in rows:
            original = copy.deepcopy(row)
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root:
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                      os.defpath, row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'PASS', record)
                    self.assertEqual(record['ls_output_environment']['before'], record['ls_output_observed'])
                    self.assertEqual(record['kernel_fault']['phase'], 'armed')
                    self.assertEqual(record['kernel_fault']['provider'], '/bin/ls')
                    self.assertEqual(record['kernel_fault']['errno'], {
                        'closed-output': errno.EBADF, 'broken-pipe': errno.EPIPE,
                        'enospc': errno.ENOSPC}[row['io_action']])
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])
            self.assertEqual(row, original)

    def test_ls_output_rejects_corrupt_results_markers_and_mutations(self):
        from smoke import capture as real_capture
        row = next(ls_output.cases())
        for fault in ('missing-marker', 'phase', 'provider', 'action', 'errno', 'pid',
                      'stdout', 'stderr', 'status', 'bytes', 'mode', 'link', 'entries'):
            def capture(binary, invocation, cwd, *args, **kwargs):
                status, output, errors = real_capture(binary, invocation, cwd, *args, **kwargs)
                marker = cwd / '.io-fault.json'
                if fault == 'missing-marker':
                    marker.unlink()
                elif fault in ('phase', 'provider', 'action', 'errno', 'pid'):
                    data = json.loads(marker.read_text())
                    data[fault] = 'corrupt'
                    marker.write_text(json.dumps(data))
                elif fault in ('stdout', 'stderr'):
                    output[fault] = b'wrong' if fault == 'stdout' else b''
                elif fault == 'status':
                    status = 0
                elif fault == 'bytes':
                    (cwd / 'blocks/directory/leaf').write_bytes(b'changed')
                elif fault == 'mode':
                    (cwd / 'blocks/regular').chmod(0o700)
                elif fault == 'link':
                    (cwd / 'blocks/symbol').unlink()
                    (cwd / 'blocks/symbol').symlink_to('empty')
                else:
                    (cwd / 'blocks/extra').touch()
                return status, output, errors
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.smoke.capture', side_effect=capture):
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL', record)
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_output_exec_failure_and_timeout_cleanup(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(ls_output.cases()))
        for row in list(ls_output.cases())[:len(list(ls_output.cases())) // 8]:
            with self.subTest(action=row['io_action']), tempfile.TemporaryDirectory() as root:
                provider = Path(root) / 'ls'
                provider.write_text('#!/nonexistent-csh123-interpreter\n')
                provider.chmod(0o700)
                record = run_case(Path('/bin/sh'), {'ls': {'path': str(provider)}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL', record)
                self.assertEqual(record['kernel_fault']['phase'], 'exec-failure')
                self.assertTrue(record['cleanup'])

    def test_ls_output_partial_setup_failure_before_exec(self):
        real_symlink = os.symlink
        def fail_late(target, link, *args, **kwargs):
            link = Path(link)
            if link.name == 'symbol' and link.parent.name == 'blocks':
                self.assertTrue((link.parent / 'directory/leaf').is_file())
                self.assertTrue(stat.S_ISFIFO((link.parent / 'fifo').lstat().st_mode))
                raise OSError('injected CSH-123 final-link setup failure')
            return real_symlink(target, link, *args, **kwargs)
        for mode in ('direct', 'string', 'file', 'stdin'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root, \
                    patch('os.symlink', side_effect=fail_late), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, next(ls_output.cases()), mode, Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                self.assertEqual(record['error'], 'injected CSH-123 final-link setup failure')
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_ctime_links_matrix_and_oracle(self):
        rows = list(ls_ctime_links.cases())
        self.assertEqual(len(rows), 36)
        self.assertEqual(len({r['id'] for r in rows}), 36)
        for row in rows:
            with self.subTest(case=row['id']), tempfile.TemporaryDirectory() as root:
                env = ls_ctime_links.setup(Path(root), row)
                spec = row['ls_ctime_links']
                follow = spec['follow'] == 'L' or (spec['follow'] == 'H' and spec['graph'] == 'operands')
                names = (['bravo', 'charlie', 'alpha', 'delta'] if follow else
                         ['alpha', 'bravo', 'delta', 'charlie'])
                if spec['reverse']:
                    names.reverse()
                prefix = 'time-links/links/' if spec['graph'] == 'operands' else ''
                lines = []
                total = 0
                for name in names:
                    target = {'alpha': 'a', 'bravo': 'bbbbbbb', 'charlie': 'ccc', 'delta': 'a'}[name]
                    key = 'targets/' + target if follow else 'links/' + name
                    info = env['before'][key]
                    total += info['blocks']
                    if spec['form'] == '1':
                        lines.append((prefix + name + '\n').encode())
                    else:
                        owner = str(info['uid']) if spec['form'] == 'n' else env['owners'][key]
                        group = str(info['gid']) if spec['form'] == 'n' else env['groups'][key]
                        size = ({'a': 19, 'bbbbbbb': 3, 'ccc': 7} if follow else
                                {'a': 12, 'bbbbbbb': 18, 'ccc': 14})[target]
                        mode = '-rw-r-----' if follow else stat.filemode(info['mode'])
                        suffix = '' if follow else ' -> ../targets/' + target
                        from datetime import datetime, timezone
                        clock = datetime.fromtimestamp(env['ctimes'][key] // 10**9, timezone.utc)
                        month = ('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split())[clock.month - 1]
                        date = f'{month} {clock.day} {clock.hour:02}:{clock.minute:02}'
                        lines.append(f'{mode} 1 {owner} {group} {size} {date} {prefix}{name}{suffix}\n'.encode())
                heading = (f'total {(total + 1) // 2}\n'.encode()
                           if spec['graph'] == 'directory' and spec['form'] != '1' else b'')
                good = heading + b''.join(lines)
                self.assertTrue(ls_ctime_links.output_matches(env, good), row['id'])
                for bad in (heading + b''.join(reversed(lines)), good[:-1], good + lines[0],
                            good.replace(b'alpha', b'wrong')):
                    self.assertFalse(ls_ctime_links.output_matches(env, bad))
                if spec['form'] != '1':
                    for bad in (good.replace(b':', b';'), good.replace(b' 1 ', b' 9 ')):
                        self.assertFalse(ls_ctime_links.output_matches(env, bad))
                    if heading:
                        self.assertFalse(ls_ctime_links.output_matches(env, b'total 99999\n' + b''.join(lines)))
                    if not follow:
                        self.assertFalse(ls_ctime_links.output_matches(env, good.replace(b' -> ', b' => ')))
                self.assertEqual(ls_ctime_links.verify(Path(root), env)[0], [])

    def test_ls_ctime_links_run_case_all_modes(self):
        # Harness integration preserves Apple's strict -H failures. The selected
        # GNU provider must pass every case in the separately recorded profile.
        for row in ls_ctime_links.cases():
            original = copy.deepcopy(row)
            spec = row['ls_ctime_links']
            stock_failure = sys.platform == 'darwin' and spec['graph'] == 'operands' and spec['follow'] == 'H'
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root:
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                      os.defpath, row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'FAIL' if stock_failure else 'PASS', record)
                    self.assertEqual(record['errors'], ['stdout mismatch'] if stock_failure else [], record)
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])
            self.assertEqual(row, original)

    def test_ls_ctime_links_detects_mutations(self):
        for fault in ('bytes', 'mode', 'atime', 'mtime', 'ctime', 'link', 'entries', 'target-identity'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root:
                directory = Path(root)
                env = ls_ctime_links.setup(directory, next(ls_ctime_links.cases()))
                path = directory / 'time-links/targets/a'
                if fault == 'bytes':
                    path.write_bytes(b'X' * 19)
                elif fault == 'mode':
                    path.chmod(0o600)
                elif fault == 'mtime':
                    os.utime(path, ns=(0, 0))
                elif fault == 'atime':
                    info = path.stat()
                    os.utime(path, ns=(0, info.st_mtime_ns))
                elif fault == 'ctime':
                    env['before']['targets/a']['ctime_ns'] -= 1
                elif fault == 'link':
                    link = directory / 'time-links/links/alpha'
                    link.unlink()
                    link.symlink_to('../targets/ccc')
                elif fault == 'target-identity':
                    replacement = directory / 'replacement'
                    replacement.write_bytes(b'A' * 19)
                    replacement.replace(path)
                else:
                    (directory / 'time-links/extra').write_bytes(b'')
                self.assertTrue(ls_ctime_links.verify(directory, env)[0])

    def test_ls_ctime_links_partial_setup_failure(self):
        original = ls_ctime_links.advance
        def fail_advance(path, previous):
            if path.name == 'alpha':
                raise OSError('injected change-time final stamp failure')
            return original(path, previous)
        for mode in ('direct', 'string', 'file', 'stdin'):
            with tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem_ls_ctime_links.advance', side_effect=fail_advance), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, next(ls_ctime_links.cases()), mode, Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                self.assertIn('final stamp failure', record['error'])
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_ctime_links_exec_failure_and_timeout_cleanup(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(ls_ctime_links.cases()))

    def test_ls_ctime_links_coarse_clock_is_bounded(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'link'
            path.symlink_to('missing')
            with patch('host_filesystem_ls_ctime_links.time.monotonic', side_effect=[0, 3]):
                with self.assertRaisesRegex(OSError, 'cannot establish ordered'):
                    ls_ctime_links.advance(path, 2**100)
            self.assertEqual(os.readlink(path), 'missing')
            self.assertFalse((Path(root) / 'missing').exists())

    def test_ls_ctime_links_clock_change_is_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root)
            row = next(ls_ctime_links.cases())
            with patch('host_filesystem_ls_ctime_links.time.time_ns', return_value=0):
                with self.assertRaisesRegex(OSError, 'not recent and nonfuture'):
                    ls_ctime_links.setup(directory, row)
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root)
            env = ls_ctime_links.setup(directory, next(ls_ctime_links.cases()))
            with patch('host_filesystem_ls_ctime_links.time.time_ns', return_value=0):
                self.assertIn('clock category changed', ls_ctime_links.verify(directory, env)[0][0])

    def test_ls_nanosecond_links_matrix_and_oracle(self):
        self.check_ls_time_links_matrix_and_oracle(ls_time_links.nanosecond_cases())

    def test_ls_time_links_matrix_and_oracle(self):
        self.check_ls_time_links_matrix_and_oracle(ls_time_links.cases())

    def test_ls_dangling_matrix_and_independent_oracle(self):
        rows = list(ls_dangling.cases())
        self.assertEqual(len(rows), 180)
        self.assertEqual(len({r['id'] for r in rows}), 180)
        for row in rows:
            with self.subTest(case=row['id']), tempfile.TemporaryDirectory() as root:
                env = ls_dangling.setup(Path(root), row)
                spec = row['ls_dangling']
                follow = (spec['follow'] in ('L', 'HL') or
                          spec['graph'] == 'operands' and spec['follow'] != 'physical')
                self.assertEqual(row['status'], 'nonzero' if follow else 0)
                self.assertEqual({n: p['stat_errno'] for n, p in env['probes'].items()},
                                 dict.fromkeys(('b-missing', 'c-chain', 'd-prefix'), errno.ENOENT))
                names = ['a-file', 'b-missing', 'c-chain', 'd-prefix', 'e-valid', 'z-file']
                broken = {'b-missing', 'c-chain', 'd-prefix'}
                if follow and spec['graph'] == 'operands':
                    names = ['a-file', 'e-valid', 'z-file']
                if spec['reverse']:
                    names.reverse()
                lines, total = [], 0
                prefix = 'dangling-list/' if spec['graph'] == 'operands' else ''
                for name in names:
                    failed = follow and name in broken
                    key = 'z-file' if follow and name == 'e-valid' else name
                    info = env['before'][key]
                    fields = ['?' if failed else str(info['inode'])]
                    if not failed:
                        total += info['blocks']
                    if spec['form'] != '1':
                        if failed:
                            fields += ['l?????????', '?', '?', '?', '?', '?']
                        else:
                            owner = str(info['uid']) if spec['form'] == 'n' else env['owners'][key]
                            group = str(info['gid']) if spec['form'] == 'n' else env['groups'][key]
                            size = {'a-file': 6, 'b-missing': 6, 'c-chain': 9,
                                    'd-prefix': 18, 'e-valid': 6, 'z-file': 10}[key]
                            fields += [stat.filemode(info['mode']), '1', owner, group, str(size), 'Jan 2 2000']
                    display = prefix + name
                    if name in ls_dangling.LINKS and not follow:
                        if spec['style'] == 'F':
                            display += '@'
                        if spec['form'] != '1':
                            display += ' -> ' + ls_dangling.LINKS[name]
                    elif failed and spec['style'] == 'F' and spec['form'] == '1':
                        display += '@'
                    lines.append((' '.join(fields + [display]) + '\n').encode())
                heading = (f'total {(total + 1) // 2}\n'.encode()
                           if spec['graph'] == 'directory' and spec['form'] != '1' else b'')
                good = heading + b''.join(lines)
                self.assertTrue(ls_dangling.output_matches(env, good), good)
                # Missing the final regular operand is a continuation failure.
                for bad in (good[:-1], good + lines[0], heading + b''.join(reversed(lines)),
                            good.replace(b'z-file', b'wrong'), heading + b''.join(lines[:-1]),
                            good.replace(str(env['before']['a-file']['inode']).encode(), b'0', 1)):
                    self.assertFalse(ls_dangling.output_matches(env, bad), bad)
                if spec['form'] != '1':
                    for bad in (good.replace(b'Jan 2 2000', b'Jan 3 2000'),
                                good.replace(b' 10 Jan', b' 11 Jan'),
                                good.replace(b'l?????????', b'lrwxrwxrwx')):
                        if bad != good:
                            self.assertFalse(ls_dangling.output_matches(env, bad), bad)
                    if not follow and spec['style'] == 'F':
                        self.assertTrue(ls_dangling.output_matches(env, good.replace(b'@ ->', b' ->')))
                        self.assertFalse(ls_dangling.output_matches(env, good.replace(b' -> absent\n', b' -> absent/\n')))
                self.assertEqual(ls_dangling.verify(Path(root), env)[0], [])

    def test_ls_dangling_diagnostics_require_each_broken_path(self):
        row = next(r for r in ls_dangling.cases() if r['ls_dangling']['follow'] == 'H')
        lines = [f"ls: cannot access 'dangling-list/{n}': No such file or directory\n".encode()
                 for n in ('b-missing', 'c-chain', 'd-prefix')]
        good = b''.join(lines)
        for output in (good, b''.join(reversed(lines)), good.replace(b'ls:', b'/bin/ls:')):
            self.assertTrue(ls_dangling.diagnostics_match(row, output, '/bin/ls'))
        for output in (b'', good[:-1], good + lines[0], b''.join(lines[:2]),
                       good.replace(b'c-chain', b'b-missing'), good.replace(b'No such file or directory', b'Permission denied'),
                       good.replace(b'd-prefix', b'unrelated'), good + b'extra\n'):
            self.assertFalse(ls_dangling.diagnostics_match(row, output, '/bin/ls'))

    def test_ls_dangling_run_case_all_modes(self):
        # The full profile executes every case on cshell; these portable
        # physical forms exercise harness routing without requiring GNU ls.
        for row in (r for r in ls_dangling.cases()
                    if r['ls_dangling']['follow'] == 'physical' and r['ls_dangling']['style'] == 'plain'):
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root:
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}}, os.defpath,
                                      row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'PASS', record)
                    self.assertEqual(record['ls_dangling_environment']['before'], record['ls_dangling_observed'])
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_dangling_detects_mutations(self):
        for fault in ('bytes', 'mode', 'time', 'link', 'referent', 'entries'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root:
                root = Path(root)
                env = ls_dangling.setup(root, next(ls_dangling.cases()))
                graph = root / 'dangling-list'
                if fault == 'bytes':
                    (graph / 'a-file').write_bytes(b'broken')
                elif fault == 'mode':
                    (graph / 'a-file').chmod(0o600)
                elif fault == 'time':
                    os.utime(graph / 'a-file', ns=(metadata.STAMP, metadata.STAMP + 1000000000))
                elif fault == 'link':
                    (graph / 'b-missing').unlink()
                    (graph / 'b-missing').symlink_to('other-missing')
                elif fault == 'referent':
                    (graph / 'absent').write_bytes(b'created')
                else:
                    (graph / 'extra').write_bytes(b'')
                if fault == 'referent':
                    with self.assertRaises(OSError):
                        ls_dangling.verify(root, env)
                else:
                    self.assertTrue(ls_dangling.verify(root, env)[0])

    def test_ls_dangling_partial_setup_and_probe_failure_cleanup(self):
        original = Path.symlink_to
        def fail_link(path, *args, **kwargs):
            if path.name == 'd-prefix':
                raise OSError('injected dangling partial setup failure')
            return original(path, *args, **kwargs)
        for mode in ('direct', 'string', 'file', 'stdin'):
            for target, effect in (('pathlib.Path.symlink_to', fail_link),
                                   ('host_filesystem_ls_dangling.missing_probe', OSError('injected ENOENT probe failure'))):
                with tempfile.TemporaryDirectory() as root, patch(target, side_effect=effect, autospec=True), \
                        patch('host_filesystem.smoke.capture') as capture:
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}}, os.defpath,
                                      next(ls_dangling.cases()), mode, Path(root), None)
                    self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                    capture.assert_not_called()
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(OSError):
                ls_dangling.missing_probe(Path(root))
            with patch.object(Path, 'stat', side_effect=PermissionError(errno.EACCES, 'denied')):
                with self.assertRaises(PermissionError):
                    ls_dangling.missing_probe(Path(root) / 'missing')

    def test_ls_dangling_exec_failure_and_timeout_cleanup(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(ls_dangling.cases()))

    def test_ls_cyclic_matrix_and_independent_oracle(self):
        rows = list(ls_dangling.cyclic_cases())
        self.assertEqual(len(rows), 180)
        self.assertEqual(len({r['id'] for r in rows}), 180)
        for row in rows:
            with self.subTest(case=row['id']), tempfile.TemporaryDirectory() as root:
                env = ls_dangling.setup(Path(root), row)
                spec = row['ls_dangling']
                follow = (spec['follow'] in ('L', 'HL') or
                          spec['graph'] == 'operands' and spec['follow'] != 'physical')
                self.assertEqual(row['status'], 'nonzero' if follow else 0)
                self.assertEqual({n: p['stat_errno'] for n, p in env['probes'].items()},
                                 dict.fromkeys(('b-self', 'c-cycle', 'd-cycle'), errno.ELOOP))
                names = ['a-file', 'b-self', 'c-cycle', 'd-cycle', 'e-valid', 'z-file']
                broken = {'b-self', 'c-cycle', 'd-cycle'}
                if follow and spec['graph'] == 'operands':
                    names = ['a-file', 'e-valid', 'z-file']
                if spec['reverse']:
                    names.reverse()
                lines, total = [], 0
                prefix = 'cyclic-list/' if spec['graph'] == 'operands' else ''
                for name in names:
                    failed = follow and name in broken
                    key = 'z-file' if follow and name == 'e-valid' else name
                    info = env['before'][key]
                    fields = ['?' if failed else str(info['inode'])]
                    if not failed:
                        total += info['blocks']
                    if spec['form'] != '1':
                        if failed:
                            fields += ['l?????????', '?', '?', '?', '?', '?']
                        else:
                            owner = str(info['uid']) if spec['form'] == 'n' else env['owners'][key]
                            group = str(info['gid']) if spec['form'] == 'n' else env['groups'][key]
                            size = {'a-file': 6, 'b-self': 6, 'c-cycle': 7,
                                    'd-cycle': 7, 'e-valid': 6, 'z-file': 10}[key]
                            fields += [stat.filemode(info['mode']), '1', owner, group, str(size), 'Jan 2 2000']
                    display = prefix + name
                    if name in ls_dangling.CYCLIC_LINKS and not follow:
                        if spec['style'] == 'F':
                            display += '@'
                        if spec['form'] != '1':
                            display += ' -> ' + ls_dangling.CYCLIC_LINKS[name]
                    elif failed and spec['style'] == 'F' and spec['form'] == '1':
                        display += '@'
                    lines.append((' '.join(fields + [display]) + '\n').encode())
                heading = (f'total {(total + 1) // 2}\n'.encode()
                           if spec['graph'] == 'directory' and spec['form'] != '1' else b'')
                good = heading + b''.join(lines)
                self.assertTrue(ls_dangling.output_matches(env, good), good)
                # Missing the final regular operand is a continuation failure.
                for bad in (good[:-1], good + lines[0], heading + b''.join(reversed(lines)),
                            good.replace(b'z-file', b'wrong'), heading + b''.join(lines[:-1]),
                            good.replace(str(env['before']['a-file']['inode']).encode(), b'0', 1)):
                    self.assertFalse(ls_dangling.output_matches(env, bad), bad)
                if spec['form'] != '1':
                    for bad in (good.replace(b'Jan 2 2000', b'Jan 3 2000'),
                                good.replace(b' 10 Jan', b' 11 Jan'),
                                good.replace(b'l?????????', b'lrwxrwxrwx')):
                        if bad != good:
                            self.assertFalse(ls_dangling.output_matches(env, bad), bad)
                    if not follow and spec['style'] == 'F':
                        self.assertTrue(ls_dangling.output_matches(env, good.replace(b'@ ->', b' ->')))
                        self.assertFalse(ls_dangling.output_matches(env, good.replace(b' -> b-self\n', b' -> b-self/\n')))
                self.assertEqual(ls_dangling.verify(Path(root), env)[0], [])

    def test_ls_cyclic_diagnostics_require_each_broken_path(self):
        row = next(r for r in ls_dangling.cyclic_cases() if r['ls_dangling']['follow'] == 'H')
        lines = [f"ls: cannot access 'cyclic-list/{n}': Too many levels of symbolic links\n".encode()
                 for n in ('b-self', 'c-cycle', 'd-cycle')]
        good = b''.join(lines)
        for output in (good, b''.join(reversed(lines)), good.replace(b'ls:', b'/bin/ls:')):
            self.assertTrue(ls_dangling.diagnostics_match(row, output, '/bin/ls'))
        for output in (b'', good[:-1], good + lines[0], b''.join(lines[:2]),
                       good.replace(b'c-cycle', b'b-self'), good.replace(b'Too many levels of symbolic links', b'Permission denied'),
                       good.replace(b'd-cycle', b'unrelated'), good + b'extra\n'):
            self.assertFalse(ls_dangling.diagnostics_match(row, output, '/bin/ls'))

    def test_ls_cyclic_run_case_all_modes(self):
        # The full profile executes every case on cshell; these portable
        # physical forms exercise harness routing without requiring GNU ls.
        for row in (r for r in ls_dangling.cyclic_cases()
                    if r['ls_dangling']['follow'] == 'physical' and r['ls_dangling']['style'] == 'plain'):
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root:
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}}, os.defpath,
                                      row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'PASS', record)
                    self.assertEqual(record['ls_dangling_environment']['before'], record['ls_dangling_observed'])
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_cyclic_detects_mutations(self):
        for fault in ('bytes', 'mode', 'time', 'link', 'referent', 'entries'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root:
                root = Path(root)
                env = ls_dangling.setup(root, next(ls_dangling.cyclic_cases()))
                graph = root / 'cyclic-list'
                if fault == 'bytes':
                    (graph / 'a-file').write_bytes(b'broken')
                elif fault == 'mode':
                    (graph / 'a-file').chmod(0o600)
                elif fault == 'time':
                    os.utime(graph / 'a-file', ns=(metadata.STAMP, metadata.STAMP + 1000000000))
                elif fault == 'link':
                    (graph / 'b-self').unlink()
                    (graph / 'b-self').symlink_to('./b-self')
                elif fault == 'referent':
                    (graph / 'd-cycle').unlink()
                    (graph / 'd-cycle').write_bytes(b'created')
                else:
                    (graph / 'extra').write_bytes(b'')
                if fault == 'referent':
                    with self.assertRaises(OSError):
                        ls_dangling.verify(root, env)
                else:
                    self.assertTrue(ls_dangling.verify(root, env)[0])

    def test_ls_cyclic_partial_setup_and_probe_failure_cleanup(self):
        original = Path.symlink_to
        def fail_link(path, *args, **kwargs):
            if path.name == 'd-cycle':
                raise OSError('injected dangling partial setup failure')
            return original(path, *args, **kwargs)
        for mode in ('direct', 'string', 'file', 'stdin'):
            for target, effect in (('pathlib.Path.symlink_to', fail_link),
                                   ('host_filesystem_ls_dangling.missing_probe', OSError('injected ELOOP probe failure'))):
                with tempfile.TemporaryDirectory() as root, patch(target, side_effect=effect, autospec=True), \
                        patch('host_filesystem.smoke.capture') as capture:
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}}, os.defpath,
                                      next(ls_dangling.cyclic_cases()), mode, Path(root), None)
                    self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                    capture.assert_not_called()
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(FileNotFoundError):
                ls_dangling.missing_probe(Path(root) / 'absent', errno.ELOOP)
            with self.assertRaises(OSError):
                ls_dangling.missing_probe(Path(root), errno.ELOOP)
            with patch.object(Path, 'stat', side_effect=PermissionError(errno.EACCES, 'denied')):
                with self.assertRaises(PermissionError):
                    ls_dangling.missing_probe(Path(root) / 'missing', errno.ELOOP)

    def test_ls_cyclic_exec_failure_and_timeout_cleanup(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(ls_dangling.cyclic_cases()))

    def test_ls_link_limits_matrix_and_independent_oracle(self):
        rows = list(ls_link_limits.cases())
        self.assertEqual(len(rows), 180)
        self.assertEqual(len({r['id'] for r in rows}), 180)
        for row in rows:
            with self.subTest(case=row['id']), tempfile.TemporaryDirectory() as root:
                env = ls_dangling.setup(Path(root), row)
                spec = row['ls_dangling']
                limit = env['chain']['limit']
                self.assertEqual(env['chain']['first_failure'], limit + 1)
                self.assertEqual(env['chain']['probes'], {f'{i:03d}': 0 if i <= limit else errno.ELOOP for i in range(1, limit + 2)})
                self.assertEqual(env['spec']['links'], {
                    'b-boundary': f'../link-limit-chain/{limit - 1:03d}',
                    'c-over': f'../link-limit-chain/{limit:03d}',
                    'd-over-two': f'../link-limit-chain/{limit + 1:03d}', 'e-valid': 'z-file'})
                self.assertNotIn('links', spec)
                follow = (spec['follow'] in ('L', 'HL') or
                          spec['graph'] == 'operands' and spec['follow'] != 'physical')
                self.assertEqual(row['status'], 'nonzero' if follow else 0)
                self.assertEqual({n: p['stat_errno'] for n, p in env['probes'].items()},
                                 dict.fromkeys(('c-over', 'd-over-two'), errno.ELOOP))
                names = ['a-file', 'b-boundary', 'c-over', 'd-over-two', 'e-valid', 'z-file']
                broken = {'c-over', 'd-over-two'}
                if follow and spec['graph'] == 'operands':
                    names = ['a-file', 'b-boundary', 'e-valid', 'z-file']
                if spec['reverse']:
                    names.reverse()
                lines, total = [], 0
                prefix = 'link-limit-list/' if spec['graph'] == 'operands' else ''
                for name in names:
                    failed = follow and name in broken
                    key = 'z-file' if follow and name in ('b-boundary', 'e-valid') else name
                    info = env['before'][key]
                    fields = ['?' if failed else str(info['inode'])]
                    if not failed:
                        total += info['blocks']
                    if spec['form'] != '1':
                        if failed:
                            fields += ['l?????????', '?', '?', '?', '?', '?']
                        else:
                            owner = str(info['uid']) if spec['form'] == 'n' else env['owners'][key]
                            group = str(info['gid']) if spec['form'] == 'n' else env['groups'][key]
                            size = (len(env['spec']['links'][key]) if key in env['spec']['links']
                                    else {'a-file': 6, 'z-file': 10}[key])
                            fields += [stat.filemode(info['mode']), '1', owner, group, str(size), 'Jan 2 2000']
                    display = prefix + name
                    if name in env['spec']['links'] and not follow:
                        if spec['style'] == 'F':
                            display += '@'
                        if spec['form'] != '1':
                            display += ' -> ' + env['spec']['links'][name]
                    elif failed and spec['style'] == 'F' and spec['form'] == '1':
                        display += '@'
                    lines.append((' '.join(fields + [display]) + '\n').encode())
                heading = (f'total {(total + 1) // 2}\n'.encode()
                           if spec['graph'] == 'directory' and spec['form'] != '1' else b'')
                good = heading + b''.join(lines)
                self.assertTrue(ls_dangling.output_matches(env, good), good)
                # Missing the final regular operand is a continuation failure.
                for bad in (good[:-1], good + lines[0], heading + b''.join(reversed(lines)),
                            good.replace(b'z-file', b'wrong'), heading + b''.join(lines[:-1]),
                            good.replace(str(env['before']['a-file']['inode']).encode(), b'0', 1)):
                    self.assertFalse(ls_dangling.output_matches(env, bad), bad)
                if spec['form'] != '1':
                    for bad in (good.replace(b'Jan 2 2000', b'Jan 3 2000'),
                                good.replace(b' 10 Jan', b' 11 Jan'),
                                good.replace(b'l?????????', b'lrwxrwxrwx')):
                        if bad != good:
                            self.assertFalse(ls_dangling.output_matches(env, bad), bad)
                    if not follow and spec['style'] == 'F':
                        self.assertTrue(ls_dangling.output_matches(env, good.replace(b'@ ->', b' ->')))
                        self.assertFalse(ls_dangling.output_matches(env, good.replace(b'link-limit-chain/', b'wrong-chain/')))
                self.assertEqual(ls_dangling.verify(Path(root), env)[0], [])

    def test_ls_link_limits_diagnostics_require_each_broken_path(self):
        row = next(r for r in ls_link_limits.cases() if r['ls_dangling']['follow'] == 'H')
        lines = [f"ls: cannot access 'link-limit-list/{n}': Too many levels of symbolic links\n".encode()
                 for n in ('c-over', 'd-over-two')]
        good = b''.join(lines)
        for output in (good, b''.join(reversed(lines)), good.replace(b'ls:', b'/bin/ls:')):
            self.assertTrue(ls_dangling.diagnostics_match(row, output, '/bin/ls'))
        for output in (b'', good[:-1], good + lines[0], b''.join(lines[:1]),
                       good.replace(b'c-over', b'd-over-two'), good.replace(b'Too many levels of symbolic links', b'Permission denied'),
                       good.replace(b'd-over-two', b'unrelated'), good + b'extra\n'):
            self.assertFalse(ls_dangling.diagnostics_match(row, output, '/bin/ls'))

    def test_ls_link_limits_run_case_all_modes(self):
        # The full profile executes every case on cshell; these portable
        # physical forms exercise harness routing without requiring GNU ls.
        for row in (r for r in ls_link_limits.cases()
                    if r['ls_dangling']['follow'] == 'physical' and r['ls_dangling']['style'] == 'plain'):
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root:
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}}, os.defpath,
                                      row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'PASS', record)
                    self.assertEqual(record['ls_dangling_environment']['before'], record['ls_dangling_observed'])
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_link_limits_detects_mutations(self):
        for fault in ('bytes', 'mode', 'time', 'link', 'referent', 'entries', 'chain-link', 'chain-mode', 'chain-entries'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root:
                root = Path(root)
                env = ls_dangling.setup(root, next(ls_link_limits.cases()))
                graph = root / 'link-limit-list'
                if fault == 'bytes':
                    (graph / 'a-file').write_bytes(b'broken')
                elif fault == 'mode':
                    (graph / 'a-file').chmod(0o600)
                elif fault == 'time':
                    os.utime(graph / 'a-file', ns=(metadata.STAMP, metadata.STAMP + 1000000000))
                elif fault == 'link':
                    (graph / 'b-boundary').unlink()
                    (graph / 'b-boundary').symlink_to('./b-boundary')
                elif fault == 'referent':
                    (graph / 'd-over-two').unlink()
                    (graph / 'd-over-two').write_bytes(b'created')
                elif fault.startswith('chain-'):
                    chain = root / ls_link_limits.CHAIN
                    if fault == 'chain-link':
                        (chain / '001').unlink()
                        (chain / '001').symlink_to('../link-limit-list/a-file')
                    elif fault == 'chain-mode':
                        os.utime(chain / '001', ns=(0, 0), follow_symlinks=False)
                    else:
                        (chain / 'extra').write_bytes(b'')
                else:
                    (graph / 'extra').write_bytes(b'')
                if fault in ('referent', 'chain-link'):
                    with self.assertRaises(OSError):
                        ls_dangling.verify(root, env)
                else:
                    self.assertTrue(ls_dangling.verify(root, env)[0])

    def test_ls_link_limits_partial_setup_and_probe_failure_cleanup(self):
        original = Path.symlink_to
        def fail_link(path, *args, **kwargs):
            if path.name == '003':
                raise OSError('injected dangling partial setup failure')
            return original(path, *args, **kwargs)
        for mode in ('direct', 'string', 'file', 'stdin'):
            for target, effect in (('pathlib.Path.symlink_to', fail_link),
                                   ('host_filesystem_ls_link_limits.resolution', OSError('injected chain probe failure'))):
                with tempfile.TemporaryDirectory() as root, patch(target, side_effect=effect, autospec=True), \
                        patch('host_filesystem.smoke.capture') as capture:
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}}, os.defpath,
                                      next(ls_link_limits.cases()), mode, Path(root), None)
                    self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                    capture.assert_not_called()
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(FileNotFoundError):
                ls_dangling.missing_probe(Path(root) / 'absent', errno.ELOOP)
            with self.assertRaises(OSError):
                ls_dangling.missing_probe(Path(root), errno.ELOOP)
            with patch.object(Path, 'stat', side_effect=PermissionError(errno.EACCES, 'denied')):
                with self.assertRaises(PermissionError):
                    ls_dangling.missing_probe(Path(root) / 'missing', errno.ELOOP)

    def test_ls_link_limits_exec_failure_and_timeout_cleanup(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(ls_link_limits.cases()))

    def test_ls_link_limits_probe_rejects_wrong_errors_and_missing_boundary(self):
        for error in (errno.ENOENT, errno.EACCES, errno.ENOTDIR):
            with patch.object(Path, 'stat', side_effect=OSError(error, 'injected')):
                with self.assertRaises(OSError):
                    ls_link_limits.resolution(Path('unused'), (1, 2))
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            (root / 'file').write_bytes(b'')
            with self.assertRaises(OSError):
                ls_link_limits.resolution(root / 'file', (0, 0))
        for answer in (0, errno.ELOOP):
            with tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem_ls_link_limits.resolution', return_value=answer), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}}, os.defpath,
                                  next(ls_link_limits.cases()), 'direct', Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_link_limits_ancestor_alias_does_not_consume_boundary(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root).resolve()
            (root / 'real').mkdir()
            (root / 'alias').symlink_to('real')
            env = ls_dangling.setup(root / 'alias', next(ls_link_limits.cases()))
            chain = env['chain']
            boundary = root / 'real' / ls_link_limits.ROOT / 'b-boundary'
            self.assertEqual(ls_link_limits.resolution(boundary, chain['identity']), 0)
            self.assertEqual(ls_link_limits.resolution(root / 'alias' / ls_link_limits.ROOT / 'b-boundary',
                                                      chain['identity']), errno.ELOOP)
            self.assertEqual(ls_dangling.verify(root / 'alias', env)[0], [])

    def test_ls_selectors_matrix_and_oracle(self):
        from datetime import datetime, timezone
        # Literal clause-derived decisions, independent of the oracle parser.
        decisions = dict(uSt=('a', 'a'), cSt=('c', 'c'), tuS=('s', 'a'),
                         tcS=('s', 'c'), tSu=('a', 'a'), tSc=('c', 'c'),
                         Stu=('a', 'a'), Stc=('c', 'c'), tcSu=('a', 'a'),
                         tuSc=('c', 'c'), tucS=('s', 'c'), tcuS=('s', 'a'),
                         Su=('s', 'a'), Sc=('s', 'c'), uS=('s', 'a'), cS=('s', 'c'))
        rows = list(ls_selectors.cases())
        self.assertEqual(len(rows), 576)
        self.assertEqual(len({r['id'] for r in rows}), 576)
        self.assertEqual({r['ls_selectors']['switches'] for r in rows}, set(decisions))
        for row in rows:
            with self.subTest(case=row['id']), tempfile.TemporaryDirectory() as root:
                env = ls_selectors.setup(Path(root), row)
                spec = row['ls_selectors']
                self.assertEqual(''.join(a[1:] for a in row['args'] if a in ('-S', '-t', '-u', '-c')), spec['switches'])
                key, clock = decisions[spec['switches']]
                follow = spec['follow'] == 'L' or (spec['follow'] == 'H' and spec['graph'] == 'operands')
                orders = (dict(s='alpha delta charlie bravo', a='charlie bravo alpha delta', c='bravo charlie alpha delta')
                          if follow else dict(s='bravo charlie alpha delta', a='alpha delta bravo charlie', c='alpha bravo delta charlie'))
                names = orders[key].split()
                if spec['reverse']:
                    names.reverse()
                prefix = 'time-links/links/' if spec['graph'] == 'operands' else ''
                lines, total = [], 0
                for name in names:
                    target = dict(alpha='a', bravo='bbbbbbb', charlie='ccc', delta='a')[name]
                    path = 'targets/' + target if follow else 'links/' + name
                    info = env['before'][path]
                    total += info['blocks']
                    if spec['form'] == '1':
                        lines.append((prefix + name + '\n').encode())
                        continue
                    owner = str(info['uid']) if spec['form'] == 'n' else env['owners'][path]
                    group = str(info['gid']) if spec['form'] == 'n' else env['groups'][path]
                    size = (dict(a=19, bbbbbbb=3, ccc=7) if follow else dict(a=12, bbbbbbb=18, ccc=14))[target]
                    if clock == 'a':
                        day = (dict(alpha=3, bravo=4, charlie=5, delta=3) if follow else
                               dict(alpha=5, bravo=4, charlie=3, delta=5))[name]
                        date = f'Jan {day} 2000'
                    else:
                        dt = datetime.fromtimestamp(env['ctimes'][path] // 10**9, timezone.utc)
                        month = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[dt.month - 1]
                        date = f'{month} {dt.day} {dt.hour:02}:{dt.minute:02}'
                    suffix = '' if follow else ' -> ../targets/' + target
                    lines.append(f"{stat.filemode(info['mode'])} 1 {owner} {group} {size} {date} {prefix}{name}{suffix}\n".encode())
                heading = (f'total {(total + 1) // 2}\n'.encode()
                           if spec['graph'] == 'directory' and spec['form'] != '1' else b'')
                good = heading + b''.join(lines)
                self.assertTrue(ls_selectors.output_matches(env, good))
                for bad in (good[:-1], good + lines[0], heading + b''.join(reversed(lines)), good.replace(b'alpha', b'wrong')):
                    self.assertFalse(ls_selectors.output_matches(env, bad))
                # Every alternative sort key has a distinct order on both graphs.
                for alternate in ('tuS', 'tSu', 'tSc'):
                    if decisions[alternate][0] != key:
                        wrong = copy.deepcopy(env)
                        wrong['spec']['switches'] = alternate
                        self.assertFalse(ls_selectors.output_matches(wrong, good))
                if spec['form'] != '1':
                    wrong = copy.deepcopy(env)
                    # Preserve size order while changing ONLY the printed clock.
                    if key == 's':
                        wrong['spec']['switches'] = 'tcS' if clock == 'a' else 'tuS'
                        self.assertFalse(ls_selectors.output_matches(wrong, good))
                    for bad in (good.replace(b' 1 ', b' 99 '), good.replace(b' 2000 ', b' 2001 ').replace(b':', b';')):
                        self.assertFalse(ls_selectors.output_matches(env, bad))
                self.assertEqual(ls_selectors.verify(Path(root), env)[0], [])

    def test_ls_selectors_run_case_all_modes(self):
        rows = list(ls_selectors.cases())
        for i, switches in enumerate(ls_selectors.SWITCHES):
            # Rotate through output/follow/graph/reversal combinations; the
            # full profile separately executes the entire matrix through cshell.
            row = rows[i * 36 + (i * 7) % 36]
            spec = row['ls_selectors']
            mismatch = switches in ('tSu', 'tSc', 'tcSu', 'tuSc')
            mismatch |= sys.platform == 'darwin' and spec['graph'] == 'operands' and spec['follow'] == 'H'
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root:
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}}, os.defpath, row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'FAIL' if mismatch else 'PASS', record)
                    self.assertEqual(record['errors'], ['stdout mismatch'] if mismatch else [], record)
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_selectors_setup_failure_cleanup(self):
        original = ls_ctime_links.advance
        calls = []
        def fail_advance(path, previous):
            calls.append(str(path))
            if len(calls) % 2 == 0:
                raise OSError('injected selector ctime probe failure')
            return original(path, previous)
        for mode in ('direct', 'string', 'file', 'stdin'):
            with tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem_ls_ctime_links.advance', side_effect=fail_advance), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}}, os.defpath,
                                  next(ls_selectors.cases()), mode, Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                self.assertIn('selector ctime probe failure', record['error'])
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_selectors_exec_failure_and_timeout_cleanup(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(ls_selectors.cases()))

    def test_ls_sort_precedence_matrix_and_oracle(self):
        self.check_ls_time_links_matrix_and_oracle(ls_time_links.precedence_cases(), count=144)

    def test_ls_sort_precedence_run_case_all_modes(self):
        self.check_ls_time_links_run_case_all_modes(ls_time_links.precedence_cases())

    def test_ls_sort_precedence_exec_failure_and_timeout_cleanup(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(ls_time_links.precedence_cases()))

    def test_ls_sort_precedence_setup_failure(self):
        row = next(ls_time_links.precedence_cases())
        original = ls_time_links.stamp
        def fail_final(path, atime, mtime):
            if mtime != metadata.STAMP:
                raise OSError('injected precedence timestamp failure')
            return original(path, atime, mtime)
        for mode in ('direct', 'string', 'file', 'stdin'):
            with tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem_ls_time_links.stamp', side_effect=fail_final), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, row, mode, Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                self.assertIn('precedence timestamp failure', record['error'])
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def check_ls_time_links_matrix_and_oracle(self, cases, count=72):
        rows = list(cases)
        self.assertEqual(len(rows), count)
        self.assertEqual(len({r['id'] for r in rows}), count)
        for row in rows:
            with self.subTest(case=row['id']), tempfile.TemporaryDirectory() as root:
                env = ls_time_links.setup(Path(root), row)
                spec = row['ls_time_links']
                follow = spec['follow'] == 'L' or (spec['follow'] == 'H' and spec['graph'] == 'operands')
                names = (['alpha', 'delta', 'charlie', 'bravo'] if follow else
                         ['bravo', 'charlie', 'alpha', 'delta'])
                if spec['clock'] == 'atime' or spec.get('sort_precedence', '').endswith('t'):
                    names = (['charlie', 'bravo', 'alpha', 'delta'] if follow else
                             ['alpha', 'delta', 'bravo', 'charlie'])
                if spec['reverse']:
                    names.reverse()
                prefix = 'time-links/links/' if spec['graph'] == 'operands' else ''
                lines = []
                total = 0
                for name in names:
                    target = {'alpha': 'a', 'bravo': 'bbbbbbb', 'charlie': 'ccc', 'delta': 'a'}[name]
                    key = 'targets/' + target if follow else 'links/' + name
                    info = env['before'][key]
                    total += info['blocks']
                    if spec['form'] == '1':
                        lines.append((prefix + name + '\n').encode())
                    else:
                        owner = str(info['uid']) if spec['form'] == 'n' else env['owners'][key]
                        group = str(info['gid']) if spec['form'] == 'n' else env['groups'][key]
                        size = ({'a': 19, 'bbbbbbb': 3, 'ccc': 7} if follow else
                                {'a': 12, 'bbbbbbb': 18, 'ccc': 14})[target]
                        mode = '-rw-r-----' if follow else stat.filemode(info['mode'])
                        suffix = '' if follow else ' -> ../targets/' + target
                        ranks = ({'alpha': 3, 'bravo': 1, 'charlie': 2, 'delta': 3} if follow else
                                 {'alpha': 1, 'bravo': 3, 'charlie': 2, 'delta': 1})
                        if spec['clock'] == 'atime' or 'sort_precedence' in spec:
                            ranks = ({'alpha': 1, 'bravo': 2, 'charlie': 3, 'delta': 1} if follow else
                                     {'alpha': 3, 'bravo': 2, 'charlie': 1, 'delta': 3})
                        day = 2 if spec.get('precision') == 'nanoseconds' else 2 + ranks[name]
                        lines.append(f'{mode} 1 {owner} {group} {size} Jan {day} 2000 {prefix}{name}{suffix}\n'.encode())
                heading = (f'total {(total + 1) // 2}\n'.encode()
                           if spec['graph'] == 'directory' and spec['form'] != '1' else b'')
                good = heading + b''.join(lines)
                self.assertTrue(ls_time_links.output_matches(env, good), row['id'])
                if 'sort_precedence' in spec:
                    self.assertEqual(''.join(a[1:] for a in row['args'] if a in ('-S', '-t')),
                                     spec['sort_precedence'])
                    wrong = copy.deepcopy(env)
                    wrong['spec']['sort_precedence'] = 'tS' if spec['sort_precedence'].endswith('t') else 'St'
                    self.assertFalse(ls_time_links.output_matches(wrong, good), row['id'])
                    for key, clocks in env['timestamps'].items():
                        for clock in ('atime', 'mtime'):
                            self.assertEqual(clocks[clock + '_ns'],
                                             metadata.STAMP + ls_time_links.TIMES['atime'][key] * ls_time_links.DAY)
                for bad in (heading + b''.join(reversed(lines)), good[:-1], good + lines[0],
                            good.replace(b'alpha', b'wrong')):
                    self.assertFalse(ls_time_links.output_matches(env, bad))
                if spec['form'] != '1':
                    for bad in (good.replace(b'Jan', b'Feb'), good.replace(b' 2000 ', b' 2001 '),
                                good.replace(b' 3 ', b' 4 ').replace(b' 18 ', b' 17 ')):
                        self.assertFalse(ls_time_links.output_matches(env, bad))
                    if heading:
                        self.assertFalse(ls_time_links.output_matches(env, b'total 99999\n' + b''.join(lines)))
                    if not follow:
                        self.assertFalse(ls_time_links.output_matches(env, good.replace(b' -> ', b' => ')))
                self.assertEqual(ls_time_links.verify(Path(root), env)[0], [])

    def test_ls_nanosecond_links_run_case_all_modes(self):
        self.check_ls_time_links_run_case_all_modes(ls_time_links.nanosecond_cases())

    def test_ls_time_links_run_case_all_modes(self):
        self.check_ls_time_links_run_case_all_modes(ls_time_links.cases())

    def check_ls_time_links_run_case_all_modes(self, cases):
        # Harness integration preserves Apple's strict -H failures. The selected
        # GNU provider must pass every case in the separately recorded profile.
        for row in cases:
            original = copy.deepcopy(row)
            spec = row['ls_time_links']
            stock_failure = sys.platform == 'darwin' and spec['graph'] == 'operands' and spec['follow'] == 'H'
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root:
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                      os.defpath, row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'FAIL' if stock_failure else 'PASS', record)
                    self.assertEqual(record['errors'], ['stdout mismatch'] if stock_failure else [], record)
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])
            self.assertEqual(row, original)

    def test_ls_time_links_detects_mutations(self):
        for fault in ('bytes', 'mode', 'atime', 'mtime', 'ctime', 'link', 'entries', 'target-identity'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root:
                directory = Path(root)
                env = ls_time_links.setup(directory, next(ls_time_links.cases()))
                path = directory / 'time-links/targets/a'
                if fault == 'bytes':
                    path.write_bytes(b'X' * 19)
                elif fault == 'mode':
                    path.chmod(0o600)
                elif fault == 'mtime':
                    os.utime(path, ns=(0, 0))
                elif fault == 'atime':
                    info = path.stat()
                    os.utime(path, ns=(0, info.st_mtime_ns))
                elif fault == 'ctime':
                    env['before']['targets/a']['ctime_ns'] -= 1
                elif fault == 'link':
                    link = directory / 'time-links/links/alpha'
                    link.unlink()
                    link.symlink_to('../targets/ccc')
                elif fault == 'target-identity':
                    replacement = directory / 'replacement'
                    replacement.write_bytes(b'A' * 19)
                    replacement.replace(path)
                else:
                    (directory / 'time-links/extra').write_bytes(b'')
                self.assertTrue(ls_time_links.verify(directory, env)[0])

    def test_ls_time_links_partial_setup_failure(self):
        original = ls_time_links.stamp
        def fail_stamp(path, *args):
            if path.name == 'delta' and args[0] != metadata.STAMP:
                raise OSError('injected time-link final stamp failure')
            return original(path, *args)
        for mode in ('direct', 'string', 'file', 'stdin'):
            with tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem_ls_time_links.stamp', side_effect=fail_stamp), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, next(ls_time_links.cases()), mode, Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                self.assertIn('final stamp failure', record['error'])
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_time_links_exec_failure_and_timeout_cleanup(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(ls_time_links.cases()))

    def test_ls_nanosecond_links_exact_readback_and_setup_failure(self):
        row = next(ls_time_links.nanosecond_cases())
        with tempfile.TemporaryDirectory() as root:
            env = ls_time_links.setup(Path(root), row)
            self.assertEqual(env['timestamp_step_ns'], 1)
            for name, timestamps in env['timestamps'].items():
                for clock in ('atime', 'mtime'):
                    self.assertEqual(timestamps[clock + '_ns'],
                                     metadata.STAMP + ls_time_links.TIMES[clock][name])
        original = os.utime
        def truncate(path, *args, **kwargs):
            # Simulate a filesystem that silently truncates subsecond dates.
            if 'ns' in kwargs:
                kwargs['ns'] = tuple(n // 10**9 * 10**9 for n in kwargs['ns'])
            return original(path, *args, **kwargs)
        for mode in ('direct', 'string', 'file', 'stdin'):
            with tempfile.TemporaryDirectory() as root, patch('os.utime', side_effect=truncate), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, row, mode, Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                self.assertIn('cannot represent authored timestamps exactly', record['error'])
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_nanosecond_links_exec_failure_and_timeout_cleanup(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(ls_time_links.nanosecond_cases()))

    def test_ls_size_links_matrix_and_oracle(self):
        rows = list(ls_size_links.cases())
        self.assertEqual(len(rows), 36)
        self.assertEqual(len({r['id'] for r in rows}), 36)
        for row in rows:
            with self.subTest(case=row['id']), tempfile.TemporaryDirectory() as root:
                env = ls_size_links.setup(Path(root), row)
                spec = row['ls_size_links']
                follow = spec['follow'] == 'L' or (spec['follow'] == 'H' and spec['graph'] == 'operands')
                names = (['alpha', 'delta', 'charlie', 'bravo'] if follow else
                         ['bravo', 'charlie', 'alpha', 'delta'])
                if spec['reverse']:
                    names.reverse()
                prefix = 'size-links/links/' if spec['graph'] == 'operands' else ''
                lines = []
                total = 0
                for name in names:
                    target = {'alpha': 'a', 'bravo': 'bbbbbbb', 'charlie': 'ccc', 'delta': 'a'}[name]
                    key = 'targets/' + target if follow else 'links/' + name
                    info = env['before'][key]
                    total += info['blocks']
                    if spec['form'] == '1':
                        lines.append((prefix + name + '\n').encode())
                    else:
                        owner = str(info['uid']) if spec['form'] == 'n' else env['owners'][key]
                        group = str(info['gid']) if spec['form'] == 'n' else env['groups'][key]
                        size = ({'a': 19, 'bbbbbbb': 3, 'ccc': 7} if follow else
                                {'a': 12, 'bbbbbbb': 18, 'ccc': 14})[target]
                        mode = '-rw-r-----' if follow else stat.filemode(info['mode'])
                        suffix = '' if follow else ' -> ../targets/' + target
                        lines.append(f'{mode} 1 {owner} {group} {size} Jan 2 2000 {prefix}{name}{suffix}\n'.encode())
                heading = (f'total {(total + 1) // 2}\n'.encode()
                           if spec['graph'] == 'directory' and spec['form'] != '1' else b'')
                good = heading + b''.join(lines)
                self.assertTrue(ls_size_links.output_matches(env, good), row['id'])
                for bad in (heading + b''.join(reversed(lines)), good[:-1], good + lines[0],
                            good.replace(b'alpha', b'wrong')):
                    self.assertFalse(ls_size_links.output_matches(env, bad))
                if spec['form'] != '1':
                    for bad in (good.replace(b'Jan', b'Feb'), good.replace(b' 2000 ', b' 2001 '),
                                good.replace(b' 3 ', b' 4 ').replace(b' 18 ', b' 17 ')):
                        self.assertFalse(ls_size_links.output_matches(env, bad))
                    if heading:
                        self.assertFalse(ls_size_links.output_matches(env, b'total 99999\n' + b''.join(lines)))
                    if not follow:
                        self.assertFalse(ls_size_links.output_matches(env, good.replace(b' -> ', b' => ')))
                self.assertEqual(ls_size_links.verify(Path(root), env)[0], [])

    def test_ls_size_links_run_case_all_modes(self):
        # Harness integration preserves Apple's strict -H failures. The selected
        # GNU provider must pass every case in the separately recorded profile.
        for row in ls_size_links.cases():
            original = copy.deepcopy(row)
            spec = row['ls_size_links']
            stock_failure = sys.platform == 'darwin' and spec['graph'] == 'operands' and spec['follow'] == 'H'
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root:
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                      os.defpath, row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'FAIL' if stock_failure else 'PASS', record)
                    self.assertEqual(record['errors'], ['stdout mismatch'] if stock_failure else [], record)
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])
            self.assertEqual(row, original)

    def test_ls_size_links_detects_mutations(self):
        for fault in ('bytes', 'mode', 'mtime', 'ctime', 'link', 'entries', 'target-identity'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root:
                directory = Path(root)
                env = ls_size_links.setup(directory, next(ls_size_links.cases()))
                path = directory / 'size-links/targets/a'
                if fault == 'bytes':
                    path.write_bytes(b'X' * 19)
                elif fault == 'mode':
                    path.chmod(0o600)
                elif fault == 'mtime':
                    os.utime(path, ns=(0, 0))
                elif fault == 'ctime':
                    env['before']['targets/a']['ctime_ns'] -= 1
                elif fault == 'link':
                    link = directory / 'size-links/links/alpha'
                    link.unlink()
                    link.symlink_to('../targets/ccc')
                elif fault == 'target-identity':
                    replacement = directory / 'replacement'
                    replacement.write_bytes(b'A' * 19)
                    replacement.replace(path)
                else:
                    (directory / 'size-links/extra').write_bytes(b'')
                self.assertTrue(ls_size_links.verify(directory, env)[0])

    def test_ls_size_links_partial_setup_failure(self):
        original = ls_size_links.stamp
        def fail_stamp(path, *args):
            if path.name == 'delta':
                raise OSError('injected size-link final stamp failure')
            return original(path, *args)
        for mode in ('direct', 'string', 'file', 'stdin'):
            with tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem_ls_size_links.stamp', side_effect=fail_stamp), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, next(ls_size_links.cases()), mode, Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                self.assertIn('final stamp failure', record['error'])
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_size_links_exec_failure_and_timeout_cleanup(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(ls_size_links.cases()))

    def test_ls_size_matrix_and_oracle(self):
        rows = list(ls_size.cases())
        self.assertEqual(len(rows), 54)
        self.assertEqual(len({r['id'] for r in rows}), 54)
        for row in rows:
            with self.subTest(case=row['id']), tempfile.TemporaryDirectory() as root:
                env = ls_size.setup(Path(root), row)
                spec = row['ls_size']
                form = spec['form']
                access = 'u' in form
                changed = 'c' in form
                orders = {
                    'S': ['bravo', 'delta', 'alpha', 'charlie'],
                    'St': ['bravo', 'delta', 'charlie', 'alpha'],
                    'tS': ['bravo', 'delta', 'alpha', 'charlie'],
                    'utS': ['bravo', 'delta', 'alpha', 'charlie'],
                    'tuS': ['bravo', 'delta', 'alpha', 'charlie'],
                    'ctS': ['bravo', 'delta', 'alpha', 'charlie'],
                    'tcS': ['bravo', 'delta', 'alpha', 'charlie'],
                    'uSt': ['alpha', 'charlie', 'bravo', 'delta'],
                    'cSt': ['charlie', 'bravo', 'delta', 'alpha'],
                }
                names = orders[form[1:]].copy()
                if spec['reverse']:
                    names.reverse()
                # Known UTC New Year, separate from the runtime date conversion.
                synthetic = copy.deepcopy(env)
                synthetic['ctimes'] = dict.fromkeys(ls_times.NAMES, 1735689600000000000)
                lines = []
                for name in names:
                    info = env['before'][name]
                    if any(flag in spec['form'] for flag in 'ln'):
                        owner = str(info['uid']) if 'n' in spec['form'] else env['owner']
                        group = str(info['gid']) if 'n' in spec['form'] else env['groups'][name]
                        day = (dict(alpha=5, bravo=3, charlie=4, delta=3) if access
                               else dict(alpha=3, bravo=5, charlie=4, delta=5))[name]
                        date = 'Jan 1 00:00' if changed else f'Jan {day} 2000'
                        lines.append(f"-rw-r----- {info['nlink']} {owner} {group} {info['size']} {date} times/{name}\n".encode())
                    else:
                        lines.append(f'times/{name}\n'.encode())
                good = b''.join(lines)
                self.assertTrue(ls_size.output_matches(synthetic, good), row['id'])
                for bad in (b''.join(reversed(lines)), good[:-1], good + lines[0],
                            good.replace(b'times/', b'other/')):
                    self.assertFalse(ls_size.output_matches(synthetic, bad))
                if 'l' in spec['form'] or 'n' in spec['form']:
                    self.assertFalse(ls_size.output_matches(synthetic, good.replace(b'Jan', b'Feb')))
                self.assertEqual({n: v['size'] for n, v in env['before'].items()},
                                 dict(alpha=7, bravo=19, charlie=3, delta=19))
                self.assertEqual(ls_size.verify(Path(root), env)[0], [])

    def test_ls_size_run_case_all_modes(self):
        for row in ls_size.cases():
            original = copy.deepcopy(row)
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root:
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                      os.defpath, row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'PASS', record)
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])
            self.assertEqual(row, original)

    def test_ls_size_detects_mutations(self):
        for fault in ('bytes', 'atime', 'mtime', 'ctime', 'mode', 'entries', 'hardlink'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root:
                directory = Path(root)
                env = ls_size.setup(directory, next(ls_size.cases()))
                path = directory / 'times/alpha'
                info = path.stat()
                if fault == 'bytes':
                    path.write_bytes(b'broken')
                elif fault in ('atime', 'mtime'):
                    os.utime(path, ns=(info.st_atime_ns + (fault == 'atime'), info.st_mtime_ns + (fault == 'mtime')))
                elif fault == 'ctime':
                    env['ctimes']['alpha'] -= 1
                elif fault == 'mode':
                    path.chmod(0o600)
                elif fault == 'hardlink':
                    (directory / 'times/delta').unlink()
                    (directory / 'times/delta').write_bytes(b'bravo\n')
                else:
                    (directory / 'times/extra').write_bytes(b'')
                self.assertTrue(ls_size.verify(directory, env)[0])

    def test_ls_size_partial_setup_failure(self):
        original = ls_size.stamp
        def fail_stamp(path, *args):
            if path.name == 'charlie':
                raise OSError('injected partial size failure')
            return original(path, *args)
        for mode in ('direct', 'string', 'file', 'stdin'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem_ls_size.stamp', side_effect=fail_stamp), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, next(ls_size.cases()), mode, Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                self.assertEqual(record['error'], 'injected partial size failure')
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_size_exec_failure_and_timeout_cleanup(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(ls_size.cases()))

    def test_ls_ctime_matrix_and_oracle(self):
        rows = list(ls_ctime.cases())
        self.assertEqual(len(rows), 32)
        self.assertEqual(len({r['id'] for r in rows}), 32)
        for row in rows:
            with self.subTest(case=row['id']), tempfile.TemporaryDirectory() as root:
                env = ls_ctime.setup(Path(root), row)
                spec = row['ls_ctime']
                access = spec['form'].endswith('u')
                names = (['alpha', 'charlie', 'bravo', 'delta'] if access else
                         ['charlie', 'bravo', 'delta', 'alpha'])
                if 't' not in spec['form']:
                    names = ['alpha', 'bravo', 'charlie', 'delta']
                if spec['reverse']:
                    names.reverse()
                # Known UTC New Year, separate from the runtime date conversion.
                synthetic = copy.deepcopy(env)
                synthetic['ctimes'] = dict.fromkeys(ls_times.NAMES, 1735689600000000000)
                lines = []
                for name in names:
                    info = env['before'][name]
                    if any(flag in spec['form'] for flag in 'ln'):
                        owner = str(info['uid']) if 'n' in spec['form'] else env['owner']
                        group = str(info['gid']) if 'n' in spec['form'] else env['groups'][name]
                        date = ('Jan ' + str(dict(alpha=5, bravo=3, charlie=4, delta=3)[name]) + ' 2000'
                                if access else 'Jan 1 00:00')
                        lines.append(f"-rw-r----- {info['nlink']} {owner} {group} {info['size']} {date} times/{name}\n".encode())
                    else:
                        lines.append(f'times/{name}\n'.encode())
                good = b''.join(lines)
                self.assertTrue(ls_ctime.output_matches(synthetic, good), row['id'])
                for bad in (b''.join(reversed(lines)), good[:-1], good + lines[0],
                            good.replace(b'times/', b'other/')):
                    self.assertFalse(ls_ctime.output_matches(synthetic, bad))
                if 'l' in spec['form'] or 'n' in spec['form']:
                    self.assertFalse(ls_ctime.output_matches(synthetic, good.replace(b'Jan', b'Feb')))
                self.assertEqual(ls_ctime.verify(Path(root), env)[0], [])

    def test_ls_ctime_run_case_all_modes(self):
        for row in ls_ctime.cases():
            original = copy.deepcopy(row)
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root:
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                      os.defpath, row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'PASS', record)
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])
            self.assertEqual(row, original)

    def test_ls_ctime_detects_mutations(self):
        for fault in ('bytes', 'atime', 'mtime', 'ctime', 'mode', 'entries', 'hardlink'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root:
                directory = Path(root)
                env = ls_ctime.setup(directory, next(ls_ctime.cases()))
                path = directory / 'times/alpha'
                info = path.stat()
                if fault == 'bytes':
                    path.write_bytes(b'broken')
                elif fault in ('atime', 'mtime'):
                    os.utime(path, ns=(info.st_atime_ns + (fault == 'atime'), info.st_mtime_ns + (fault == 'mtime')))
                elif fault == 'ctime':
                    env['ctimes']['alpha'] -= 1
                elif fault == 'mode':
                    path.chmod(0o600)
                elif fault == 'hardlink':
                    (directory / 'times/delta').unlink()
                    (directory / 'times/delta').write_bytes(b'bravo\n')
                else:
                    (directory / 'times/extra').write_bytes(b'')
                self.assertTrue(ls_ctime.verify(directory, env)[0])

    def test_ls_ctime_partial_setup_and_clock_failures(self):
        original = ls_ctime.advance
        def fail_advance(path, previous):
            if path.name == 'charlie':
                raise OSError('injected partial ctime failure')
            return original(path, previous)
        for mode in ('direct', 'string', 'file', 'stdin'):
            for target, replacement in (('advance', fail_advance), ('clock_matches', lambda *a: False)):
                with self.subTest(mode=mode, target=target), tempfile.TemporaryDirectory() as root, \
                        patch('host_filesystem_ls_ctime.' + target, side_effect=replacement), \
                        patch('host_filesystem.smoke.capture') as capture:
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                      os.defpath, next(ls_ctime.cases()), mode, Path(root), None)
                    self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                    capture.assert_not_called()
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_ctime_coarse_timestamp_deadline(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'file'
            path.write_bytes(b'')
            with patch('host_filesystem_ls_ctime.time.monotonic', side_effect=(0, 3)):
                with self.assertRaisesRegex(OSError, 'ordered change times'):
                    ls_ctime.advance(path, 10**30)

    def test_ls_ctime_clock_guard(self):
        self.assertTrue(ls_ctime.clock_matches(dict(a=100), 101))
        self.assertFalse(ls_ctime.clock_matches(dict(a=100), 99))
        self.assertFalse(ls_ctime.clock_matches(dict(a=100), 86400 * 10**9 + 100))
        with tempfile.TemporaryDirectory() as root:
            env = ls_ctime.setup(Path(root), next(ls_ctime.cases()))
            with patch('host_filesystem_ls_ctime.time.time_ns', return_value=min(env['ctimes'].values()) - 1):
                self.assertIn('change-time clock category changed during execution',
                              ls_ctime.verify(Path(root), env)[0])

    def test_ls_ctime_exec_failure_and_timeout_cleanup(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(ls_ctime.cases()))

    def test_ls_times_matrix_and_oracle(self):
        rows = list(ls_times.cases())
        self.assertEqual(len(rows), 48)
        self.assertEqual(len({r['id'] for r in rows}), 48)
        for row in rows:
            with self.subTest(case=row['id']), tempfile.TemporaryDirectory() as root:
                env = ls_times.setup(Path(root), row)
                spec = row['ls_times']
                names = ['alpha', 'charlie', 'bravo', 'delta'] if 'u' in spec['form'] else ['bravo', 'delta', 'charlie', 'alpha']
                if 't' not in spec['form']:
                    names = ['alpha', 'bravo', 'charlie', 'delta']
                if spec['reverse']:
                    names.reverse()
                days = dict(alpha=(5, 3), bravo=(3, 5), charlie=(4, 4), delta=(3, 5))
                lines = []
                for name in names:
                    info = env['before'][name]
                    if any(flag in spec['form'] for flag in 'ln'):
                        owner = str(info['uid']) if 'n' in spec['form'] else env['owner']
                        group = str(info['gid']) if 'n' in spec['form'] else env['groups'][name]
                        day = days[name][0 if 'u' in spec['form'] else 1] if spec['precision'] == 'days' else 2
                        lines.append(f"-rw-r----- {info['nlink']} {owner} {group} {info['size']} Jan {day} 2000 times/{name}\n".encode())
                    else:
                        lines.append(f'times/{name}\n'.encode())
                good = b''.join(lines)
                self.assertTrue(ls_times.output_matches(env, good), row['id'])
                for bad in (b''.join(reversed(lines)), good[:-1], good + lines[0],
                            good.replace(b'times/', b'other/')):
                    self.assertFalse(ls_times.output_matches(env, bad))
                if 'l' in spec['form'] or 'n' in spec['form']:
                    self.assertFalse(ls_times.output_matches(env, good.replace(b'Jan', b'Feb')))
                self.assertEqual(ls_times.verify(Path(root), env)[0], [])

    def test_ls_times_run_case_all_modes(self):
        for row in (r for r in ls_times.cases() if r['ls_times']['form'] in ('1tu', 'nu', 'nt')):
            original = copy.deepcopy(row)
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root:
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                      os.defpath, row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'PASS', record)
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])
            self.assertEqual(row, original)

    def test_ls_times_detects_mutations(self):
        for fault in ('bytes', 'atime', 'mtime', 'ctime', 'mode', 'entries'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root:
                directory = Path(root)
                env = ls_times.setup(directory, next(ls_times.cases()))
                path = directory / 'times/alpha'
                info = path.stat()
                if fault == 'bytes':
                    path.write_bytes(b'broken')
                elif fault in ('atime', 'mtime'):
                    os.utime(path, ns=(info.st_atime_ns + (fault == 'atime'), info.st_mtime_ns + (fault == 'mtime')))
                elif fault == 'ctime':
                    env['ctimes']['alpha'] -= 1
                elif fault == 'mode':
                    path.chmod(0o600)
                else:
                    (directory / 'times/extra').write_bytes(b'')
                self.assertTrue(ls_times.verify(directory, env)[0])

    def test_ls_times_readback_failure_before_exec(self):
        original = metadata.measure
        for field in ('atime_ns', 'mtime_ns'):
            def wrong_time(path):
                result = original(path)
                result[field] -= 1
                return result
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(field=field, mode=mode), tempfile.TemporaryDirectory() as root, \
                        patch('host_filesystem_metadata.measure', side_effect=wrong_time), \
                        patch('host_filesystem.smoke.capture') as capture:
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                      os.defpath, next(ls_times.cases()), mode, Path(root), None)
                    self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                    capture.assert_not_called()
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_times_partial_setup_failure_before_exec(self):
        original = ls_times.stamp
        def fail_stamp(path, *args):
            if path.name == 'charlie':
                raise OSError('injected CSH-130 partial setup failure')
            original(path, *args)
        for mode in ('direct', 'string', 'file', 'stdin'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem_ls_times.stamp', side_effect=fail_stamp), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, next(ls_times.cases()), mode, Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_times_account_setup_failure_before_exec(self):
        for lookup in ('pwd.getpwuid', 'grp.getgrgid'):
            with self.subTest(lookup=lookup), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem_ls_times.' + lookup, side_effect=KeyError('missing account')), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, next(ls_times.cases()), 'direct', Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_times_exec_failure_and_timeout_cleanup(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(ls_times.cases()))

    def test_ls_dates_matrix_and_oracle(self):
        rows = list(ls_dates.cases())
        self.assertEqual(len(rows), 60)
        self.assertEqual(len({r['id'] for r in rows}), 60)
        # 2025-01-01 UTC, fixed independently of the production calendar logic.
        dates = {('old', 0): 'Jan 2 2000', ('old', 345): 'Jan 2 2000',
                 ('recent', 0): 'Dec 30 23:47', ('recent', 345): 'Dec 31 05:32',
                 ('future', 0): 'Feb 5 2026', ('future', 345): 'Feb 6 2026'}
        for row in rows:
            with self.subTest(case=row['id']), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem_ls_dates.time.time', return_value=1735689600):
                directory = Path(root)
                env = ls_dates.setup(directory, row)
                spec = row['ls_dates']
                kind = spec['kind']
                info = env['before'][kind]
                owner = str(info['uid']) if spec['form'] == 'n' else env['owner']
                group = str(info['gid']) if spec['form'] == 'n' else env['group']
                date = dates[(spec['age'], spec['offset_minutes'])]
                good = (f"{stat.filemode(info['mode'])} {info['nlink']} {owner} {group} "
                        f"{info['size']} {date} meta/{kind}"
                        + (' -> target' if kind == 'symlink' else '') + '\n').encode()
                self.assertTrue(ls_dates.output_matches(env, good), row['id'])
                for bad in (good + b'extra\n', good[:-1],
                            good.replace(date.encode(), b'Jan 1 1970'),
                            good.replace(date.encode(), b'Dec 30 23:48'),
                            good.replace(b'meta/', b'other/')):
                    self.assertFalse(ls_dates.output_matches(env, bad), (row['id'], bad))
                self.assertEqual(info['mtime_ns'], env['seconds'] * 10**9)
                if kind == 'hardlink':
                    self.assertEqual(info['mtime_ns'], env['before']['other-name']['mtime_ns'])
                self.assertEqual(ls_dates.verify(directory, env)[0], [])

    def test_ls_dates_run_case_all_modes(self):
        for row in (r for r in ls_dates.cases() if r['ls_dates']['kind'] == 'regular'
                    and r['ls_dates']['form'] == 'n'):
            original = copy.deepcopy(row)
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root:
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                      os.defpath, row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'PASS', record)
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])
            self.assertEqual(row, original)

    def test_ls_dates_detects_mutations(self):
        for fault in ('bytes', 'mtime', 'ctime', 'link', 'children', 'clock'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root:
                directory = Path(root)
                kind = 'symlink' if fault == 'link' else 'directory' if fault == 'children' else 'regular'
                row = next(r for r in ls_dates.cases() if r['ls_dates']['kind'] == kind
                           and r['ls_dates']['age'] == 'recent')
                env = ls_dates.setup(directory, row)
                path = directory / 'meta' / kind
                if fault == 'bytes':
                    path.write_bytes(b'changed')
                elif fault == 'mtime':
                    os.utime(path, ns=(metadata.STAMP, metadata.STAMP))
                elif fault == 'ctime':
                    env['ctimes'][kind] -= 1
                elif fault == 'link':
                    path.unlink()
                    path.symlink_to('other')
                elif fault == 'children':
                    (path / 'extra').write_bytes(b'changed')
                with patch('host_filesystem_ls_dates.time.time', return_value=env['seconds']) if fault == 'clock' else nullcontext():
                    self.assertTrue(ls_dates.verify(directory, env)[0])

    def test_ls_dates_readback_failure_before_exec(self):
        original = metadata.measure
        def wrong_time(path):
            result = original(path)
            result['mtime_ns'] -= 1
            return result
        row = next(ls_dates.cases())
        for mode in ('direct', 'string', 'file', 'stdin'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem_metadata.measure', side_effect=wrong_time), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, row, mode, Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_dates_partial_setup_failure_before_exec(self):
        def fail_stamp(path, *args):
            self.assertTrue(path.exists())
            raise OSError('injected CSH-128 utime failure')
        row = next(ls_dates.cases())
        for mode in ('direct', 'string', 'file', 'stdin'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem_ls_dates.stamp', side_effect=fail_stamp), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, row, mode, Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_dates_clock_category_setup_failure(self):
        row = next(ls_dates.cases())
        with tempfile.TemporaryDirectory() as root, \
                patch('host_filesystem_ls_dates.time.time', return_value=metadata.STAMP / 10**9), \
                patch('host_filesystem.smoke.capture') as capture:
            record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                              os.defpath, row, 'direct', Path(root), None)
            self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
            capture.assert_not_called()
            self.assertTrue(record['cleanup'])
            self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_dates_exec_failure_and_timeout_cleanup(self):
        row = next(r for r in ls_dates.cases() if r['ls_dates']['age'] == 'recent')
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(row)

    def test_ls_modes_matrix_and_oracle(self):
        rows = list(ls_modes.cases())
        self.assertEqual(len(rows), 128)
        self.assertEqual(len({r['id'] for r in rows}), 128)
        owner_fields = {0: 'rw-', 0o100: 'rwx', 0o4000: 'rwS', 0o4100: 'rws'}
        group_fields = {0: '---', 0o10: '--x', 0o2000: '--S', 0o2010: '--s'}
        for row in rows:
            with self.subTest(case=row['id']), tempfile.TemporaryDirectory() as directory:
                env = ls_modes.setup(Path(directory), row)
                spec = row['ls_modes']
                mode = spec['mode']
                info = env['before'][spec['kind']]
                permission = ('d' if spec['kind'] == 'directory' else '-')
                permission += owner_fields[mode & 0o4100] + group_fields[mode & 0o2010]
                permission += 'rwx' if mode & 7 else '---'
                owner = str(info['uid']) if spec['form'] == 'n' else env['owner']
                group = str(info['gid']) if spec['form'] == 'n' else env['group']
                good = (f"{permission} {info['nlink']} {owner} {group} {info['size']} "
                        f"Jan 2 2000 meta/{spec['kind']}\n").encode()
                self.assertTrue(ls_modes.output_matches(env, good), row['id'])
                # Corrupt every permission position independently, including
                # upper/lower special-bit distinctions and the object type.
                for position in range(10):
                    bad = bytearray(good)
                    bad[position] = ord('-') if bad[position] != ord('-') else ord('x')
                    self.assertFalse(ls_modes.output_matches(env, bytes(bad)))
                for bad in (good + b'extra\n', good[:-1], good.replace(b'2000', b'2001')):
                    self.assertFalse(ls_modes.output_matches(env, bad))
                self.assertEqual(ls_modes.verify(Path(directory), env)[0], [])

    def test_ls_modes_run_case_all_modes(self):
        row = next(r for r in ls_modes.cases() if r['ls_modes']['mode'] == 0o6717)
        original = copy.deepcopy(row)
        for mode in ('direct', 'string', 'file', 'stdin'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, row, mode, Path(root), None)
                self.assertEqual(record['verdict'], 'PASS', record)
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])
        self.assertEqual(row, original)

    def test_ls_modes_detects_mutations(self):
        for fault in ('bytes', 'mode', 'entries', 'children', 'ctime'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as directory:
                directory = Path(directory)
                kind = 'directory' if fault == 'children' else 'regular'
                row = next(r for r in ls_modes.cases()
                           if r['ls_modes']['kind'] == kind and r['ls_modes']['mode'] == 0o717)
                env = ls_modes.setup(directory, row)
                path = directory / 'meta' / kind
                if fault == 'bytes':
                    path.write_bytes(b'mutation!')
                elif fault == 'mode':
                    path.chmod(0o600)
                elif fault == 'entries':
                    (directory / 'meta/extra').write_bytes(b'extra')
                elif fault == 'children':
                    (path / 'extra').write_bytes(b'extra')
                else:
                    env['ctime_ns'] -= 1
                self.assertTrue(ls_modes.verify(directory, env)[0])

    def test_ls_modes_readback_failure_before_exec(self):
        original = ls_modes.measure
        def missing_bit(path):
            info = original(path)
            info['mode'] &= ~stat.S_ISUID
            return info
        row = next(r for r in ls_modes.cases() if r['ls_modes']['mode'] == 0o4600)
        for mode in ('direct', 'string', 'file', 'stdin'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem_ls_modes.measure', side_effect=missing_bit), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, row, mode, Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_modes_partial_setup_failure_before_exec(self):
        original = Path.chmod
        def fail_mode(path, mode, *args, **kwargs):
            if mode == 0o4600:
                self.assertEqual(path.read_bytes(), b'authored metadata\n')
                raise OSError('injected CSH-127 chmod failure')
            return original(path, mode, *args, **kwargs)
        row = next(r for r in ls_modes.cases() if r['ls_modes']['mode'] == 0o4600)
        for mode in ('direct', 'string', 'file', 'stdin'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root, \
                    patch.object(Path, 'chmod', fail_mode), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, row, mode, Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_modes_exec_failure_and_timeout_cleanup(self):
        row = next(r for r in ls_modes.cases() if r['ls_modes']['mode'] == 0o6600)
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(row)

    def test_ls_long_matrix_and_oracle(self):
        rows = list(ls_long.cases())
        self.assertEqual(len(rows), 60)
        self.assertEqual(len({r['id'] for r in rows}), 60)
        for row in rows:
            with self.subTest(case=row['id']), tempfile.TemporaryDirectory() as directory:
                env = ls_long.setup(Path(directory), row)
                kind = row['ls_long']['kind']
                info = env['before'][kind]
                numeric = 'n' in row['ls_long']['form']
                owner = str(info['uid']) if numeric else env['owner']
                group = str(info['gid']) if numeric else env['group']
                # Literal mode/date/link expectations are independent of the
                # production oracle's stat.filemode and regex construction.
                modes = dict(regular='-rw-r-----', hardlink='-rw-r-----',
                             directory='drwxr-x---', fifo='prw-------')
                permissions = modes.get(kind)
                # Symlink mode is host-defined; require the measured mode.
                if kind == 'symlink':
                    permissions = stat.filemode(info['mode'])
                text = (f'{permissions}  {2 if kind == "hardlink" else info["nlink"]} '
                        f'{owner}  {group} {info["size"]} Jan  2  2000 meta/{kind}'
                        + (' -> target' if kind == 'symlink' else '') + '\n')
                good = text.encode()
                self.assertTrue(ls_long.output_matches(env, good), row['id'])
                for bad in (b'\n' + good, good + b'extra\n', good[:-1],
                            good.replace(b'Jan', b'Feb'), good.replace(b'2000', b'2001'),
                            good.replace(owner.encode() + b'  ', b'wrong-owner  ', 1),
                            good.replace(b'  ' + group.encode() + b' ', b'  wrong-group ', 1),
                            good.replace(b'meta/', b'other/'),
                            good.replace(permissions.encode(), b'----------', 1)):
                    self.assertFalse(ls_long.output_matches(env, bad), (row['id'], bad))
                other = str(info['uid']) if not numeric else env['owner']
                self.assertFalse(ls_long.output_matches(env, good.replace(owner.encode() + b'  ', other.encode() + b'  ', 1)))
                self.assertEqual(ls_long.verify(Path(directory), env)[0], [])

    def test_ls_long_run_case_all_modes(self):
        row = next(ls_long.cases())
        original = copy.deepcopy(row)
        for mode in ('direct', 'string', 'file', 'stdin'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, row, mode, Path(root), None)
                self.assertEqual(record['verdict'], 'PASS', record)
                self.assertEqual(record['invocation']['env']['TZ'], 'UTC0')
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])
        self.assertEqual(row, original)

    def test_ls_long_detects_mutations(self):
        for fault in ('bytes', 'mode', 'link', 'entries', 'children'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as directory:
                directory = Path(directory)
                kind = 'directory' if fault == 'children' else 'symlink'
                row = next(r for r in ls_long.cases() if r['ls_long']['kind'] == kind)
                env = ls_long.setup(directory, row)
                root = directory / 'meta'
                if fault == 'bytes':
                    (root / 'target').write_bytes(b'mutation!')
                elif fault == 'mode':
                    (root / 'target').chmod(0o700)
                elif fault == 'link':
                    (root / 'symlink').unlink()
                    (root / 'symlink').symlink_to('other')
                elif fault == 'children':
                    (root / 'directory/extra').write_bytes(b'extra')
                else:
                    (root / 'extra').write_bytes(b'extra')
                self.assertTrue(ls_long.verify(directory, env)[0])

    def test_ls_long_probe_failure_before_exec(self):
        for probe, error in (('measure', OSError('injected lstat failure')),
                             ('pwd.getpwuid', KeyError('missing owner')),
                             ('grp.getgrgid', KeyError('missing group'))):
            with self.subTest(probe=probe), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem_ls_long.' + probe, side_effect=error), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, next(ls_long.cases()), 'direct', Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_long_partial_setup_failure_before_exec(self):
        row = next(r for r in ls_long.cases() if r['ls_long']['kind'] == 'symlink')
        real_symlink = os.symlink
        def fail_late(target, link, *args, **kwargs):
            link = Path(link)
            if link.name == 'symlink' and link.parent.name == 'meta':
                self.assertEqual((link.parent / 'target').read_bytes(), b'referent\n')
                raise OSError('injected CSH-126 link setup failure')
            return real_symlink(target, link, *args, **kwargs)
        for mode in ('direct', 'string', 'file', 'stdin'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root, \
                    patch('os.symlink', side_effect=fail_late), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, row, mode, Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_long_exec_failure_and_timeout_cleanup(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(ls_long.cases()))

    def test_ls_stream_matrix_and_oracle(self):
        rows = list(ls_stream.cases())
        self.assertEqual(len(rows), 100)
        self.assertEqual(len({r['id'] for r in rows}), 100)
        for row in rows:
            with self.subTest(case=row['id']), tempfile.TemporaryDirectory() as directory:
                env = ls_stream.setup(Path(directory), row)
                spec = row['ls_stream']
                names = ['a,comma', 'b space', 'c-exec', 'd-dir', 'e-fifo', 'f-link']
                if spec['style'] == 'F':
                    names = ['a,comma', 'b space', 'c-exec*', 'd-dir/', 'e-fifo|', 'f-link@']
                elif spec['style'] == 'p':
                    names[3] += '/'
                if spec['reverse']:
                    names.reverse()
                if spec['graph'] == 'operands':
                    names = ['stream/' + n for n in names]
                elif spec['graph'] == 'empty':
                    names = []
                elif spec['graph'] == 'single':
                    names = ['stream/a,comma']
                self.assertEqual(env['entries'], names)
                separators = ([b'\n'] if spec['form'] == 'm1' else
                              [b',\n', b', \n'] if spec['columns'] == 1 else [b', '])
                for sep in separators:
                    good = sep.join(n.encode() for n in names) + (b'\n' if names else b'')
                    self.assertTrue(ls_stream.output_matches(env, good))
                    bad_outputs = [b'\n' + good, good + b'extra\n']
                    if names:
                        bad_outputs += [good[:-1], good.replace(b'a,comma', b'a, comma'), good[:-1] + b',\n']
                    if len(names) > 1:
                        bad_outputs += [sep.join(n.encode() for n in reversed(names)) + b'\n',
                                        good.replace(sep, b',  \n' if spec['columns'] == 1 else b',\n', 1)]
                    for bad in bad_outputs:
                        self.assertFalse(ls_stream.output_matches(env, bad), (row['id'], bad))

    def test_ls_stream_run_case_all_modes(self):
        # Harness integration uses a wide stock-provider case. The selected
        # profile separately requires every narrow/precedence case through cshell.
        row = next(r for r in ls_stream.cases() if r['ls_stream']['columns'] == 4096)
        original = copy.deepcopy(row)
        for mode in ('direct', 'string', 'file', 'stdin'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, row, mode, Path(root), None)
                self.assertEqual(record['verdict'], 'PASS', record)
                self.assertEqual(record['ls_stream_environment']['before'], record['ls_stream_observed'])
                self.assertEqual(record['invocation']['env']['COLUMNS'], '4096')
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])
        self.assertEqual(row, original)

    def test_ls_stream_detects_mutations(self):
        for fault in ('bytes', 'mode', 'link', 'entries', 'empty'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as directory:
                directory = Path(directory)
                row = next(r for r in ls_stream.cases() if r['ls_stream']['graph'] == 'empty')
                env = ls_stream.setup(directory, row)
                root = directory / 'stream'
                if fault == 'bytes':
                    (root / 'd-dir/guard').write_bytes(b'changed')
                elif fault == 'mode':
                    (root / 'c-exec').chmod(0o600)
                elif fault == 'link':
                    (root / 'f-link').unlink()
                    (root / 'f-link').symlink_to('c-exec')
                elif fault == 'empty':
                    (root / 'empty/extra').write_bytes(b'extra')
                else:
                    (root / 'extra').write_bytes(b'extra')
                self.assertTrue(ls_stream.verify(directory, env)[0])

    def test_ls_stream_probe_failure_before_exec(self):
        for probe in ('measurements',):
            with self.subTest(probe=probe), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem_ls_stream.' + probe, side_effect=OSError('injected stream probe failure')), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, next(ls_stream.cases()), 'direct', Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_stream_partial_setup_failure_before_exec(self):
        real_symlink = os.symlink
        def fail_late(target, link, *args, **kwargs):
            link = Path(link)
            if link.name == 'f-link' and link.parent.name == 'stream':
                self.assertTrue((link.parent / 'd-dir/guard').is_file())
                self.assertTrue(stat.S_ISFIFO((link.parent / 'e-fifo').lstat().st_mode))
                raise OSError('injected CSH-125 final-link setup failure')
            return real_symlink(target, link, *args, **kwargs)
        for mode in ('direct', 'string', 'file', 'stdin'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root, \
                    patch('os.symlink', side_effect=fail_late), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, next(ls_stream.cases()), mode, Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_stream_exec_failure_and_timeout_cleanup(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(ls_stream.cases()))

    def test_ls_utf8_matrix_and_all_modes(self):
        rows = list(ls_utf8.cases())
        self.assertEqual(len(rows), 48)
        self.assertEqual(len({r['id'] for r in rows}), 48)
        for row in rows:
            original = copy.deepcopy(row)
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root:
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                      os.defpath, row, mode, Path(root), self.utf8_locale())
                    self.assertEqual(record['verdict'], 'PASS', record)
                    self.assertEqual(record['ls_utf8_environment']['before'], record['ls_utf8_observed'])
                    env = record['invocation']['env']
                    self.assertEqual((env['LC_ALL'], env['LC_CTYPE'], env['LC_COLLATE']), ('', self.utf8_locale(), 'C'))
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])
            self.assertEqual(row, original)

    @staticmethod
    def utf8_locale():
        return 'en_US.UTF-8' if sys.platform == 'darwin' else 'C.UTF-8'

    def test_ls_utf8_literal_oracle_and_corruption(self):
        rows = list(ls_utf8.cases())
        with tempfile.TemporaryDirectory() as root:
            env = ls_utf8.setup(Path(root), rows[0], self.utf8_locale())
            for row in rows:
                spec = row['ls_utf8']
                entries = ls_utf8.expected_entries(env['before'], spec)
                prefix = 'utf8-names/' if spec['graph'] == 'operands' else ''
                suffixes = {'dir-中\n': '/' if spec['style'] != 'plain' else '',
                            'fifo-Ω\t': '|' if spec['style'] == 'F' else '',
                            'exec-𐐀\r': '*' if spec['style'] == 'F' else '',
                            'link-中\x1b': '@' if spec['style'] == 'F' else ''}
                names = [prefix + (n.translate(dict.fromkeys([9, 10, 13, 27, 133, 159], '?'))
                                   if spec['quote'] else n) + suffixes.get(n, '')
                         for n in sorted(ls_utf8.ENTRIES, key=lambda n: n.encode(), reverse=spec['reverse'])]
                self.assertEqual([e['name'] for e in entries], names)
                output = b''.join((str(e['inode']).encode() + b' ' if spec['inode'] else b'')
                                  + e['name'].encode() + b'\n' for e in entries)
                expected = dict(entries=entries)
                self.assertTrue(ls_utf8.output_matches(expected, output))
                for bad in (output[:-1], output + b'extra\n',
                            output.replace('Ω'.encode(), b'??'),
                            output.replace('中'.encode(), b'???'),
                            output.replace('𐐀'.encode(), b'????'),
                            output.replace(b'same-?', b'same-??', 1)):
                    self.assertFalse(ls_utf8.output_matches(expected, bad))
                if spec['quote']:
                    self.assertEqual(names.count(prefix + 'same-?'), 3)
                    self.assertIn(prefix + 'mixed-Ω?中?𐐀', names)
                if spec['inode']:
                    self.assertFalse(ls_utf8.output_matches(expected, output.replace(str(entries[0]['inode']).encode(), b'0', 1)))
                reversed_output = b''.join((str(e['inode']).encode() + b' ' if spec['inode'] else b'')
                                          + e['name'].encode() + b'\n' for e in reversed(entries))
                self.assertFalse(ls_utf8.output_matches(expected, reversed_output))

    def test_ls_utf8_locale_prerequisites_fail_before_provider(self):
        row = next(ls_utf8.cases())
        for value in (None, 'C', 'no-such-csh124-locale'):
            with self.subTest(locale=value), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, row, 'direct', Path(root), value)
                self.assertEqual((record['phase'], record['verdict']), ('setup', 'FAIL'))
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_utf8_probe_failure_and_timeout_cleanup(self):
        row = next(ls_utf8.cases())
        for error in (OSError('injected probe failure'), subprocess.TimeoutExpired('probe', 5)):
            with self.subTest(error=error), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem_ls_utf8.subprocess.run', side_effect=error), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, row, 'direct', Path(root), self.utf8_locale())
                self.assertEqual((record['phase'], record['verdict']), ('setup', 'FAIL'))
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_utf8_detects_mutations(self):
        for fault in ('bytes', 'mode', 'link', 'entries'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as temporary:
                directory = Path(temporary)
                env = ls_utf8.setup(directory, next(ls_utf8.cases()), self.utf8_locale())
                root = directory / 'utf8-names'
                if fault == 'bytes':
                    (root / ls_utf8.DIRECTORY / 'guard').write_bytes(b'changed')
                elif fault == 'mode':
                    (root / ls_utf8.EXECUTABLE).chmod(0o600)
                elif fault == 'link':
                    (root / ls_utf8.LINK).unlink()
                    (root / ls_utf8.LINK).symlink_to(ls_utf8.EXECUTABLE)
                else:
                    (root / 'extra').write_bytes(b'extra')
                self.assertTrue(ls_utf8.verify(directory, env)[0])

    def test_ls_utf8_partial_setup_failure_and_timeout_cleanup(self):
        row = next(ls_utf8.cases())
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(row, self.utf8_locale())
        real_symlink = os.symlink
        for mode in ('direct', 'string', 'file', 'stdin'):
            observed = []
            def fail_late(target, link, *args, **kwargs):
                link = Path(link)
                if link.name == ls_utf8.LINK and link.parent.name == 'utf8-names':
                    self.assertTrue((link.parent / ls_utf8.DIRECTORY / 'guard').is_file())
                    self.assertTrue(stat.S_ISFIFO((link.parent / ls_utf8.FIFO).lstat().st_mode))
                    observed.append(True)
                    raise OSError('injected CSH-124 final-link setup failure')
                return real_symlink(target, link, *args, **kwargs)
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root, \
                    patch('os.symlink', side_effect=fail_late), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}}, os.defpath, row, mode, Path(root), self.utf8_locale())
                self.assertEqual(observed, [True])
                self.assertEqual(record['verdict'], 'FAIL')
                self.assertEqual(record['phase'], 'setup')
                self.assertEqual(record['error'], 'injected CSH-124 final-link setup failure')
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_names_matrix_and_all_modes(self):
        rows = list(ls_names.cases())
        self.assertEqual(len(rows), 48)
        self.assertEqual(len({r['id'] for r in rows}), 48)
        for row in rows:
            original = copy.deepcopy(row)
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root:
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                      os.defpath, row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'PASS', record)
                    self.assertEqual(record['ls_names_environment']['before'], record['ls_names_observed'])
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])
            self.assertEqual(row, original)

    def test_ls_names_literal_oracle_and_corruption(self):
        rows = list(ls_names.cases())
        with tempfile.TemporaryDirectory() as root:
            env = ls_names.setup(Path(root), rows[0])
            for row in rows:
                spec = row['ls_names']
                entries = ls_names.expected_entries(env['before'], spec)
                prefix = 'names/' if spec['graph'] == 'operands' else ''
                suffixes = {'dir\nname': '/' if spec['style'] != 'plain' else '',
                            'fifo\tname': '|' if spec['style'] == 'F' else '',
                            'exec\rname': '*' if spec['style'] == 'F' else '',
                            'link\x1bname': '@' if spec['style'] == 'F' else ''}
                # Literal controls check replacement, including collisions with
                # the authored question mark and preservation of spaces/quotes.
                names = [prefix + (n.translate(dict.fromkeys([*range(1, 32), 127], '?'))
                                   if spec['quote'] else n) + suffixes.get(n, '')
                         for n in sorted(ls_names.ENTRIES, reverse=spec['reverse'])]
                self.assertEqual([e['name'] for e in entries], names)
                self.assertEqual([e['inode'] for e in entries],
                                 [env['before'][n]['inode'] if spec['inode'] else None
                                  for n in sorted(ls_names.ENTRIES, reverse=spec['reverse'])])
                output = b''.join((str(e['inode']).encode() + b' ' if spec['inode'] else b'')
                                  + e['name'].encode() + b'\n' for e in entries)
                expected = dict(entries=entries)
                self.assertTrue(ls_names.output_matches(expected, output))
                for bad in (output[:-1], output + b'extra\n', output.replace(b' space ', b'space'),
                            output.replace(b'control-', b'changed-', 1),
                            output.replace(b'quote', b'"quote', 1)):
                    self.assertFalse(ls_names.output_matches(expected, bad))
                if spec['quote']:
                    self.assertEqual(names.count(prefix + 'control-?'), 33)
                    self.assertFalse(ls_names.output_matches(expected, output.replace(b'control-?', b'control-\t', 1)))
                if spec['inode']:
                    self.assertFalse(ls_names.output_matches(expected, output.replace(str(entries[0]['inode']).encode(), b'0', 1)))

    def test_ls_names_detects_mutations(self):
        for fault in ('bytes', 'mode', 'link', 'entries'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as temporary:
                directory = Path(temporary)
                env = ls_names.setup(directory, next(ls_names.cases()))
                root = directory / 'names'
                if fault == 'bytes':
                    (root / ls_names.DIRECTORY / 'guard').write_bytes(b'changed')
                elif fault == 'mode':
                    (root / ls_names.EXECUTABLE).chmod(0o600)
                elif fault == 'link':
                    (root / ls_names.LINK).unlink()
                    (root / ls_names.LINK).symlink_to(ls_names.EXECUTABLE)
                else:
                    (root / 'extra').write_bytes(b'extra')
                self.assertTrue(ls_names.verify(directory, env)[0])

    def test_ls_names_partial_setup_failure_and_timeout_cleanup(self):
        row = next(ls_names.cases())
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(row)
        real_symlink = os.symlink
        for mode in ('direct', 'string', 'file', 'stdin'):
            observed = []
            def fail_late(target, link, *args, **kwargs):
                link = Path(link)
                if link.name == ls_names.LINK and link.parent.name == 'names':
                    self.assertTrue((link.parent / ls_names.DIRECTORY / 'guard').is_file())
                    self.assertTrue(stat.S_ISFIFO((link.parent / ls_names.FIFO).lstat().st_mode))
                    observed.append(True)
                    raise OSError('injected CSH-122 final-link setup failure')
                return real_symlink(target, link, *args, **kwargs)
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root, \
                    patch('os.symlink', side_effect=fail_late), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}}, os.defpath, row, mode, Path(root), None)
                self.assertEqual(observed, [True])
                self.assertEqual(record['verdict'], 'FAIL')
                self.assertEqual(record['phase'], 'setup')
                self.assertEqual(record['error'], 'injected CSH-122 final-link setup failure')
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_operands_matrix_and_all_modes(self):
        rows = list(ls_operands.cases())
        self.assertEqual(len(rows), 36)
        self.assertEqual(len({r['id'] for r in rows}), 36)
        # Platform ls controls exercise runner wiring. Qualification separately
        # requires every case using the exact selected GNU provider; Darwin's
        # default -i and -H file-link defects are retained in stock audit output.
        controls = {'ls/operands-default-plain-0-0', 'ls/operands-default-F-1-1',
                    'ls/operands-H-plain-0-1', 'ls/operands-L-F-1-0'}
        for row in (r for r in rows if r['id'] in controls):
            original = copy.deepcopy(row)
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root:
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                      os.defpath, row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'PASS', record)
                    self.assertEqual(record['ls_operands_environment']['before'], record['ls_operands_observed'])
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])
            self.assertEqual(row, original)

    def test_ls_operands_oracle_rejects_wrong_grouping_and_following(self):
        rows = list(ls_operands.cases())
        with tempfile.TemporaryDirectory() as temporary:
            env = ls_operands.setup(Path(temporary), rows[0])
            before = env['before']
            for row in rows:
                spec = row['ls_operands']
                expected = ls_operands.expected_output(before, spec)
                dirs = ['mixed/a-directory', 'mixed/b-dir-link', 'mixed/c-empty']
                files = ['mixed/x-fifo', 'mixed/y-file-link', 'mixed/z-file']
                if spec['style'] == 'F':
                    files = ['mixed/x-fifo|', 'mixed/y-file-link' + ('@' if spec['follow'] == 'default' else ''), 'mixed/z-file']
                    if spec['follow'] == 'default':
                        files.insert(0, 'mixed/b-dir-link@')
                        dirs.remove('mixed/b-dir-link')
                if spec['reverse']:
                    dirs.reverse()
                    files.reverse()
                self.assertEqual([e['name'] for e in expected['entries']], files)
                self.assertEqual([s['name'] for s in expected['sections']], dirs)
                for section in expected['sections']:
                    if section['name'] == 'mixed/c-empty':
                        self.assertEqual(section['entries'], [])
                        continue
                    names = ['dir-link', 'file-link', 'leaf', 'nested']
                    if spec['style'] in ('F', 'p'):
                        names[-1] += '/'
                        if spec['follow'] == 'L':
                            names[0] += '/'
                        elif spec['style'] == 'F':
                            names[0] += '@'
                            names[1] += '@'
                    self.assertEqual([e['name'] for e in section['entries']], names[::-1] if spec['reverse'] else names)
                def lines(entries):
                    return b''.join((str(e['inode']).encode() + b' ' if e['inode'] is not None else b'') + e['name'].encode() + b'\n' for e in entries)
                first = lines(expected['entries'])
                blocks = [s['name'].encode() + b':\n' + lines(s['entries']) for s in expected['sections']]
                output = first + b'\n' + b'\n'.join(blocks)
                self.assertTrue(ls_operands.output_matches(expected, output))
                for bad in (output.replace(b'mixed/c-empty:\n', b''), output + b'extra\n',
                            b'\n'.join(blocks) + b'\n' + first,
                            first + b'\n' + b'\n'.join(reversed(blocks)),
                            output.replace(b'leaf\n', b'wrong\n'),
                            output.replace(b'mixed/a-directory:\n', b'mixed/b-dir-link:\n'),
                            output.replace(b'\n\n', b'\n', 1)):
                    self.assertFalse(ls_operands.output_matches(expected, bad), (row['id'], bad))
                if spec['inode']:
                    file_link = next(e for e in expected['entries'] if e['name'].rstrip('@') == 'mixed/y-file-link')
                    target = 'y-file-link' if spec['follow'] == 'default' else 'z-file'
                    self.assertEqual(file_link['inode'], before[target]['inode'])
                    bad = output.replace(str(file_link['inode']).encode(), b'0')
                    self.assertFalse(ls_operands.output_matches(expected, bad))

    def test_ls_operands_detects_mutations(self):
        for fault in ('bytes', 'metadata', 'link', 'entries'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as temporary:
                directory = Path(temporary)
                env = ls_operands.setup(directory, next(ls_operands.cases()))
                root = directory / 'mixed'
                if fault == 'bytes':
                    (root / 'a-directory/nested/guard').write_bytes(b'changed')
                elif fault == 'metadata':
                    (root / 'z-file').chmod(0o400)
                elif fault == 'link':
                    (root / 'b-dir-link').unlink()
                    (root / 'b-dir-link').symlink_to('c-empty')
                else:
                    (root / 'c-empty/extra').write_bytes(b'extra')
                self.assertTrue(ls_operands.verify(directory, env)[0])

    def test_ls_operands_partial_setup_failure_and_timeout_cleanup(self):
        row = next(ls_operands.cases())
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(row)
        real_symlink = os.symlink
        for mode in ('direct', 'string', 'file', 'stdin'):
            observed = []
            def fail_late(target, link, *args, **kwargs):
                link = Path(link)
                if link.name == 'file-link' and link.parent.name == 'a-directory' and link.parent.parent.name == 'mixed':
                    root = link.parent.parent
                    self.assertTrue((root / 'a-directory/nested/guard').is_file())
                    self.assertTrue(stat.S_ISFIFO((root / 'x-fifo').lstat().st_mode))
                    self.assertEqual(os.readlink(root / 'b-dir-link'), 'a-directory')
                    observed.append(True)
                    raise OSError('injected CSH-121 final-link setup failure')
                return real_symlink(target, link, *args, **kwargs)
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root, \
                    patch('os.symlink', side_effect=fail_late), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}}, os.defpath, row, mode, Path(root), None)
                self.assertEqual(observed, [True])
                self.assertEqual(record['verdict'], 'FAIL')
                self.assertEqual(record['phase'], 'setup')
                self.assertEqual(record['error'], 'injected CSH-121 final-link setup failure')
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    @staticmethod
    def recursive_cycle_output(env):
        return b'\n'.join(name.encode() + b':\n' + b''.join(
            (str(e['inode']).encode() + b' ' if e['inode'] is not None else b'') +
            e['name'].encode() + b'\n' for e in section['entries'])
            for name, section in env['sections'].items())

    def test_ls_recursive_cycles_matrix_and_independent_probes(self):
        rows = list(ls_recursive_cycles.cases())
        self.assertEqual(len(rows), 120)
        self.assertEqual(len({r['id'] for r in rows}), 120)
        for row in rows:
            with self.subTest(case=row['id']), tempfile.TemporaryDirectory() as tmp:
                env = ls_recursive_cycles.setup(Path(tmp), row)
                spec = row['ls_recursive_cycles']
                follow = spec['follow'] in ('L', 'HL')
                paths = ['tree', 'tree/branch', 'tree/z-branch', 'z-later']
                if follow:
                    paths += ['tree/a-alias', 'tree/b-alias']
                self.assertEqual(set(env['sections']), {'recursive-cycles/' + p for p in paths})
                before = env['before']
                for name in ('tree/self', 'tree/.hidden-loop', 'tree/branch/up'):
                    self.assertEqual(env['probes'][name]['inode'], before['tree']['inode'])
                    self.assertNotEqual(before[name]['inode'], before['tree']['inode'])
                self.assertEqual(before['tree/a-alias/.']['inode'], before['tree/b-alias/.']['inode'])
                self.assertEqual(before['tree/a-alias/.']['inode'], before['tree/z-branch']['inode'])
                names = ['a-alias', 'b-alias', 'branch', 'file', 'self', 'z-branch']
                if spec['selection'] != 'default':
                    names += ['.hidden-loop']
                if spec['selection'] == 'a':
                    names += ['.', '..']
                names.sort(reverse=spec['reverse'])
                rendered = []
                for n in names:
                    suffix = ''
                    is_link = n in ('a-alias', 'b-alias', 'self', '.hidden-loop')
                    is_dir = n in ('.', '..', 'branch', 'z-branch') or follow and is_link
                    if spec['rendering'] in ('F', 'p') and is_dir:
                        suffix = '/'
                    elif spec['rendering'] == 'F' and is_link:
                        suffix = '@'
                    rendered.append(n + suffix)
                self.assertEqual([e['name'] for e in env['sections']['recursive-cycles/tree']['entries']], rendered)
                output = self.recursive_cycle_output(env)
                self.assertTrue(ls_recursive_cycles.output_matches(env, output))
                self.assertEqual(ls_recursive_cycles.verify(Path(tmp), env)[0], [])

    def test_ls_recursive_cycles_reject_incomplete_or_extra_output(self):
        row = next(r for r in ls_recursive_cycles.cases() if r['id'].endswith('L-a-0-inode'))
        with tempfile.TemporaryDirectory() as tmp:
            env = ls_recursive_cycles.setup(Path(tmp), row)
            output = self.recursive_cycle_output(env)
            blocks = output.split(b'\n\n')
            for bad in (b'\n\n'.join(blocks[:-1]), output + b'\n\n' + blocks[0] + b'\n',
                        output.replace(b'/a-alias:', b'/self:'), output.split(b':\n', 1)[1],
                        output.replace(b' leaf\n', b' other\n'),
                        output.replace(str(env['before']['tree']['inode']).encode() + b' ', b'0 '),
                        output + b'garbage\n'):
                self.assertFalse(ls_recursive_cycles.output_matches(env, bad), bad)

    def test_ls_recursive_cycles_diagnostics_require_exact_cycle_set(self):
        row = next(r for r in ls_recursive_cycles.cases() if r['id'].endswith('L-a-0-plain'))
        paths = ['recursive-cycles/tree/self', 'recursive-cycles/tree/branch/up',
                 'recursive-cycles/tree/.hidden-loop']
        lines = [b'ls: ' + p.encode() + b': not listing already-listed directory\n' for p in paths]
        good = b''.join(lines)
        self.assertTrue(ls_recursive_cycles.diagnostics_match(row, good, '/bin/ls'))
        self.assertTrue(ls_recursive_cycles.diagnostics_match(row, b''.join(reversed(lines)), '/bin/ls'))
        for bad in (b'', b''.join(lines[:-1]), good + lines[0],
                    good.replace(b'/self:', b'/a-alias:'), good.replace(b'not listing', b'cannot stat'),
                    good.replace(b'ls:', b'other:'), good + b'junk\n'):
            self.assertFalse(ls_recursive_cycles.diagnostics_match(row, bad, '/bin/ls'))
        physical = next(ls_recursive_cycles.cases())
        self.assertTrue(ls_recursive_cycles.diagnostics_match(physical, b'', '/bin/ls'))
        self.assertFalse(ls_recursive_cycles.diagnostics_match(physical, good, '/bin/ls'))

    def test_ls_recursive_cycles_run_case_rejects_channel_status_and_mutation_errors(self):
        row = next(r for r in ls_recursive_cycles.cases() if r['id'].endswith('L-a-0-inode'))
        for fault in (None, 'stdout', 'stderr', 'status', 'bytes', 'mode', 'link', 'entries'):
            for mode in ('direct', 'string', 'file', 'stdin'):
                def capture(binary, invocation, cwd, *args, **kwargs):
                    root = cwd / ls_recursive_cycles.ROOT
                    before = ls_recursive_cycles.measurements(root, ls_recursive_cycles.NAMES)
                    env = dict(sections=ls_recursive_cycles.expected_sections(before, row['ls_recursive_cycles']))
                    output = self.recursive_cycle_output(env)
                    diagnostics = b''.join(b'ls: ' + p.encode() + b': not listing already-listed directory\n'
                                           for p in ls_recursive_cycles.cycle_paths(row['ls_recursive_cycles']))
                    if fault == 'bytes':
                        (root / 'guard').write_bytes(b'changed')
                    elif fault == 'mode':
                        (root / 'tree/branch/leaf').chmod(0o400)
                    elif fault == 'link':
                        (root / 'tree/self').unlink()
                        (root / 'tree/self').symlink_to('branch/..')
                    elif fault == 'entries':
                        (root / 'z-later/extra').write_bytes(b'extra')
                    return (0 if fault == 'status' else 2,
                            dict(stdout=output + (b'bad' if fault == 'stdout' else b''),
                                 stderr=b'' if fault == 'stderr' else diagnostics), [])
                with self.subTest(fault=fault, mode=mode), tempfile.TemporaryDirectory() as tmp, \
                        patch('host_filesystem.smoke.capture', side_effect=capture):
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                      os.defpath, row, mode, Path(tmp), None)
                    self.assertEqual(record['verdict'], 'PASS' if fault is None else 'FAIL', record)
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_ls_recursive_cycles_partial_setup_and_bad_probe_cleanup(self):
        row = next(ls_recursive_cycles.cases())
        for failure in ('link', 'probe'):
            for mode in ('direct', 'string', 'file', 'stdin'):
                target = ('host_filesystem_ls_recursive_cycles.os.symlink' if failure == 'link'
                          else 'host_filesystem_ls_recursive_cycles.measurements')
                with self.subTest(failure=failure, mode=mode), tempfile.TemporaryDirectory() as tmp, \
                        patch(target, side_effect=OSError('injected failure')), \
                        patch('host_filesystem.smoke.capture') as capture:
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                      os.defpath, row, mode, Path(tmp), None)
                    self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                    capture.assert_not_called()
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_ls_recursive_cycles_exec_failure_and_timeout_cleanup(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(ls_recursive_cycles.cases()))

    def test_ls_recursive_matrix_and_all_modes(self):
        rows = list(ls_recursive.cases())
        self.assertEqual(len(rows), 48)
        self.assertEqual(len({r['id'] for r in rows}), 48)
        for row in rows:
            original = copy.deepcopy(row)
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root:
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                      os.defpath, row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'PASS', record)
                    self.assertEqual(record['ls_recursive_environment']['before'], record['ls_recursive_observed'])
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])
            self.assertEqual(row, original)

    def test_ls_recursive_oracle_and_output_rejections(self):
        row = next(r for r in ls_recursive.cases() if r['id'].endswith('a-0-1-inode'))
        with tempfile.TemporaryDirectory() as temporary:
            env = ls_recursive.setup(Path(temporary), row)
            expected_paths = ['tree', 'tree/.hidden-dir', 'tree/.hidden-dir/.deep',
                              'tree/branch', 'tree/visible', 'tree/visible/.nested',
                              'tree/alias', 'tree/alias/.nested', 'tree/.hidden-alias',
                              'tree/.hidden-alias/.deep']
            self.assertEqual(set(env['sections']), {'recursion/' + p for p in expected_paths})
            before = env['before']
            self.assertEqual(before['tree/alias/.']['inode'], before['tree/visible']['inode'])
            self.assertNotEqual(before['tree/alias']['inode'], before['tree/alias/.']['inode'])
            self.assertEqual(before['tree/alias/..']['inode'], before['tree']['inode'])
            self.assertEqual([e['name'] for e in env['sections']['recursion/tree']['entries']],
                             ['.', '..', '.hidden', '.hidden-alias', '.hidden-dir', 'alias', 'branch', 'file', 'visible'])
            blocks = [name.encode() + b':\n' + b''.join(
                str(e['inode']).encode() + b' ' + e['name'].encode() + b'\n'
                for e in section['entries']) for name, section in env['sections'].items()]
            output = b'\n'.join(blocks)
            self.assertTrue(ls_recursive.output_matches(env, output))
            self.assertTrue(ls_recursive.output_matches(env, b'\n'.join(reversed(blocks))))
            self.assertTrue(ls_recursive.output_matches(env, output.split(b':\n', 1)[1]))
            for bad in (b'\n'.join(blocks[1:]), output + b'\n' + blocks[0],
                        output.replace(b'recursion/tree/branch:', b'recursion/tree/..:'),
                        output.replace(b' leaf\n', b' wrong\n'),
                        output.replace(b' .\n', b' .extra\n'), output + b'garbage\n'):
                self.assertFalse(ls_recursive.output_matches(env, bad), bad)

    def test_ls_recursive_detects_mutations(self):
        row = next(ls_recursive.cases())
        for fault in ('bytes', 'metadata', 'link', 'entries'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as temporary:
                directory = Path(temporary)
                env = ls_recursive.setup(directory, row)
                root = directory / 'recursion'
                if fault == 'bytes':
                    (root / 'guard').write_bytes(b'outside change\n')
                elif fault == 'metadata':
                    (root / 'tree/visible/leaf').chmod(0o400)
                elif fault == 'link':
                    (root / 'tree/alias').unlink()
                    (root / 'tree/alias').symlink_to('visible/.nested/..')
                else:
                    (root / 'tree/.hidden-dir/extra').write_bytes(b'extra')
                self.assertTrue(ls_recursive.verify(directory, env)[0])

    def test_ls_recursive_setup_failure_and_timeout_cleanup(self):
        row = next(ls_recursive.cases())
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(row)
        for mode in ('direct', 'string', 'file', 'stdin'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem_ls_recursive.os.symlink', side_effect=OSError('injected')), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}}, os.defpath, row, mode, Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL')
                self.assertEqual(record['phase'], 'setup')
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_visibility_matrix_and_all_modes(self):
        rows = list(ls_visibility.cases())
        self.assertEqual(len(rows), 24)
        for row in rows:
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root:
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                      os.defpath, row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'PASS', record)
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_visibility_rejects_output_and_mutation(self):
        row = next(r for r in ls_visibility.cases() if r['id'].endswith('a-0-inode'))
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            env = ls_visibility.setup(root, row)
            self.assertEqual([e['name'] for e in env['entries']],
                             ['.', '..', '.hidden', '.hidden-dir', '.link', 'directory', 'visible'])
            self.assertNotEqual(env['entries'][0]['inode'], env['entries'][1]['inode'])
            output = b''.join(str(e['inode']).encode()+b' '+e['name'].encode()+b'\n' for e in env['entries'])
            self.assertTrue(ls_visibility.output_matches(env, output))
            for bad in (output.split(b'\n', 1)[1], output + b'extra\n', output.replace(b' .\n', b' wrong\n')):
                self.assertFalse(ls_visibility.output_matches(env, bad))
            (root / 'visibility/listing/.hidden').write_bytes(b'changed')
            self.assertTrue(ls_visibility.verify(root, env)[0])

    def test_ls_visibility_setup_failure_and_timeout_cleanup(self):
        row = next(ls_visibility.cases())
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(row)
        with tempfile.TemporaryDirectory() as root, patch('host_filesystem_ls_visibility.os.symlink', side_effect=OSError('injected')), patch('host_filesystem.smoke.capture') as capture:
            record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}}, os.defpath, row, 'direct', Path(root), None)
            self.assertEqual(record['verdict'], 'FAIL')
            capture.assert_not_called()
            self.assertTrue(record['cleanup'])
            self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_sockets_matrix_and_all_modes(self):
        rows = list(ls_sockets.cases())
        self.assertEqual(len(rows), 36)
        self.assertEqual(len({r['id'] for r in rows}), 36)
        for row in rows:
            original = copy.deepcopy(row)
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root, \
                        patch('host_filesystem.smoke.capture', side_effect=self.ls_sockets_capture(row)):
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                      os.defpath, row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'PASS', record)
                    self.assertEqual(record['ls_socket_environment']['before'], record['ls_socket_observed'])
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])
                    self.assertEqual(row, original)
                    json.dumps(record)

    @staticmethod
    def ls_sockets_capture(row, fault=None):
        # Derive the mock from live directory entries and argv, independently
        # of the authored name list and expected_entries oracle.
        def capture(binary, invocation, cwd, *args, **kwargs):
            argv = row['args']
            paths = (sorted(cwd / arg for arg in argv if arg.startswith('sockets/'))
                     if '-d' in argv else sorted((cwd / 'sockets').iterdir()))
            lines = []
            for path in paths:
                info = (path.stat() if '-L' in argv or ('-H' in argv and '-d' in argv) else path.lstat())
                mode = info.st_mode
                suffix = ''
                if '-F' in argv:
                    if stat.S_ISDIR(mode): suffix = '/'
                    elif stat.S_ISSOCK(mode): suffix = '='
                    elif stat.S_ISLNK(mode): suffix = '@'
                    elif mode & 0o111: suffix = '*'
                elif '-p' in argv and stat.S_ISDIR(mode):
                    suffix = '/'
                name = str(path.relative_to(cwd)) if '-d' in argv else path.name
                lines.append((str(info.st_ino) + ' ' if '-i' in argv else '') + name + suffix + '\n')
            output = ''.join(lines).encode()
            if fault == 'inode': output = b'999999' + output
            if fault == 'suffix': output = output.replace(b'link-stream=', b'link-stream@')
            if fault == 'order': output = ''.join(reversed(lines)).encode()
            if fault == 'missing': output = ''.join(lines[1:]).encode()
            if fault == 'extra': output += b'extra\n'
            if fault == 'newline': output = output.rstrip(b'\n')
            if fault == 'bytes': (cwd / 'sockets/regular').write_bytes(b'X' * len(ls_sockets.FILES['regular']))
            if fault == 'mode': (cwd / 'sockets/datagram').chmod(0o600)
            if fault == 'entries': (cwd / 'sockets/directory/extra').touch()
            if fault == 'link':
                (cwd / 'sockets/link-stream').unlink()
                (cwd / 'sockets/link-stream').symlink_to('regular')
            return (1 if fault == 'status' else 0,
                    dict(stdout=output, stderr=b'wrong' if fault == 'stderr' else b''), [])
        return capture

    def test_ls_sockets_reject_bad_output_and_changed_objects(self):
        row = next(r for r in ls_sockets.cases() if r['id'].endswith('F-inode-L-operands'))
        for fault in ('inode', 'suffix', 'order', 'missing', 'extra', 'newline',
                      'bytes', 'mode', 'entries', 'link', 'status', 'stderr'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.smoke.capture', side_effect=self.ls_sockets_capture(row, fault)):
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL', record)
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_sockets_literal_suffix_and_inode_oracle(self):
        row = next(r for r in ls_sockets.cases() if r['id'].endswith('F-inode-H-directory'))
        with tempfile.TemporaryDirectory() as root:
            environment = ls_sockets.setup(Path(root), row)
            before = environment['before']
            entries = {e['name']: e['inode'] for e in environment['entries']}
            self.assertEqual(set(entries), {'datagram=', 'directory/', 'link-datagram@',
                                           'link-stream@', 'regular', 'stream='})
            self.assertEqual(entries['stream='], before['stream']['inode'])
            self.assertEqual(entries['link-stream@'], before['link-stream']['inode'])
            self.assertTrue(stat.S_ISSOCK(before['datagram']['mode']))
            self.assertEqual(stat.S_IMODE(before['datagram']['mode']), 0o700)
            spec = dict(row['ls_sockets'], graph='operands')
            entries = {e['name']: e['inode'] for e in ls_sockets.expected_entries(before, spec)}
            self.assertEqual(entries['sockets/link-stream='], before['stream']['inode'])
            self.assertEqual(entries['sockets/link-datagram='], before['datagram']['inode'])
            self.assertEqual(len(entries), 6)
            for style in ('p', 'plain'):
                entries = ls_sockets.expected_entries(before, dict(spec, style=style, inode=False))
                self.assertTrue(all(e['inode'] is None for e in entries))
                self.assertFalse(any(e['name'].endswith(('*', '@', '=')) for e in entries))
                self.assertEqual(sum(e['name'].endswith('/') for e in entries), 1 if style == 'p' else 0)

    def test_ls_sockets_partial_setup_and_failed_probes_never_execute(self):
        row = next(ls_sockets.cases())
        for target, replacement in (('bind_sockets', OSError('controlled bind setup failure')),
                                    ('os.geteuid', lambda: 0),
                                    ('measurements', OSError('controlled metadata failure'))):
            with self.subTest(target=target), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem_ls_sockets.' + target, side_effect=replacement), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, row, 'direct', Path(root), None)
                capture.assert_not_called()
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'), record)
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_sockets_failed_exec_and_timeout_cleanup(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(ls_sockets.cases()))

    def test_ls_sockets_partial_bind_failure_and_timeout(self):
        row = next(ls_sockets.cases())
        for failure in (OSError('second bind failed'), subprocess.TimeoutExpired('bind', 3)):
            def partial(root):
                (root / 'stream').touch()
                raise failure
            with tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem_ls_sockets.bind_sockets', side_effect=partial), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, row, 'direct', Path(root), None)
                capture.assert_not_called()
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_sockets_bind_child_protocol(self):
        for result in (subprocess.CompletedProcess([], 1, b'', b'failed'),
                       subprocess.CompletedProcess([], 0, b'wrong', b''),
                       subprocess.CompletedProcess([], 0, b'bound-and-closed\n', b'warning')):
            with patch('host_filesystem_ls_sockets.subprocess.run', return_value=result):
                with self.assertRaises(OSError):
                    ls_sockets.bind_sockets(Path('/unused'))
        with tempfile.TemporaryDirectory() as root:
            cwd = Path.cwd()
            # The parent pathname deliberately exceeds either platform sun_path.
            directory = Path(root) / ('x' * 120)
            directory.mkdir()
            ls_sockets.bind_sockets(directory)
            self.assertEqual(Path.cwd(), cwd)
            for name in ls_sockets.SOCKETS:
                self.assertTrue(stat.S_ISSOCK((directory / name).lstat().st_mode))

    def test_ls_sockets_real_bind_timeout_reaps_child(self):
        run = subprocess.run
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root)
            def stalled_bind(argv, **kwargs):
                return run([sys.executable, '-c',
                            "import os,time; open('pid','w').write(str(os.getpid())); time.sleep(10)"],
                           **dict(kwargs, timeout=.2))
            with patch('host_filesystem_ls_sockets.subprocess.run', side_effect=stalled_bind):
                with self.assertRaises(subprocess.TimeoutExpired):
                    ls_sockets.bind_sockets(directory)
            pid = int((directory / 'pid').read_text())
            with self.assertRaises(ProcessLookupError):
                os.kill(pid, 0)

    def test_ls_identity_matrix_and_all_modes(self):
        rows = list(ls_identity.cases())
        self.assertEqual(len(rows), 36)
        self.assertEqual(len({r['id'] for r in rows}), 36)
        for row in rows:
            original = copy.deepcopy(row)
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root, \
                        patch('host_filesystem.smoke.capture', side_effect=self.ls_identity_capture(row)):
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                      os.defpath, row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'PASS', record)
                    self.assertEqual(record['ls_identity_environment']['before'], record['ls_identity_observed'])
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])
                    self.assertEqual(row, original)
                    json.dumps(record)

    @staticmethod
    def ls_identity_capture(row, fault=None):
        # Derive the mock from live directory entries and argv, independently
        # of the authored name list and expected_entries oracle.
        def capture(binary, invocation, cwd, *args, **kwargs):
            argv = row['args']
            paths = (sorted(cwd / arg for arg in argv if arg.startswith('identity/'))
                     if '-d' in argv else sorted((cwd / 'identity').iterdir()))
            lines = []
            for path in paths:
                info = (path.stat() if '-L' in argv or ('-H' in argv and '-d' in argv) else path.lstat())
                mode = info.st_mode
                suffix = ''
                if '-F' in argv:
                    if stat.S_ISDIR(mode): suffix = '/'
                    elif stat.S_ISFIFO(mode): suffix = '|'
                    elif stat.S_ISLNK(mode): suffix = '@'
                    elif mode & 0o111: suffix = '*'
                elif '-p' in argv and stat.S_ISDIR(mode):
                    suffix = '/'
                name = str(path.relative_to(cwd)) if '-d' in argv else path.name
                lines.append((str(info.st_ino) + ' ' if '-i' in argv else '') + name + suffix + '\n')
            output = ''.join(lines).encode()
            if fault == 'inode': output = b'999999' + output
            if fault == 'suffix': output = output.replace(b'link-dir/', b'link-dir@')
            if fault == 'order': output = ''.join(reversed(lines)).encode()
            if fault == 'missing': output = ''.join(lines[1:]).encode()
            if fault == 'extra': output += b'extra\n'
            if fault == 'newline': output = output.rstrip(b'\n')
            if fault == 'bytes': (cwd / 'identity/regular').write_bytes(b'X' * len(ls_identity.FILES['regular']))
            if fault == 'mode': (cwd / 'identity/exec-group').chmod(0o600)
            if fault == 'entries': (cwd / 'identity/directory/extra').touch()
            if fault == 'link':
                (cwd / 'identity/link-file').unlink()
                (cwd / 'identity/link-file').symlink_to('exec-user')
            return (1 if fault == 'status' else 0,
                    dict(stdout=output, stderr=b'wrong' if fault == 'stderr' else b''), [])
        return capture

    def test_ls_identity_reject_bad_output_and_changed_objects(self):
        row = next(r for r in ls_identity.cases() if r['id'].endswith('F-inode-L-operands'))
        for fault in ('inode', 'suffix', 'order', 'missing', 'extra', 'newline',
                      'bytes', 'mode', 'entries', 'link', 'status', 'stderr'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.smoke.capture', side_effect=self.ls_identity_capture(row, fault)):
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL', record)
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_identity_literal_suffix_and_inode_oracle(self):
        row = next(r for r in ls_identity.cases() if r['id'].endswith('F-inode-H-directory'))
        with tempfile.TemporaryDirectory() as root:
            environment = ls_identity.setup(Path(root), row)
            before = environment['before']
            entries = {e['name']: e['inode'] for e in environment['entries']}
            self.assertEqual(set(entries), {'.hidden', 'directory/', 'exec-group*', 'exec-other*',
                                           'exec-user*', 'fifo|', 'hard', 'link-dir@', 'link-exec@',
                                           'link-fifo@', 'link-file@', 'regular'})
            self.assertEqual(entries['regular'], entries['hard'])
            self.assertEqual(entries['link-dir@'], before['link-dir']['inode'])
            spec = dict(row['ls_identity'], graph='operands')
            entries = {e['name']: e['inode'] for e in ls_identity.expected_entries(before, spec)}
            self.assertEqual(entries['identity/link-dir/'], before['directory']['inode'])
            self.assertEqual(entries['identity/link-file'], before['regular']['inode'])
            self.assertEqual(entries['identity/link-exec*'], before['exec-user']['inode'])
            self.assertEqual(entries['identity/link-fifo|'], before['fifo']['inode'])
            self.assertEqual(len(entries), 12)
            for style in ('p', 'plain'):
                entries = ls_identity.expected_entries(before, dict(spec, style=style, inode=False))
                self.assertTrue(all(e['inode'] is None for e in entries))
                self.assertFalse(any(e['name'].endswith(('*', '@', '|')) for e in entries))
                self.assertEqual(sum(e['name'].endswith('/') for e in entries), 2 if style == 'p' else 0)

    def test_ls_identity_partial_setup_and_failed_probes_never_execute(self):
        row = next(ls_identity.cases())
        for target, replacement in (('os.mkfifo', OSError('controlled FIFO setup failure')),
                                    ('os.geteuid', lambda: 0),
                                    ('measurements', OSError('controlled metadata failure'))):
            with self.subTest(target=target), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem_ls_identity.' + target, side_effect=replacement), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, row, 'direct', Path(root), None)
                capture.assert_not_called()
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'), record)
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_identity_failed_exec_and_timeout_cleanup(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(ls_identity.cases()))

    def test_ls_totals_matrix_and_all_modes(self):
        rows = list(ls_totals.cases())
        self.assertEqual(len(rows), 32)
        self.assertEqual(len({r['id'] for r in rows}), 32)
        for row in rows:
            original = copy.deepcopy(row)
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root, \
                        patch('host_filesystem.smoke.capture', side_effect=self.ls_total_capture(row)):
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                      os.defpath, row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'PASS', record)
                    self.assertEqual(record['ls_total_environment']['before'], record['ls_total_observed'])
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])
                    self.assertEqual(row, original)
                    json.dumps(record)

    @staticmethod
    def ls_total_capture(row, fault=None):
        # Independent traversal of actual fixture entries, not expected_sections.
        def capture(binary, invocation, cwd, *args, **kwargs):
            spec = row['ls_totals']
            paths = sorted(set(arg for arg in row['args'] if arg.startswith('totals/')))
            if '-R' in row['args']:
                paths.append('totals/tree/child')
            sections = []
            for path in paths:
                entries = sorted((cwd / path).iterdir())
                entries = [p for p in entries if spec['hidden'] or not p.name.startswith('.')]
                values = [(p.name, (p.stat() if spec['follow'] else p.lstat()).st_blocks) for p in entries]
                total = (sum(b for n, b in values) + 1) // 2
                section = f'{path}:\n' if len(paths) > 1 else ''
                section += f'total {total}\n'
                section += ''.join(f'{(b + 1) // 2} {n}\n' for n, b in values)
                sections.append(section)
            output = '\n'.join(sections).encode()
            if fault == 'total': output = output.replace(b'total ', b'total 999', 1)
            if fault == 'header': output = output.replace(b'totals/tree:', b'totals/wrong:')
            if fault == 'order': output = b'\n'.join(reversed(output.split(b'\n')))
            if fault == 'missing': output = output.replace(b'0 empty\n', b'', 1)
            if fault == 'extra': output += b'0 extra\n'
            if fault == 'newline': output = output.rstrip(b'\n')
            if fault == 'bytes': (cwd / 'totals/tree/regular').write_bytes(b'X' * len(ls_totals.FILES['tree/regular']))
            if fault == 'mode': (cwd / 'totals/tree/empty').chmod(0o777)
            if fault == 'entries': (cwd / 'totals/vacant/extra').touch()
            if fault == 'link':
                (cwd / 'totals/tree/symbol').unlink()
                (cwd / 'totals/tree/symbol').symlink_to('empty')
            return (1 if fault == 'status' else 0,
                    dict(stdout=output, stderr=b'wrong' if fault == 'stderr' else b''), [])
        return capture

    def test_ls_totals_reject_bad_output_and_changed_objects(self):
        row = next(r for r in ls_totals.cases() if r['id'].endswith('hidden-logical-recursive'))
        for fault in ('total', 'header', 'order', 'missing', 'extra', 'newline',
                      'bytes', 'mode', 'entries', 'link', 'status', 'stderr'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.smoke.capture', side_effect=self.ls_total_capture(row, fault)):
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL', record)
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_totals_sum_before_rounding_and_count_each_name(self):
        # Synthetic odd counts exercise arithmetic without claiming the host
        # physically supplies odd 512-byte allocation boundaries.
        before = {name: dict(blocks=0) for name in ls_totals.NAMES}
        before['tree/regular']['blocks'] = before['tree/hard']['blocks'] = 3
        before['tree/symbol']['blocks'] = 1
        before['tree/.hidden']['blocks'] = 5
        before['tree/child/leaf']['blocks'] = 99
        before['tree']['blocks'] = 99
        spec = dict(graph='single', hidden=False, follow=False)
        section = ls_totals.expected_sections(before, spec)[0]
        self.assertEqual(section['total'], 4)  # ceil((3+3+1)/2), not 2+2+1
        self.assertEqual(section['entries'], [('child', 0), ('empty', 0), ('fifo', 0),
                                             ('hard', 2), ('regular', 2), ('symbol', 1)])
        spec['hidden'] = True
        self.assertEqual(ls_totals.expected_sections(before, spec)[0]['total'], 6)
        spec['follow'] = True
        self.assertEqual(ls_totals.expected_sections(before, spec)[0]['total'], 7)
        recursive = ls_totals.expected_sections(before, dict(spec, graph='recursive'))
        environment = dict(sections=recursive)
        output = b''
        for index, section in enumerate(recursive):
            if index: output += b'\n'
            output += (section['directory'] + ':\n' + f"total {section['total']}\n").encode()
            output += b''.join(f'{count} {name}\n'.encode() for name, count in section['entries'])
        self.assertTrue(ls_totals.output_matches(environment, output))
        self.assertTrue(ls_totals.output_matches(environment, output.removeprefix(b'totals/tree:\n')))
        self.assertFalse(ls_totals.output_matches(environment, output.replace(b'totals/tree/child:\n', b'')))
        empty = ls_totals.expected_sections(before, dict(spec, graph='empty'))
        self.assertTrue(ls_totals.output_matches(dict(sections=empty), b'total 0\n'))
        self.assertFalse(ls_totals.output_matches(dict(sections=empty), b''))

    def test_ls_totals_partial_setup_and_failed_probes_never_execute(self):
        row = next(ls_totals.cases())
        for target, replacement in (('os.mkfifo', OSError('controlled FIFO setup failure')),
                                    ('os.geteuid', lambda: 0),
                                    ('measurements', OSError('controlled metadata failure'))):
            with self.subTest(target=target), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem_ls_totals.' + target, side_effect=replacement), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, row, 'direct', Path(root), None)
                capture.assert_not_called()
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'), record)
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_totals_failed_exec_and_timeout_cleanup(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(ls_totals.cases()))

    def test_ls_blocks_matrix_and_all_modes(self):
        rows = list(ls_blocks.cases())
        self.assertEqual(len(rows), 20)
        self.assertEqual(len({r['id'] for r in rows}), 20)
        # Use a synthetic capture to validate the harness independently of stock
        # ls (Darwin's -H allocation defect must remain a provider failure).
        for row in rows:
            original = copy.deepcopy(row)
            for mode in ('direct', 'string', 'file', 'stdin'):
                def capture(binary, invocation, cwd, *args, **kwargs):
                    output = b''
                    for name in row['ls_blocks']['names']:
                        path = cwd / 'blocks' / name
                        info = path.stat() if row['ls_blocks']['follow'] else path.lstat()
                        output += f'{(info.st_blocks + 1) // 2} blocks/{name}\n'.encode()
                    return 0, dict(stdout=output, stderr=b''), []
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root, \
                        patch('host_filesystem.smoke.capture', side_effect=capture):
                    record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                      os.defpath, row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'PASS', record)
                    self.assertEqual(record['ls_block_environment']['before'], record['ls_block_observed'])
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])
                    self.assertEqual(row, original)
                    json.dumps(record)

    def test_ls_blocks_reject_wrong_counts_order_and_channels(self):
        row = next(r for r in ls_blocks.cases() if r['id'].endswith('multiple'))
        for fault in ('count', 'order', 'duplicate', 'missing', 'total', 'stderr', 'status',
                      'bytes', 'inode', 'mode', 'link', 'entries', 'size'):
            def capture(binary, invocation, cwd, *args, **kwargs):
                root = cwd / 'blocks'
                lines = [f'{((root / n).lstat().st_blocks + 1) // 2} blocks/{n}\n'.encode()
                         for n in row['ls_blocks']['names']]
                if fault == 'count': lines[0] = b'999999 blocks/directory\n'
                if fault == 'order': lines.reverse()
                if fault == 'duplicate': lines.append(lines[0])
                if fault == 'missing': lines.pop()
                if fault == 'total': lines.insert(0, b'total 99\n')
                if fault == 'bytes': (root / 'regular').write_bytes(b'X' * len(ls_blocks.CONTENT))
                if fault == 'inode':
                    (root / 'empty').rename(cwd / 'saved')
                    (root / 'empty').touch()
                if fault == 'mode': (root / 'regular').chmod(0o777)
                if fault == 'link':
                    (root / 'symbol').unlink()
                    (root / 'symbol').symlink_to('missing')
                if fault == 'entries': (root / 'directory/extra').touch()
                if fault == 'size': (root / 'sparse').write_bytes(b'X')
                return (1 if fault == 'status' else 0,
                        dict(stdout=b''.join(lines), stderr=b'wrong' if fault == 'stderr' else b''), [])
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.smoke.capture', side_effect=capture):
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL', record)
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_blocks_independent_rounding_oracle(self):
        # Odd 512-byte counts may not occur on the actual filesystem. Exercise
        # the ceil rule separately without claiming that physical boundary.
        row = next(ls_blocks.cases())
        real_measure = ls_blocks.measurements
        def measure(root, names):
            values = real_measure(root, names)
            values['empty']['blocks'] = 3
            return values
        with tempfile.TemporaryDirectory() as root, patch.object(ls_blocks, 'measurements', side_effect=measure):
            environment = ls_blocks.setup(Path(root), row)
            self.assertEqual(environment['expected'], [('empty', 2)])
            self.assertTrue(ls_blocks.output_matches(environment, b'  2 blocks/empty\n'))
            for output in (b'1 blocks/empty\n', b'3 blocks/empty\n', b'2 blocks/empty',
                           b'2 blocks/empty\nextra\n', b'2 blocks/empty\r\n'):
                self.assertFalse(ls_blocks.output_matches(environment, output))

    def test_ls_blocks_partial_setup_and_failed_probes_never_execute(self):
        row = next(ls_blocks.cases())
        for target, replacement in (('os.mkfifo', OSError('controlled FIFO setup failure')),
                                    ('os.geteuid', lambda: 0),
                                    ('measurements', OSError('controlled metadata failure'))):
            with self.subTest(target=target), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem_ls_blocks.' + target, side_effect=replacement), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}},
                                  os.defpath, row, 'direct', Path(root), None)
                capture.assert_not_called()
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'), record)
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_ls_blocks_failed_exec_and_timeout_cleanup(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(ls_blocks.cases()))

    def test_touch_objects_matrix_and_all_modes(self):
        rows = list(touch_objects.cases())
        self.assertEqual(len(rows), 28)
        self.assertEqual(len({r['id'] for r in rows}), 28)
        self.assertEqual(sum(r['status'] == 'nonzero' for r in rows), 8)
        for row in rows:
            original = copy.deepcopy(row)
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root:
                    record = run_case(Path('/bin/sh'), {'touch': {'path': '/usr/bin/touch'}},
                                      os.defpath, row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'PASS', record)
                    self.assertEqual(record['touch_object_environment']['errno'], row['touch_objects']['errno'])
                    self.assertEqual(record['touch_object_observed']['errno'], row['touch_objects']['errno'])
                    self.assertEqual(record['touch_exec']['phase'], 'exec')
                    json.dumps(record)
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])
                    self.assertEqual(row, original)

    def test_touch_objects_corrupt_effects_and_channels_are_rejected(self):
        from smoke import capture as real_capture
        for boundary in ('directory-chain', 'fifo-hard', 'not-directory', 'symlink-loop'):
            row = next(r for r in touch_objects.cases() if r['touch_objects']['boundary'] == boundary
                       and r['id'].endswith('-access'))
            for fault in ('selected', 'unselected', 'identity', 'mode', 'nlink', 'content',
                          'link', 'link-mtime', 'child', 'stdout', 'stderr', 'status'):
                def capture(binary, invocation, cwd, *args, **kw):
                    status, output, errors = real_capture(binary, invocation, cwd, *args, **kw)
                    path = cwd / 'last'
                    if fault in ('selected', 'unselected'):
                        info = path.stat()
                        stamps = (touch_objects.BASELINE[0], info.st_mtime_ns) if fault == 'selected' else (info.st_atime_ns, 0)
                        os.utime(path, ns=stamps)
                    elif fault == 'identity':
                        path.rename(cwd / 'saved')
                        path.write_bytes(touch_objects.CONTENT)
                        path.chmod(0o640)
                        os.utime(path, ns=row['touch_objects']['target_ns'])
                    elif fault == 'mode':
                        (cwd / 'object').chmod(0o600)
                    elif fault == 'nlink':
                        os.link(path, cwd / 'extra')
                    elif fault == 'content':
                        path.write_bytes(b'corrupt bytes')
                        os.utime(path, ns=row['touch_objects']['target_ns'])
                    elif fault == 'link':
                        (cwd / 'object-chain').unlink()
                        (cwd / 'object-chain').symlink_to('obstruction')
                    elif fault == 'link-mtime':
                        os.utime(cwd / 'object-chain', ns=(0, 0), follow_symlinks=False)
                    elif fault == 'child':
                        if boundary == 'directory-chain':
                            (cwd / 'object/extra').write_bytes(b'unexpected')
                        else:
                            os.utime(cwd / 'obstruction', ns=(0, 0))
                    elif fault == 'status':
                        status = 0 if status else 1
                    else:
                        output[fault] = b'' if output[fault] else b'unexpected'
                    return status, output, errors
                with self.subTest(boundary=boundary, fault=fault), tempfile.TemporaryDirectory() as root, \
                        patch('host_filesystem.smoke.capture', side_effect=capture):
                    record = run_case(Path('/bin/sh'), {'touch': {'path': '/usr/bin/touch'}},
                                      os.defpath, row, 'direct', Path(root), None)
                    self.assertEqual(record['verdict'], 'FAIL', record)
                    self.assertTrue(record['cleanup'], record)
                    self.assertEqual(list(Path(root).iterdir()), [])

    def test_touch_objects_unproved_setup_and_partial_failure(self):
        row = next(touch_objects.cases())
        real_setup = touch_objects.setup
        def partial(directory, row):
            real_setup(directory, row)
            raise OSError('controlled error after graph creation')
        for target, replacement in (('setup', partial), ('os.utime', lambda *a, **k: None)):
            with self.subTest(target=target), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem_touch_objects.' + target, side_effect=replacement), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'touch': {'path': '/usr/bin/touch'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])
        for observed in (None, errno.EIO):
            with patch.object(Path, 'stat', side_effect=OSError(observed, 'wrong error') if observed else None):
                with self.assertRaises(OSError):
                    touch_objects.namespace_probe(Path('unused'), errno.ELOOP)

    def test_touch_objects_dispatch_marker_is_required(self):
        from smoke import capture as real_capture
        row = next(r for r in touch_objects.cases() if r['touch_objects']['errno'])
        for fault in ('missing', 'malformed', 'provider', 'euid', 'phase'):
            def capture(binary, invocation, cwd, *args, **kw):
                result = real_capture(binary, invocation, cwd, *args, **kw)
                marker = cwd / '.touch-exec.json'
                value = json.loads(marker.read_text())
                if fault == 'missing':
                    marker.unlink()
                elif fault == 'malformed':
                    marker.write_text('{')
                else:
                    value[fault] = 'wrong'
                    marker.write_text(json.dumps(value))
                return result
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.smoke.capture', side_effect=capture):
                record = run_case(Path('/bin/sh'), {'touch': {'path': '/usr/bin/touch'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL', record)
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_touch_objects_cleanup_does_not_follow_replacement_link(self):
        row = next(touch_objects.cases())
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as outside:
            root, outside = Path(root), Path(outside)
            outside.chmod(0o751)
            (root / 'object').symlink_to(outside)
            touch_objects.restore(root, row)
            self.assertEqual(stat.S_IMODE(outside.stat().st_mode), 0o751)

    def test_touch_objects_failed_exec_and_timeout_cleanup(self):
        for boundary in ('directory', 'fifo', 'not-directory', 'symlink-loop'):
            row = next(r for r in touch_objects.cases() if r['touch_objects']['boundary'] == boundary)
            self.check_fixture_exec_failure_and_timeout_clean_all_modes(row)

    def test_touch_current_matrix_and_all_modes(self):
        rows = list(touch_current.cases())
        self.assertEqual(len(rows), 60)
        self.assertEqual(len({r['id'] for r in rows}), 60)
        for row in rows:
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root:
                    record = run_case(Path('/bin/sh'), {'touch': {'path': '/usr/bin/touch'}},
                                      os.defpath, row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'PASS', record)
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])
                    self.assertEqual(record['touch_current_exec']['probe_mode'], row['touch_current']['created_mode'])
                    json.dumps(record)

    def test_touch_current_corruption_is_rejected(self):
        from smoke import capture as real_capture
        for boundary in ('existing', 'create', 'no-create', 'fixed-create', 'reference-create'):
            row = next(r for r in touch_current.cases()
                       if r['touch_current']['boundary'] == boundary and r['touch_current']['access']
                       and not r['touch_current']['modify'])
            for fault in ('selected', 'unselected', 'inode', 'content', 'mode', 'nlink',
                          'reference', 'target', 'stdout', 'stderr', 'status'):
                def capture(binary, invocation, cwd, *args, **kw):
                    status, output, errors = real_capture(binary, invocation, cwd, *args, **kw)
                    path = cwd / 'first'
                    if fault in ('selected', 'unselected'):
                        info = path.stat()
                        stamps = (touch_current.BASELINE[0], info.st_mtime_ns) if fault == 'selected' else (info.st_atime_ns, 0)
                        os.utime(path, ns=stamps)
                    elif fault == 'inode':
                        path.rename(cwd / 'saved')
                        path.write_bytes(touch_current.CONTENT)
                    elif fault == 'content':
                        path.write_bytes(b'changed')
                    elif fault == 'mode':
                        path.chmod(0o600)
                    elif fault == 'nlink':
                        os.link(path, cwd / 'extra')
                    elif fault == 'reference':
                        os.utime(cwd / 'reference', ns=(0, 0))
                    elif fault == 'target':
                        if boundary == 'no-create':
                            (cwd / 'target').touch()
                        else:
                            (cwd / 'target').unlink()
                    elif fault == 'status':
                        status = 1
                    else:
                        output[fault] = b'unexpected'
                    return status, output, errors
                with self.subTest(boundary=boundary, fault=fault), tempfile.TemporaryDirectory() as root, \
                        patch('host_filesystem.smoke.capture', side_effect=capture):
                    record = run_case(Path('/bin/sh'), {'touch': {'path': '/usr/bin/touch'}},
                                      os.defpath, row, 'direct', Path(root), None)
                    self.assertEqual(record['verdict'], 'FAIL', record)
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])

    def test_touch_current_markers_and_clock_bounds(self):
        from smoke import capture as real_capture
        row = next(touch_current.cases())
        for fault in ('missing', 'malformed', 'phase', 'provider', 'euid', 'observed_mask', 'probe_mode'):
            def capture(binary, invocation, cwd, *args, **kw):
                result = real_capture(binary, invocation, cwd, *args, **kw)
                path = cwd / '.touch-current-exec.json'
                marker = json.loads(path.read_text())
                if fault == 'missing':
                    path.unlink()
                elif fault == 'malformed':
                    path.write_text('{')
                else:
                    marker[fault] = 'wrong'
                    path.write_text(json.dumps(marker))
                return result
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.smoke.capture', side_effect=capture):
                record = run_case(Path('/bin/sh'), {'touch': {'path': '/usr/bin/touch'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL', record)
                self.assertTrue(record['cleanup'])
        for end in (dict(realtime_ns=0, monotonic_ns=2),
                    dict(realtime_ns=3000000001, monotonic_ns=2)):
            with tempfile.TemporaryDirectory() as root, \
                    patch.object(touch_current, 'clock', side_effect=[dict(realtime_ns=1, monotonic_ns=1), end]):
                record = run_case(Path('/bin/sh'), {'touch': {'path': '/usr/bin/touch'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertIn('touch clock interval moved or is invalid', record['errors'])
                self.assertTrue(record['cleanup'])

    def test_touch_current_unproved_setup_is_rejected(self):
        row = next(touch_current.cases())
        with tempfile.TemporaryDirectory() as root, \
                patch.object(touch_current.os, 'utime'), \
                patch('host_filesystem.smoke.capture') as capture:
            record = run_case(Path('/bin/sh'), {'touch': {'path': '/usr/bin/touch'}},
                              os.defpath, row, 'direct', Path(root), None)
            self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
            capture.assert_not_called()
            self.assertTrue(record['cleanup'])
        row['touch_current']['mask'] = 1
        with tempfile.TemporaryDirectory() as root:
            record = run_case(Path('/bin/sh'), {'touch': {'path': '/usr/bin/touch'}},
                              os.defpath, row, 'direct', Path(root), None)
            self.assertEqual(record['verdict'], 'FAIL', record)
            self.assertEqual(record['touch_current_exec']['phase'], 'setup-error')
            self.assertTrue(record['cleanup'])

    def test_touch_current_partial_setup_exec_and_timeout_cleanup(self):
        row = next(touch_current.cases())
        real = touch_current.setup
        def fail(directory, row):
            real(directory, row)
            raise OSError('controlled setup failure')
        with tempfile.TemporaryDirectory() as root, \
                patch.object(touch_current, 'setup', side_effect=fail), \
                patch('host_filesystem.smoke.capture') as capture:
            record = run_case(Path('/bin/sh'), {'touch': {'path': '/usr/bin/touch'}},
                              os.defpath, row, 'direct', Path(root), None)
            self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
            capture.assert_not_called()
            self.assertTrue(record['cleanup'])
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(row)
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(
            next(r for r in touch_current.cases() if r['touch_current']['boundary'] == 'create'))

    def test_touch_permission_matrix_and_all_modes(self):
        rows = list(touch_permissions.cases())
        self.assertEqual(len(rows), 20)
        self.assertEqual(sum(r['status'] == 0 for r in rows), 8)
        for row in rows:
            original = copy.deepcopy(row)
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root:
                    record = run_case(Path('/bin/sh'), {'touch': {'path': '/usr/bin/touch'}},
                                      os.defpath, row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'PASS', record)
                    self.assertEqual(record['touch_permission_armed']['errno'], errno.EACCES)
                    self.assertEqual(record['touch_permission_environment']['write_errno'], errno.EACCES)
                    self.assertEqual(record['touch_permission_observed']['armed_mode'], row['touch_permission']['mode'])
                    json.dumps(record)
                    self.assertEqual(row, original)
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])

    def test_touch_permission_corruption_is_rejected(self):
        from smoke import capture as real_capture
        for boundary in ('search-existing', 'owner-no-write'):
            row = next(r for r in touch_permissions.cases() if r['touch_permission']['boundary'] == boundary)
            for fault in ('timestamp', 'identity', 'content', 'mode', 'nlink', 'guard', 'stdout', 'stderr', 'status'):
                def capture(binary, invocation, cwd, *args, **kw):
                    status, output, errors = real_capture(binary, invocation, cwd, *args, **kw)
                    path = cwd / 'last'
                    if fault == 'timestamp':
                        os.utime(path, ns=touch_permissions.BASELINE)
                    elif fault == 'identity':
                        path.rename(cwd / 'saved')
                        path.write_bytes(touch_permissions.CONTENT)
                        path.chmod(0o400)
                        os.utime(path, ns=row['touch_permission']['target_ns'])
                    elif fault == 'content':
                        path.chmod(0o600)
                        path.write_bytes(b'changed')
                        path.chmod(0o400)
                        os.utime(path, ns=row['touch_permission']['target_ns'])
                    elif fault == 'mode':
                        path.chmod(0o600)
                    elif fault == 'nlink':
                        os.link(path, cwd / 'extra')
                    elif fault == 'guard':
                        (cwd / 'guard').chmod(0o700)
                    elif fault == 'status':
                        status = 0 if status else 1
                    else:
                        output[fault] = b'' if output[fault] else b'unexpected'
                    return status, output, errors
                with self.subTest(boundary=boundary, fault=fault), tempfile.TemporaryDirectory() as root, \
                        patch('host_filesystem.smoke.capture', side_effect=capture):
                    record = run_case(Path('/bin/sh'), {'touch': {'path': '/usr/bin/touch'}},
                                      os.defpath, row, 'direct', Path(root), None)
                    self.assertEqual(record['verdict'], 'FAIL', record)
                    self.assertTrue(record['cleanup'], record)
                    self.assertEqual(list(Path(root).iterdir()), [])

    def test_touch_permission_unproved_denials_and_partial_setup(self):
        row = next(r for r in touch_permissions.cases() if r['touch_permission']['boundary'] == 'create-denied')
        real = touch_permissions.write_open
        for error in (None, OSError(errno.EIO, 'controlled error')):
            def probe(path, create=False):
                if create:
                    if error:
                        raise error
                    return None
                return real(path, create)
            with tempfile.TemporaryDirectory() as root, \
                    patch.object(touch_permissions, 'write_open', side_effect=probe), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'touch': {'path': '/usr/bin/touch'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'), record)
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])
        real_arm = touch_permissions.arm
        def fail(directory, row):
            real_arm(directory, row)
            raise OSError('controlled failure after arming')
        with tempfile.TemporaryDirectory() as root, \
                patch.object(touch_permissions, 'arm', side_effect=fail), \
                patch('host_filesystem.smoke.capture') as capture:
            record = run_case(Path('/bin/sh'), {'touch': {'path': '/usr/bin/touch'}},
                              os.defpath, row, 'direct', Path(root), None)
            self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
            capture.assert_not_called()
            self.assertTrue(record['cleanup'])
            self.assertEqual(list(Path(root).iterdir()), [])

    def test_touch_permission_failed_exec_timeout_and_safe_cleanup(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(touch_permissions.cases()))
        row = next(r for r in touch_permissions.cases() if r['touch_permission']['boundary'] == 'no-create')
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(row)
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as outside:
            root, outside = Path(root), Path(outside)
            outside.chmod(0o751)
            (root / 'guard').symlink_to(outside)
            touch_permissions.restore(root, row)
            self.assertEqual(stat.S_IMODE(outside.stat().st_mode), 0o751)

    def test_link_permission_matrix_and_all_modes(self):
        rows = list(link_permissions.cases())
        self.assertEqual(len(rows), 21)
        self.assertEqual(len({r['id'] for r in rows}), 21)
        self.assertEqual(sum(r['status'] == 0 for r in rows), 3)
        for row in rows:
            for mode in ('direct', 'string', 'file', 'stdin'):
                with self.subTest(case=row['id'], mode=mode), tempfile.TemporaryDirectory() as root:
                    record = run_case(Path('/bin/sh'), {'ln': {'path': '/bin/ln'}},
                                      os.defpath, row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'PASS', record)
                    marker = record['link_permission_environment']
                    self.assertEqual(marker['errno'], errno.EACCES)
                    self.assertEqual(marker['mode'], row['link_permission']['mode'])
                    self.assertEqual(len(marker['probes']), 1 if row['link_permission']['source'] else 2)
                    json.dumps(record)
                    self.assertTrue(record['cleanup'])
                    self.assertEqual(list(Path(root).iterdir()), [])

    def test_touch_permission_dispatch_marker_is_required(self):
        from smoke import capture as real_capture
        row = next(touch_permissions.cases())
        for fault in ('missing', 'malformed', 'provider', 'identity', 'phase'):
            def capture(binary, invocation, cwd, *args, **kw):
                result = real_capture(binary, invocation, cwd, *args, **kw)
                marker = cwd / '.touch-exec.json'
                value = json.loads(marker.read_text())
                if fault == 'missing':
                    marker.unlink()
                elif fault == 'malformed':
                    marker.write_text('{')
                else:
                    value[{'identity': 'euid'}.get(fault, fault)] = 'wrong'
                    marker.write_text(json.dumps(value))
                return result
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.smoke.capture', side_effect=capture):
                record = run_case(Path('/bin/sh'), {'touch': {'path': '/usr/bin/touch'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL', record)
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_link_permission_dispatch_marker_is_required(self):
        from smoke import capture as real_capture
        row = next(r for r in link_permissions.cases() if r['id'] == 'ln/link-permission-write-hard-file')
        for fault in ('missing', 'malformed', 'provider', 'identity', 'phase'):
            def capture(binary, invocation, cwd, *args, **kw):
                result = real_capture(binary, invocation, cwd, *args, **kw)
                marker = cwd / '.link-exec.json'
                value = json.loads(marker.read_text())
                if fault == 'missing':
                    marker.unlink()
                elif fault == 'malformed':
                    marker.write_text('{')
                else:
                    value[{'identity': 'euid'}.get(fault, fault)] = 'wrong'
                    marker.write_text(json.dumps(value))
                return result
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.smoke.capture', side_effect=capture):
                record = run_case(Path('/bin/sh'), {'ln': {'path': '/bin/ln'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL', record)
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_link_permission_oracle_rejects_corruption(self):
        from smoke import capture as real_capture
        row = next(r for r in link_permissions.cases() if r['id'] == 'ln/link-permission-write-hard-link')
        original = copy.deepcopy(row)
        for fault in ('removed', 'identity', 'content', 'mode', 'nlink', 'stdout', 'stderr', 'status'):
            def capture(binary, invocation, cwd, *args, **kw):
                status, output, errors = real_capture(binary, invocation, cwd, *args, **kw)
                if fault in ('removed', 'identity'):
                    (cwd / 'targets').chmod(0o700)
                    (cwd / 'targets/first').rename(cwd / 'saved')
                    if fault == 'identity':
                        (cwd / 'targets/first').symlink_to('../referent')
                    (cwd / 'targets').chmod(0o500)
                elif fault == 'content':
                    (cwd / 'referent').write_bytes(b'changed')
                elif fault == 'mode':
                    (cwd / 'targets').chmod(0o700)
                elif fault == 'nlink':
                    os.link(cwd / 'sources/first', cwd / 'extra')
                elif fault == 'status':
                    status = 0
                else:
                    output[fault] = b'unexpected' if fault == 'stdout' else b''
                return status, output, errors
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.smoke.capture', side_effect=capture):
                record = run_case(Path('/bin/sh'), {'ln': {'path': '/bin/ln'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL', record)
                self.assertTrue(record['cleanup'], record)
                self.assertEqual(list(Path(root).iterdir()), [])
                self.assertEqual(row, original)

    def test_link_permission_unproved_denial_prevents_dispatch(self):
        for row in (r for r in link_permissions.cases() if r['id'] in (
                'ln/link-permission-source-L', 'ln/link-permission-write-hard-file',
                'ln/link-permission-search-symbolic-fifo')):
            for error in (None, OSError(errno.EIO, 'controlled probe error')):
                target = 'os.symlink' if row['link_permission']['symbolic'] else 'os.link'
                real = os.symlink if row['link_permission']['symbolic'] else os.link
                def probe(source, destination, *args, **kwargs):
                    if Path(destination).name in ('.link-probe', '.create-probe'):
                        if error:
                            raise error
                        return None
                    return real(source, destination, *args, **kwargs)
                with self.subTest(case=row['id'], error=error), tempfile.TemporaryDirectory() as root, \
                        patch(target, side_effect=probe), patch('host_filesystem.smoke.capture') as capture:
                    record = run_case(Path('/bin/sh'), {'ln': {'path': '/bin/ln'}},
                                      os.defpath, row, 'direct', Path(root), None)
                    self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'), record)
                    capture.assert_not_called()
                    self.assertTrue(record['cleanup'], record)
                    self.assertEqual(list(Path(root).iterdir()), [])

    def test_link_permission_unlink_and_partial_setup_failures(self):
        row = next(r for r in link_permissions.cases() if r['id'] == 'ln/link-permission-write-hard-file')
        real = Path.unlink
        for error in (None, OSError(errno.EIO, 'controlled unlink error')):
            def unlink(path, *args, **kwargs):
                if path.name == '.unlink-probe' and stat.S_IMODE(path.parent.stat().st_mode) == 0o500:
                    if error:
                        raise error
                    return None
                return real(path, *args, **kwargs)
            with tempfile.TemporaryDirectory() as root, patch.object(Path, 'unlink', unlink), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ln': {'path': '/bin/ln'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'), record)
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])
        original = link_permissions.arm
        def fail(directory, row):
            original(directory, row)
            raise OSError('controlled failure after arming')
        with tempfile.TemporaryDirectory() as root, \
                patch('host_filesystem.link_permissions.arm', side_effect=fail), \
                patch('host_filesystem.smoke.capture') as capture:
            record = run_case(Path('/bin/sh'), {'ln': {'path': '/bin/ln'}},
                              os.defpath, row, 'direct', Path(root), None)
            self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
            capture.assert_not_called()
            self.assertTrue(record['cleanup'])
            self.assertEqual(list(Path(root).iterdir()), [])

    def test_link_permission_failure_timeout_and_symlink_cleanup(self):
        for name in ('source-L', 'write-hard-fifo', 'search-symbolic-file'):
            row = next(r for r in link_permissions.cases() if r['id'] == 'ln/link-permission-' + name)
            self.check_fixture_exec_failure_and_timeout_clean_all_modes(row)
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as outside:
            root, outside = Path(root), Path(outside)
            outside.chmod(0o751)
            (root / 'targets').symlink_to(outside)
            link_permissions.restore(root, row)
            self.assertEqual(stat.S_IMODE(outside.stat().st_mode), 0o751)

    def test_link_graph_matrix(self):
        rows = list(link_graphs.cases())
        self.assertEqual(len(rows), 29)
        self.assertEqual(len({r['id'] for r in rows}), 29)
        for row in rows:
            self.assertEqual(row['ticket'], 'CSH-110')
            self.assertEqual(row['stdout'], b'')
            self.assertNotIn('gap', row)
        lookup = {r['id']: r for r in rows}
        self.assertEqual(lookup['ln/link-graph-sym-LP']['effects']['targets/sym']['same_lstat'], 'sources/sym')
        self.assertEqual(lookup['ln/link-graph-sym-PL']['effects']['targets/sym']['same_lstat'], 'sources/first')
        self.assertEqual(lookup['ln/link-graph-broken-L']['effects']['targets/broken'], {'type': 'absent'})
        self.assertEqual(lookup['ln/link-graph-same-entry-symbolic']['effects']['targets/middle']['content'], b'keep\n')

    def test_link_graph_oracle_rejects_corruption(self):
        from smoke import capture as real_capture
        row = next(r for r in link_graphs.cases() if r['id'] == 'ln/link-graph-collision-link-force')
        original = copy.deepcopy(row)
        for fault in ('copy', 'content', 'identity', 'mode', 'referent', 'alias', 'status', 'stdout', 'stderr'):
            def capture(binary, invocation, cwd, *args, **kw):
                status, output, errors = real_capture(binary, invocation, cwd, *args, **kw)
                if fault == 'copy':
                    (cwd / 'targets/middle').unlink()
                    (cwd / 'targets/middle').write_bytes(b'middle\n')
                    (cwd / 'targets/middle').chmod(0o600)
                elif fault == 'content':
                    (cwd / 'sources/middle').write_bytes(b'changed\n')
                elif fault == 'identity':
                    (cwd / 'referent').rename(cwd / 'saved')
                    (cwd / 'referent').write_bytes(b'untouched\n')
                    (cwd / 'referent').chmod(0o600)
                elif fault == 'mode':
                    (cwd / 'targets').chmod(0o755)
                elif fault == 'referent':
                    (cwd / 'referent').write_bytes(b'changed\n')
                elif fault == 'alias':
                    (cwd / 'target-alias').unlink()
                    (cwd / 'target-alias').symlink_to('sources')
                elif fault == 'status':
                    status = 1
                else:
                    output[fault] = b'unexpected'
                return status, output, errors
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.smoke.capture', side_effect=capture):
                record = run_case(Path('/bin/sh'), {'ln': {'path': '/bin/ln'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL', record)
                self.assertTrue(record['cleanup'], record)
                self.assertEqual(list(Path(root).iterdir()), [])
                self.assertEqual(row, original)

    def test_link_graph_partial_setup_and_readback_prevent_dispatch(self):
        row = next(link_graphs.cases())
        real_symlink = Path.symlink_to
        def partial(path, *args, **kw):
            if path.name == 'target-alias':
                raise OSError('controlled link fixture failure')
            return real_symlink(path, *args, **kw)
        real_effects = effect_errors
        def mismatch(directory, case):
            errors, observed = real_effects(directory, case)
            return errors + ['controlled readback mismatch'], observed
        for target, failure in [('pathlib.Path.symlink_to', partial),
                                ('host_filesystem_cases.effect_errors', mismatch)]:
            with self.subTest(target=target), tempfile.TemporaryDirectory() as root, \
                    patch(target, failure), patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'ln': {'path': '/bin/ln'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_link_graph_reports_encode_setup_bytes(self):
        row = next(link_graphs.cases())
        for provider, verdict in [('/bin/ln', 'PASS'), ('/bin/true', 'FAIL')]:
            with self.subTest(provider=provider), tempfile.TemporaryDirectory() as root:
                record = run_case(Path('/bin/sh'), {'ln': {'path': provider}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], verdict, record)
                encoded = json.loads(json.dumps(record))
                self.assertEqual(encoded['link_graph_environment']['effects']['sources/first']['content'],
                                 {'hex': b'first\n'.hex()})
                self.assertTrue(encoded['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_link_graph_failure_timeout_cleanup(self):
        row = next(r for r in link_graphs.cases() if r['id'] == 'ln/link-graph-collision-fifo-force')
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(row)

    def test_removal_matrix_and_independent_effects(self):
        rows = list(removal.cases())
        self.assertEqual(len(rows), 19)
        self.assertEqual(len({r['id'] for r in rows}), 19)
        for row in rows:
            self.assertEqual(row['stdout'], b'')
            self.assertEqual(row['ticket'], 'CSH-109')
        lookup = {r['id']: r for r in rows}
        self.assertEqual(lookup['rmdir/removal-write-denied-2']['effects']['guard/child/child'], {'type': 'absent'})
        self.assertEqual(lookup['rmdir/removal-write-denied-2']['effects']['guard/child']['type'], 'directory')
        self.assertEqual(lookup['rmdir/removal-search-denied-2']['effects']['guard/child/child']['type'], 'directory')

    def test_removal_oracle_rejects_corruption(self):
        from smoke import capture as real_capture
        row = next(r for r in removal.cases() if r['id'] == 'rmdir/removal-nonempty-file')
        original = copy.deepcopy(row)
        for fault in ('removed', 'identity', 'content', 'mode', 'stdout', 'stderr', 'status'):
            def capture(binary, invocation, cwd, *args, **kw):
                status, output, errors = real_capture(binary, invocation, cwd, *args, **kw)
                if fault == 'removed':
                    (cwd / 'after').mkdir()
                elif fault == 'identity':
                    (cwd / 'guard/keep').rename(cwd / 'saved')
                    (cwd / 'guard/keep').write_bytes(b'preserve\n')
                    (cwd / 'guard/keep').chmod(0o600)
                elif fault == 'content':
                    (cwd / 'guard/keep').write_bytes(b'changed\n')
                elif fault == 'mode':
                    (cwd / 'guard').chmod(0o755)
                elif fault == 'status':
                    status = 0
                else:
                    output[fault] = b'unexpected' if fault == 'stdout' else b''
                return status, output, errors
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.smoke.capture', side_effect=capture):
                record = run_case(Path('/bin/sh'), {'rmdir': {'path': '/bin/rmdir'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL', record)
                self.assertTrue(record['cleanup'], record)
                self.assertEqual(list(Path(root).iterdir()), [])
                self.assertEqual(row, original)

    def test_removal_partial_setup_and_unproved_denial_prevent_dispatch(self):
        row = next(r for r in removal.cases() if r['removal_denial'] == 'search')
        original = removal.setup
        def fail(directory, case):
            original(directory, case)
            (directory / 'guard').chmod(0)
            raise OSError('controlled partial removal setup')
        for target, failure in [('setup', fail), ('arm', OSError('controlled probe failure'))]:
            with self.subTest(target=target), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.removal.' + target, side_effect=failure), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'rmdir': {'path': '/bin/rmdir'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                capture.assert_not_called()
                self.assertTrue(record['cleanup'], record)
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_removal_probe_requires_eacces_and_restores_access(self):
        row = next(r for r in removal.cases() if r['removal_denial'] == 'write')
        for error in (None, OSError(errno.EIO, 'controlled probe error')):
            with self.subTest(error=error), tempfile.TemporaryDirectory() as root:
                root = Path(root)
                environment = removal.setup(root, row)
                original = Path.rmdir
                def probe(path):
                    if path.name == '.removal-probe' and stat.S_IMODE(path.parent.stat().st_mode) == 0o500:
                        if error:
                            raise error
                        return None
                    return original(path)
                with patch.object(Path, 'rmdir', probe), self.assertRaises(OSError):
                    removal.arm(root, row, environment)
                self.assertNotIn('denial', environment)
                self.assertEqual(stat.S_IMODE((root / 'guard').stat().st_mode), 0o700)
                self.assertFalse((root / 'guard/.removal-probe').exists())

    def test_removal_failure_timeout_and_symlink_cleanup(self):
        for denial in ('write', 'search'):
            row = next(r for r in removal.cases() if r['removal_denial'] == denial)
            self.check_fixture_exec_failure_and_timeout_clean_all_modes(row)
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as outside:
            root, outside = Path(root), Path(outside)
            outside.chmod(0o751)
            (root / 'guard').symlink_to(outside)
            removal.restore(root, row)
            self.assertEqual(stat.S_IMODE(outside.stat().st_mode), 0o751)

    def test_parent_graph_matrix_and_preserved_objects(self):
        rows = list(creation.parent_graph_cases())
        self.assertEqual(len(rows), 60)
        self.assertEqual(len({r['id'] for r in rows}), 60)
        for mask in (0o027, 0o077, 0o777):
            self.assertEqual(sum(r['creation_mask'] == mask for r in rows), 20)
        for row in rows:
            self.assertEqual(row['effects']['existing']['mode'], 0o751)
            self.assertEqual(row['effects']['absent'], {'type': 'absent'})
        restrictive = next(r for r in rows if r['id'] == 'mkdir/parent-graph-777-empty-shared')
        self.assertEqual(restrictive['effects']['existing/new']['mode'], 0o300)
        self.assertEqual(restrictive['effects']['existing/new/a/left']['mode'], 0)

    def test_parent_graph_oracle_rejects_corruption(self):
        from smoke import capture as real_capture
        row = next(r for r in creation.parent_graph_cases()
                   if r['id'] == 'mkdir/parent-graph-777-empty-shared')
        original = copy.deepcopy(row)
        for fault in ('parent', 'leaf', 'existing', 'identity', 'symlink', 'stdout', 'stderr', 'status', 'mask'):
            def capture(binary, invocation, cwd, *args, **kw):
                status, output, errors = real_capture(binary, invocation, cwd, *args, **kw)
                if fault in ('parent', 'leaf', 'existing'):
                    path = {'parent': 'existing/new', 'leaf': 'existing/new/a/right', 'existing': 'existing'}[fault]
                    (cwd / path).chmod(0o755)
                elif fault == 'identity':
                    (cwd / 'existing').rename(cwd / 'saved')
                    (cwd / 'existing').mkdir(mode=0o751)
                    # Keep a second reference so the old inode cannot be reused.
                    (cwd / 'saved').rename(cwd / 'existing/old')
                    (cwd / 'existing/old/new').chmod(0o700)
                    (cwd / 'existing/old/new/a').chmod(0o700)
                    for name in ('left', 'right'):
                        (cwd / ('existing/old/new/a/' + name)).chmod(0o700)
                elif fault == 'symlink':
                    (cwd / 'parent-alias').unlink()
                    (cwd / 'parent-alias').symlink_to('tree')
                elif fault == 'mask':
                    (cwd / creation.MARKER).unlink()
                elif fault == 'status':
                    status = 1
                else:
                    output[fault] = b'unexpected'
                return status, output, errors
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.smoke.capture', side_effect=capture):
                record = run_case(Path('/bin/sh'), {'mkdir': {'path': '/bin/mkdir'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL', record)
                self.assertTrue(record['cleanup'], record)
                self.assertEqual(list(Path(root).iterdir()), [])
                self.assertEqual(row, original)

    def assert_provider_reaped(self, pid):
        # The shell leader may exit before init reaps its killed child.
        # A zombie still has a PID; require disappearance, not just SIGKILL.
        deadline = time.monotonic() + 2
        while True:
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                return
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                self.fail(f'timed-out provider PID {pid} was not reaped within 2s')
            time.sleep(min(.02, remaining))

    def test_provider_reaping_allows_delayed_disappearance(self):
        with patch('os.kill', side_effect=[None, ProcessLookupError()]):
            self.assert_provider_reaped(123)

    def test_provider_reaping_rejects_persistent_pid_and_probe_errors(self):
        with patch('os.kill'), patch('time.monotonic', side_effect=[0, 2]):
            with self.assertRaisesRegex(AssertionError, 'PID 123 was not reaped'):
                self.assert_provider_reaped(123)
        with patch('os.kill', side_effect=PermissionError()):
            with self.assertRaises(PermissionError):
                self.assert_provider_reaped(123)

    def test_parent_graph_timeout_restores_restrictive_tree(self):
        row = next(r for r in creation.parent_graph_cases()
                   if r['id'] == 'mkdir/parent-graph-777-empty-shared')
        for mode in ('direct', 'string', 'file', 'stdin'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root:
                root = Path(root)
                provider = root / 'mkdir'
                provider.write_text('#!' + sys.executable + ' -S\n'
                    'import os,time\n'
                    'for name in ("existing/new", "existing/new/a", "existing/new/a/left", "existing/new/a/right"):\n'
                    ' os.mkdir(name); os.chmod(name, 0o700)\n'
                    'for name in ("existing/new/a/left", "existing/new/a/right"):\n'
                    ' os.chmod(name, 0)\n'
                    'os.chmod("existing/new", 0o300); os.chmod("existing/new/a", 0o300)\n'
                    'print("armed", flush=True)\ntime.sleep(60)\n')
                provider.chmod(0o700)
                record = run_case(Path('/bin/sh'), {'mkdir': {'path': str(provider)}},
                                  str(root), row, mode, root, None, timeout=1)
                self.assertEqual(record['captured']['stdout'], {'hex': b'armed\n'.hex()})
                self.assertEqual(record['verdict'], 'FAIL')
                self.assertTrue(any('timeout' in e for e in record['errors']))
                self.assertTrue(record['cleanup'], record)
                self.assertEqual(list(root.iterdir()), [provider])
                self.assert_provider_reaped(record['creation_environment']['pid'])

    def test_parent_graph_partial_setup_does_not_dispatch(self):
        original = creation.setup
        def fail(directory, row):
            original(directory, row)
            (directory / 'existing/new').mkdir(mode=0)
            raise OSError('controlled partial parent graph setup')
        with tempfile.TemporaryDirectory() as root, \
                patch('host_filesystem.creation.setup', side_effect=fail), \
                patch('host_filesystem.smoke.capture') as capture:
            record = run_case(Path('/bin/sh'), {'mkdir': {'path': '/bin/mkdir'}},
                              os.defpath, next(creation.parent_graph_cases()), 'direct', Path(root), None)
            self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
            capture.assert_not_called()
            self.assertTrue(record['cleanup'])
            self.assertEqual(list(Path(root).iterdir()), [])

    def test_parent_graph_exec_failure_timeout_and_cleanup_symlink_boundary(self):
        row = next(r for r in creation.parent_graph_cases()
                   if r['id'] == 'mkdir/parent-graph-777-empty-shared')
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(row)
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as outside:
            root, outside = Path(root), Path(outside)
            outside.chmod(0o751)
            (outside / 'new').mkdir(mode=0o751)
            (root / 'existing').symlink_to(outside)
            creation.restore(root, row)
            self.assertEqual(stat.S_IMODE(outside.stat().st_mode), 0o751)
            self.assertEqual(stat.S_IMODE((outside / 'new').stat().st_mode), 0o751)

    def test_omitted_who_matrix_and_independent_modes(self):
        rows = list(creation.omitted_who_cases())
        self.assertEqual(len(rows), 72)
        for utility in ('mkdir', 'mkfifo'):
            selected = [r for r in rows if r['utility'] == utility]
            self.assertEqual(len(selected), 36)
            for mask in (0o027, 0o077, 0o777):
                self.assertEqual(len([r for r in selected if r['creation_mask'] == mask]), 12)
        lookup = {r['id']: r for r in rows}
        # '=' clears masked bits too; copying must not retain prior group r.
        self.assertEqual(lookup['mkdir/omitted-who-077-copy-assign']['effects']['created']['mode'], 0o600)
        self.assertEqual(lookup['mkfifo/omitted-who-777-copy-assign']['effects']['created']['mode'], 0)
        self.assertEqual(lookup['mkdir/omitted-who-027-conditional-execute']['effects']['created']['mode'], 0o110)
        self.assertEqual(lookup['mkfifo/omitted-who-027-conditional-execute']['effects']['created']['mode'], 0)

    def test_omitted_who_rejects_wrong_mode_channels_status_and_unarmed_mask(self):
        from smoke import capture as real_capture
        row = next(r for r in creation.omitted_who_cases() if r['id'] == 'mkdir/omitted-who-777-empty-assign')
        original = copy.deepcopy(row)
        for fault in ('mode', 'stdout', 'stderr', 'status', 'mask'):
            def capture(binary, invocation, cwd, *args, **kw):
                status, output, errors = real_capture(binary, invocation, cwd, *args, **kw)
                if fault == 'mode':
                    (cwd / 'created').chmod(0o640)
                elif fault == 'mask':
                    marker = cwd / creation.MARKER
                    data = json.loads(marker.read_text()); data['observed_mask'] = 0
                    marker.write_text(json.dumps(data))
                elif fault == 'status':
                    status = 1
                else:
                    output[fault] = b'unexpected'
                return status, output, errors
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.smoke.capture', side_effect=capture):
                record = run_case(Path('/bin/sh'), {'mkdir': {'path': '/bin/mkdir'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL', record)
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])
                self.assertEqual(row, original)

    def test_omitted_who_partial_setup_failure_prevents_execution(self):
        row = next(creation.omitted_who_cases())
        def fail(directory, row):
            (directory / 'created').mkdir(mode=0)
            raise OSError('controlled partial creation setup')
        with tempfile.TemporaryDirectory() as root, \
                patch('host_filesystem.creation.setup', side_effect=fail), \
                patch('host_filesystem.smoke.capture') as capture:
            record = run_case(Path('/bin/sh'), {'mkdir': {'path': '/bin/mkdir'}},
                              os.defpath, row, 'direct', Path(root), None)
            self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
            capture.assert_not_called()
            self.assertTrue(record['cleanup'])
            self.assertEqual(list(Path(root).iterdir()), [])

    def test_omitted_who_exec_failure_and_timeout_clean_all_modes(self):
        self.check_fixture_exec_failure_and_timeout_clean_all_modes(next(creation.omitted_who_cases()))

    def test_creation_cases_and_immutable_spec(self):
        import shutil
        rows = list(creation.cases())
        self.assertEqual(len(rows), 26)
        for row in rows:
            original = copy.deepcopy(row)
            provider = shutil.which(row['utility'], path=os.defpath)
            with self.subTest(case=row['id']), tempfile.TemporaryDirectory() as root:
                record = run_case(Path('/bin/sh'), {row['utility']: {'path': provider}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'PASS', record)
                self.assertTrue(record['cleanup'])
                self.assertEqual(record['creation_environment']['observed_mask'], row['creation_mask'])
                self.assertEqual(row, original)
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_creation_marker_output_status_and_effect_corruption(self):
        from smoke import capture as real_capture
        row = next(r for r in creation.cases() if r.get('creation_parents'))
        for fault in ('missing', 'malformed', 'list', 'phase', 'provider', 'requested_mask',
                      'observed_mask', 'directory_mode', 'fifo_mode', 'uid', 'euid', 'pid',
                      'stdout', 'stderr', 'status', 'effect', 'identity'):
            def capture(binary, invocation, cwd, *args, **kw):
                status, output, errors = real_capture(binary, invocation, cwd, *args, **kw)
                marker = cwd / creation.MARKER
                if fault == 'missing':
                    marker.unlink()
                elif fault == 'malformed':
                    marker.write_text('{')
                elif fault == 'list':
                    marker.write_text('[]')
                elif fault == 'effect':
                    (cwd / 'existing/new').chmod(0o700)
                elif fault == 'identity':
                    (cwd / 'existing').rename(cwd / 'old-existing')
                    (cwd / 'existing').mkdir(mode=0o751)
                elif fault in ('stdout', 'stderr'):
                    output[fault] = b'corrupt\n'
                elif fault == 'status':
                    status = 1
                else:
                    data = json.loads(marker.read_text())
                    data[fault] = 'corrupt'
                    marker.write_text(json.dumps(data))
                return status, output, errors
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.smoke.capture', side_effect=capture):
                record = run_case(Path('/bin/sh'), {'mkdir': {'path': '/bin/mkdir'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL', record)
                self.assertTrue(record['cleanup'], record)

    def test_creation_partial_setup_failure_never_dispatches(self):
        row = next(r for r in creation.cases() if r.get('creation_parents'))
        real_setup = creation.setup
        def fail(directory, row):
            real_setup(directory, row)
            raise OSError('injected failure after private setup')
        with tempfile.TemporaryDirectory() as root, \
                patch('host_filesystem.creation.setup', side_effect=fail), \
                patch('host_filesystem.smoke.capture') as capture:
            record = run_case(Path('/bin/sh'), {'mkdir': {'path': '/bin/mkdir'}},
                              os.defpath, row, 'direct', Path(root), None)
            self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
            capture.assert_not_called()
            self.assertTrue(record['cleanup'])

    def test_creation_helper_failure_cannot_satisfy_expected_utility_error(self):
        row = next(r for r in creation.cases() if r['status'] == 'nonzero')
        for mode in ('direct', 'string', 'file', 'stdin'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root:
                provider = Path(root) / 'mkdir'
                provider.write_text('#!/nonexistent-csh092-interpreter\n')
                provider.chmod(0o700)
                record = run_case(Path('/bin/sh'), {'mkdir': {'path': str(provider)}},
                                  os.defpath, row, mode, Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL', record)
                self.assertEqual(record['creation_environment']['phase'], 'exec-failure')
                self.assertTrue(record['cleanup'])

    def test_creation_wrong_probe_and_partial_helper_cleanup(self):
        import subprocess
        wrapper = str(Path(__file__).with_name('host_filesystem_creation_exec.py'))
        for fault in ('wrong-mask', 'wrong-mode', 'fifo-failure'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root:
                script = r'''import os, runpy, sys
from unittest.mock import patch
wrapper, fault = sys.argv[1:]
sys.argv = [wrapper, '777', '/bin/true']
real_umask, real_stat = os.umask, os.stat
def umask(mask):
 result = real_umask(mask)
 return 0 if fault == 'wrong-mask' else result
def stat(path, *a, **kw):
 info = real_stat(path, *a, **kw)
 if path == '.creation-probe-dir':
  values = list(info); values[0] |= 0o777
  return os.stat_result(values)
 return info
with patch('os.umask', side_effect=umask) if fault == 'wrong-mask' else patch('os.stat', side_effect=stat) if fault == 'wrong-mode' else patch('os.mkfifo', side_effect=OSError('injected')):
 runpy.run_path(wrapper, run_name='__main__')
'''
                result = subprocess.run([sys.executable, '-c', script, wrapper, fault],
                                        cwd=root, capture_output=True, timeout=5)
                self.assertEqual(result.returncode, 125, result)
                marker = json.loads((Path(root) / creation.MARKER).read_text())
                self.assertEqual(marker['phase'], 'setup-failure')
                creation.restore(Path(root), {'creation_mask': 0o777})

    def test_creation_timeout_reaps_provider_and_restores_restrictive_directories(self):
        for mode in ('direct', 'string', 'file', 'stdin'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root:
                root = Path(root)
                provider = root / 'mkdir'
                provider.write_text('#!/bin/sh\n/bin/mkdir created\nprintf "%s\\n" "$$"\nexec /bin/sleep 60\n')
                provider.chmod(0o700)
                row = next(creation.cases())
                row['creation_mask'] = 0o777
                record = run_case(Path('/bin/sh'), {'mkdir': {'path': str(provider)}},
                                  os.defpath, row, mode, root, None, timeout=1)
                self.assertEqual(record['verdict'], 'FAIL')
                self.assertTrue(any('timeout' in e for e in record['errors']), record)
                self.assertTrue(record['cleanup'])
                pid = int(bytes.fromhex(record['actual']['stdout']['hex']))
                self.assert_provider_reaped(pid)
                self.assertEqual(list(root.iterdir()), [provider])

    def test_cwd_namespace_cases_and_immutable_spec(self):
        for row in cwd_cases.cases():
            original = copy.deepcopy(row)
            with self.subTest(case=row['id']), tempfile.TemporaryDirectory() as root:
                record = run_case(Path('/bin/sh'), {'pwd': {'path': '/bin/pwd'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'PASS', record)
                self.assertTrue(record['cleanup'])
                marker = record['cwd_environment']
                self.assertEqual(marker['before'], marker['after'])
                self.assertEqual(marker['old_path_errno'], errno.ENOENT)
                self.assertEqual(row, original)
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_cwd_marker_and_output_status_effect_corruption(self):
        from smoke import capture as real_capture
        row = next(cwd_cases.cases())
        for fault in ('missing', 'malformed', 'list', 'phase', 'provider', 'action',
                      'before', 'after', 'old_path_errno', 'getcwd_errno', 'getcwd',
                      'stdout', 'stderr', 'status', 'effect'):
            def capture(binary, invocation, cwd, *args, **kw):
                status, output, errors = real_capture(binary, invocation, cwd, *args, **kw)
                marker = cwd / cwd_cases.MARKER
                if fault == 'missing':
                    marker.unlink()
                elif fault == 'malformed':
                    marker.write_text('{')
                elif fault == 'list':
                    marker.write_text('[]')
                elif fault == 'effect':
                    (cwd / 'cwd-renamed').rmdir()
                elif fault in ('stdout', 'stderr'):
                    output[fault] = b'corrupt\n'
                elif fault == 'status':
                    status = 1
                else:
                    data = json.loads(marker.read_text())
                    data[fault] = 'corrupt'
                    marker.write_text(json.dumps(data))
                return status, output, errors
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.smoke.capture', side_effect=capture):
                record = run_case(Path('/bin/sh'), {'pwd': {'path': '/bin/pwd'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL', record)
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_cwd_setup_failure_does_not_dispatch(self):
        real_mkdir = Path.mkdir
        def partial_setup(path, *args, **kw):
            if path.name == 'cwd-leaf':
                path.parent.mkdir(exist_ok=True)
                raise OSError('injected cwd setup failure')
            return real_mkdir(path, *args, **kw)
        with tempfile.TemporaryDirectory() as root, \
                patch('pathlib.Path.mkdir', autospec=True, side_effect=partial_setup), \
                patch('host_filesystem.smoke.capture') as capture:
            record = run_case(Path('/bin/sh'), {'pwd': {'path': '/bin/pwd'}}, os.defpath,
                              next(cwd_cases.cases()), 'direct', Path(root), None)
            self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
            capture.assert_not_called()
            self.assertTrue(record['cleanup'])

    def test_cwd_exec_failure_cannot_satisfy_deleted_directory_error(self):
        for mode in ('direct', 'string', 'file', 'stdin'):
            row = next(r for r in cwd_cases.cases() if r['cwd_action'] == 'delete-parent')
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root:
                provider = Path(root) / 'pwd'
                provider.write_text('#!/nonexistent-csh091-interpreter\n')
                provider.chmod(0o700)
                record = run_case(Path('/bin/sh'), {'pwd': {'path': str(provider)}},
                                  os.defpath, row, mode, Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL')
                self.assertEqual(record['cwd_environment']['phase'], 'exec-failure')
                self.assertTrue(record['cleanup'])

    def test_cwd_wrapper_wrong_probe_and_partial_mutation(self):
        import subprocess
        wrapper = str(Path(__file__).with_name('host_filesystem_cwd_exec.py'))
        # Fault injection is confined to this helper regression subprocess. It
        # never contributes provider evidence or changes the parent process cwd.
        for fault in ('wrong-getcwd', 'getcwd-error', 'wrong-stat', 'remove-parent'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root:
                (Path(root) / 'cwd-parent/cwd-leaf').mkdir(parents=True)
                code = '''import os,runpy,sys
from unittest.mock import patch
wrapper,fault=sys.argv[1:]
root=os.getcwd()
real_stat=os.stat
real_rmdir=os.rmdir
real_getcwd=os.getcwd
def stat(path,*a,**kw):
 if path.endswith('/cwd-parent/cwd-leaf'): raise PermissionError(13,'injected')
 return real_stat(path,*a,**kw)
def rmdir(path,*a,**kw):
 if path.endswith('/cwd-parent'): raise PermissionError(13,'injected')
 return real_rmdir(path,*a,**kw)
calls=0
def getcwd():
 global calls
 calls+=1
 if calls==1: return root
 if fault=='wrong-getcwd': return root
 raise PermissionError(13,'injected')
sys.argv=[wrapper,'delete-parent','/bin/pwd','-P']
target,value=('os.stat',stat) if fault=='wrong-stat' else ('os.rmdir',rmdir) if fault=='remove-parent' else ('os.getcwd',getcwd)
with patch(target,side_effect=value): runpy.run_path(wrapper,run_name='__main__')
'''
                completed = subprocess.run([sys.executable, '-S', '-c', code, wrapper, fault],
                                           cwd=root, capture_output=True, timeout=5)
                self.assertEqual(completed.returncode, 125, completed.stderr)
                marker = json.loads((Path(root) / cwd_cases.MARKER).read_text())
                self.assertEqual(marker['phase'], 'setup-failure')

    def test_cwd_timeout_reaps_provider_and_cleans_every_mode(self):
        for mode in ('direct', 'string', 'file', 'stdin'):
            row = next(r for r in cwd_cases.cases() if r['cwd_action'] == 'delete-parent')
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root:
                root = Path(root)
                provider = root / 'pwd'
                # /bin/sh can start in a deleted cwd on both supported hosts.
                provider.write_text('#!/bin/sh\nprintf "%s\\n" "$$"\nexec /bin/sleep 60\n')
                provider.chmod(0o700)
                record = run_case(Path('/bin/sh'), {'pwd': {'path': str(provider)}},
                                  os.defpath, row, mode, root, None, timeout=1)
                self.assertEqual(record['verdict'], 'FAIL')
                self.assertTrue(any('timeout' in e for e in record['errors']), record)
                self.assertTrue(record['cleanup'])
                pid = int(bytes.fromhex(record['actual']['stdout']['hex']))
                deadline = time.monotonic() + 2
                while True:
                    try:
                        os.kill(pid, 0)
                    except ProcessLookupError:
                        break
                    self.assertLess(time.monotonic(), deadline, 'timed-out provider was not reaped')
                    time.sleep(.02)
                self.assertEqual(list(root.iterdir()), [provider])

    def test_path_limit_probe_keeps_spelling_and_counts_nul(self):
        for row in path_limits.cases():
            with self.subTest(case=row['id']), tempfile.TemporaryDirectory() as root:
                environment = path_limits.setup(Path(root), row)
                limit = environment['selected_limit']
                self.assertEqual(limit, 256 if row['portable'] else os.pathconf(root, 'PC_PATH_MAX'))
                for delta, measured in zip(row['deltas'], environment['measurements']):
                    self.assertEqual(measured['bytes'], limit + delta)
                    self.assertEqual(measured['bytes_with_nul'], limit + delta + 1)
                    self.assertLessEqual(max(map(len, measured['operand'].split('/'))), 2)
                    if measured['bytes'] >= environment['path_max']:
                        self.assertEqual(measured['errno'], errno.ENAMETOOLONG)
                    else:
                        self.assertEqual(measured['errno'], errno.ENOENT if measured['missing'] else 0)

    def test_path_limit_diagnostics_require_each_complete_operand(self):
        row = next(r for r in path_limits.cases() if r.get('missing_middle'))
        with tempfile.TemporaryDirectory() as root:
            path_limits.setup(Path(root), row)
            names = [name.encode() for name in row['diagnostic_operands']]
            good = b''.join(b'pathchk: ' + name + b': pathname too long\n' for name in names)
            self.assertTrue(stderr_matches(row, good))
            for bad in (b'', good.splitlines(keepends=True)[0], good * 2,
                        good.replace(names[1], b'other'), good + b'extra diagnostic\n',
                        good.replace(b'pathname too long', b'permission denied'), good.rstrip(b'\n'),
                        b'\n'.join(names) + b'\n'):
                self.assertFalse(stderr_matches(row, bad))

    def test_path_limit_setup_errors_clean_fixture_without_dispatch(self):
        row = next(path_limits.cases())
        real_stat = os.stat
        def wrong_probe(path, *args, **kw):
            if isinstance(path, str) and path.startswith('./'):
                raise OSError(errno.EACCES, 'injected wrong boundary')
            return real_stat(path, *args, **kw)
        real_mkdir = Path.mkdir
        def partial_setup(path, *args, **kw):
            if path.name == 'aa':
                raise OSError('injected mkdir failure')
            return real_mkdir(path, *args, **kw)
        for fault in ('indeterminate', 'too-large', 'probe', 'partial-setup'):
            target, value = {
                'indeterminate': ('host_filesystem_path_limits.os.pathconf', dict(return_value=-1)),
                'too-large': ('host_filesystem_path_limits.os.pathconf', dict(return_value=999999)),
                'probe': ('host_filesystem_path_limits.os.stat', dict(side_effect=wrong_probe)),
                'partial-setup': ('pathlib.Path.mkdir', dict(autospec=True, side_effect=partial_setup)),
            }[fault]
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch(target, **value), patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'pathchk': {'path': '/usr/bin/pathchk'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_path_limit_output_status_effect_failures_and_immutable_spec(self):
        row = next(r for r in path_limits.cases() if r['deltas'] == [0])
        original = copy.deepcopy(row)
        for fault in ('none', 'stdout', 'status', 'diagnostic', 'effect'):
            def capture(binary, invocation, cwd, *args, **kw):
                name = invocation['args'][-1].encode()
                if fault == 'effect':
                    (cwd / 'a').rmdir()
                return (0 if fault == 'status' else 1), dict(
                    stdout=b'wrong' if fault == 'stdout' else b'',
                    stderr=b'' if fault == 'diagnostic' else b'pathchk: ' + name + b': too long\n'), []
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.smoke.capture', side_effect=capture):
                record = run_case(Path('/bin/sh'), {'pathchk': {'path': '/usr/bin/pathchk'}},
                                  os.defpath, row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'PASS' if fault == 'none' else 'FAIL')
                self.assertTrue(record['cleanup'])
                self.assertEqual(row, original)

    def test_path_limit_timeout_reaps_child_and_cleans_every_mode(self):
        row = next(path_limits.cases())
        for mode in ('direct', 'string', 'file', 'stdin'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root:
                root = Path(root)
                provider = root / 'pathchk'
                provider.write_text('#!' + sys.executable + ' -S\nimport os,time\n'
                                    'print(os.getpid(),flush=True)\ntime.sleep(60)\n')
                provider.chmod(0o700)
                record = run_case(Path('/bin/sh'), {'pathchk': {'path': str(provider)}},
                                  str(root) + ':' + os.defpath, row, mode, root, None, timeout=1)
                self.assertEqual(record['verdict'], 'FAIL')
                self.assertTrue(any('timeout' in error for error in record['errors']))
                pid = int(bytes.fromhex(record['actual']['stdout']['hex']))
                # A non-optimizing /bin/sh may leave its killed child to the
                # container init. Require disappearance within a separate bound,
                # including zombies, rather than depending on scheduler order.
                deadline = time.monotonic() + 2
                while True:
                    try:
                        os.kill(pid, 0)
                    except ProcessLookupError:
                        break
                    self.assertLess(time.monotonic(), deadline, 'timed-out child was not reaped')
                    time.sleep(0.01)
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(root.iterdir()), [provider])

    def test_simple_terminal_prompt_accepts_provider_spelling_on_either_host(self):
        row = next(r for r in terminal_cases() if r['response'] == 'n')
        for mode in row['modes']:
            prefix = b'/selected/rm' if mode == 'pty-direct' else b'rm'
            apple = b'remove data? '
            gnu = prefix + b": remove regular file 'data'? "
            for output in (apple, gnu, gnu + b'junk', gnu.replace(b'data', b'other'), b''):
                with self.subTest(mode=mode, output=output), tempfile.TemporaryDirectory() as root, \
                        patch('host_filesystem.smoke.capture', return_value=(0, dict(output=output), [])):
                    record = run_case(Path('/bin/sh'), {'rm': {'path': '/selected/rm'}}, os.defpath,
                                      row, mode, Path(root), None)
                    self.assertEqual(record['verdict'], 'PASS' if output in (apple, gnu) else 'FAIL')
                    self.assertTrue(record['cleanup'])

    def test_nested_decline_requires_parent_prompt_and_diagnostic(self):
        row = next(r for r in recursive.cases() if r['id'] == 'rm/recursive-declined-descent-parent-y')
        descend = b"/bin/rm: descend into directory 'branch'? "
        child = b"/bin/rm: descend into directory 'branch/sub'? "
        parent = b"/bin/rm: remove directory 'branch'? "
        diagnostic = b"/bin/rm: cannot remove 'branch': Directory not empty\n"
        later = b"/bin/rm: remove regular file 'second'? "
        good = descend + child + parent + diagnostic + later
        self.assertTrue(decisions.output_matches(row, '/bin/rm', good))
        for bad in (good.replace(parent, b''), good.replace(diagnostic, b''),
                    good.replace(parent, child), good.replace(later, b''),
                    good.replace(diagnostic, diagnostic.replace(b'branch', b'elsewhere')),
                    good.replace(diagnostic, diagnostic.replace(b'branch', b'branch/sub')),
                    good + parent, descend + child + diagnostic + parent + later):
            self.assertFalse(decisions.output_matches(row, '/bin/rm', bad))

    def test_nested_decline_rejects_wrong_effect_status_and_output_channel(self):
        row = next(r for r in recursive.cases() if r['id'] == 'rm/recursive-nested-link-n')
        transcript = (b'examine files in directory branch? '
                      b'examine files in directory branch/sub? '
                      b'remove branch/sub/link? remove branch/sub? remove branch? remove second? ')
        for fault in ('none', 'retained-child', 'outside', 'continuation', 'status', 'stdout'):
            def capture(binary, invocation, cwd, *args, **kw):
                (cwd / '.prompt-environment.json').write_text(json.dumps(dict(
                    phase='armed', provider='/bin/rm', stdin_tty=True, stderr_tty=True,
                    stdout_tty=False, foreground=True)))
                (cwd / '.prompt-stdout').write_bytes(b'wrong channel' if fault == 'stdout' else b'')
                if fault != 'continuation':
                    (cwd / 'second').unlink()
                if fault == 'retained-child':
                    (cwd / 'branch/sub/link').unlink()
                if fault == 'outside':
                    (cwd / 'outside/leaf').unlink()
                return (1 if fault == 'status' else 0), dict(output=transcript), []
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.smoke.capture', side_effect=capture):
                record = run_case(Path('/bin/sh'), {'rm': {'path': '/bin/rm'}}, os.defpath,
                                  row, 'pty-direct', Path(root), None)
                self.assertEqual(record['verdict'], 'PASS' if fault == 'none' else 'FAIL')
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_nested_partial_setup_failure_cleans_fixture(self):
        row = next(r for r in recursive.cases() if r['id'] == 'rm/recursive-nested-link-n')
        with tempfile.TemporaryDirectory() as root, \
                patch.object(Path, 'symlink_to', side_effect=OSError('injected setup failure')), \
                patch('host_filesystem.smoke.capture') as capture:
            record = run_case(Path('/bin/sh'), {'rm': {'path': '/bin/rm'}}, os.defpath,
                              row, 'pty-direct', Path(root), None)
            self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
            capture.assert_not_called()
            self.assertTrue(record['cleanup'])
            self.assertEqual(list(Path(root).iterdir()), [])

    def test_nested_timeout_after_decline_cleans_every_terminal_mode(self):
        row = next(r for r in recursive.cases() if r['id'] == 'rm/recursive-declined-descent-parent-n')
        for mode in decisions.MODES:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root:
                root = Path(root)
                provider = root / 'slow-rm'
                provider.write_text('#!' + sys.executable + ' -S\nimport os,sys,time\n'
                                    'print(os.getpid(),flush=True)\n'
                                    'for target in ("branch", "branch/sub"):\n'
                                    ' sys.stderr.write(target+"? "); sys.stderr.flush()\n'
                                    ' response=sys.stdin.readline()\n'
                                    'sys.stderr.write("declined="+response); sys.stderr.flush()\n'
                                    'time.sleep(60)\n')
                provider.chmod(0o700)
                record = run_case(Path('/bin/sh'), {'rm': {'path': str(provider)}}, os.defpath,
                                  row, mode, root, None, timeout=1)
                self.assertEqual(record['verdict'], 'FAIL')
                self.assertIn(b'declined=n', bytes.fromhex(record['terminal_output']['hex']))
                self.assertTrue(any('timeout' in e for e in record['errors']))
                pid = int(bytes.fromhex(record['actual']['stdout']['hex']))
                with self.assertRaises(ProcessLookupError):
                    os.kill(pid, 0)
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(root.iterdir()), [provider])

    def test_metadata_listing_rejects_corrupt_fields_and_extra_lines(self):
        row = next(r for r in metadata.cases() if r['id'] == 'ls/metadata-numeric-regular')
        with tempfile.TemporaryDirectory() as root:
            environment = metadata.setup(Path(root), row)
            info = environment['measurements']['meta/regular']
            fields = ['-rw-r-----', '1', str(info['uid']), str(info['gid']),
                      '18', 'Jan', '2', '2000', 'meta/regular']
            good = (' '.join(fields) + '\n').encode()
            self.assertTrue(metadata.listing_matches(environment, good))
            for index in range(len(fields)):
                bad = fields.copy()
                bad[index] = 'WRONG'
                self.assertFalse(metadata.listing_matches(environment, (' '.join(bad) + '\n').encode()))
            for bad in (good * 2, good.rstrip(), good + b'diagnostic\n'):
                self.assertFalse(metadata.listing_matches(environment, bad))

    def test_metadata_unrepresentable_timestamps_and_partial_setup_are_cleaned(self):
        row = next(r for r in metadata.cases() if r['id'] == 'find/metadata-newer-after')
        original = os.utime
        for fault in ('rounding', 'setup-error'):
            def faulty_stamp(path, *args, **kw):
                if Path(path).name == 'candidate':
                    if fault == 'setup-error':
                        raise OSError('timestamp fixture setup failed')
                    kw['ns'] = tuple(n // 1000000000 * 1000000000 for n in kw['ns'])
                return original(path, *args, **kw)
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('os.utime', side_effect=faulty_stamp), \
                    patch('host_filesystem.smoke.capture') as capture:
                record = run_case(Path('/bin/sh'), {'find': {'path': '/usr/bin/find'}}, os.defpath,
                                  row, 'direct', Path(root), None)
                self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
                capture.assert_not_called()
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_metadata_wrong_order_status_and_mutation_fail(self):
        row = next(r for r in metadata.cases() if r['id'] == 'ls/metadata-sort-size')
        for fault in ('order', 'status', 'mutation', 'stderr'):
            def capture(binary, invocation, cwd, *args, **kw):
                if fault == 'mutation':
                    (cwd / 'meta/first').write_bytes(b'changed')
                output = b'\n'.join(reversed(row['stdout'].splitlines())) + b'\n' if fault == 'order' else row['stdout']
                return (1 if fault == 'status' else 0), dict(stdout=output,
                        stderr=b'error\n' if fault == 'stderr' else b''), []
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.smoke.capture', side_effect=capture):
                record = run_case(Path('/bin/sh'), {'ls': {'path': '/bin/ls'}}, os.defpath,
                                  row, 'direct', Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL')
                self.assertTrue(record['cleanup'])
                self.assertIn('metadata_observed', record)

    def test_metadata_timeout_cleans_process_and_fixture_in_every_mode(self):
        row = next(metadata.cases())
        for mode in ('direct', 'string', 'file', 'stdin'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root:
                root = Path(root)
                provider = root / 'ls'
                provider.write_text('#!' + sys.executable + ' -S\nimport os,time\n'
                                    'print(os.getpid(),flush=True)\ntime.sleep(60)\n')
                provider.chmod(0o700)
                record = run_case(Path('/bin/sh'), {'ls': {'path': str(provider)}}, str(root) + ':' + os.defpath,
                                  row, mode, root, None, timeout=1)
                self.assertEqual(record['verdict'], 'FAIL')
                self.assertTrue(any('timeout' in e for e in record['errors']))
                pid = int(bytes.fromhex(record['actual']['stdout']['hex']))
                # A killed shell child can briefly remain a zombie while the
                # container init reaps it. Still require actual PID disappearance
                # within the same bounded reaping window used by other fixtures.
                deadline = time.monotonic() + 2
                while True:
                    try:
                        os.kill(pid, 0)
                    except ProcessLookupError:
                        break
                    if time.monotonic() >= deadline:
                        self.fail('metadata timeout child survived cleanup')
                    time.sleep(0.01)
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(root.iterdir()), [provider])

    def test_sequence_oracle_requires_order_complete_prompts_and_diagnostic(self):
        row = next(r for r in decisions.cases() if r['id'] == 'cp/decisions-missing-between-n')
        first = b"/bin/cp: overwrite 'destination/first'? "
        second = b"/bin/cp: overwrite 'destination/second'? "
        diagnostic = b"/bin/cp: cannot stat 'missing': No such file or directory\n"
        good = first + diagnostic + second
        self.assertTrue(decisions.output_matches(row, '/bin/cp', good))
        self.assertTrue(decisions.output_matches(row, '/bin/cp',
                        first + diagnostic.replace(b'/bin/cp:', b'cp:') + second))
        for bad in (first + second, second + diagnostic + first,
                    first + diagnostic * 2 + second, first + first + diagnostic + second, good + b'junk',
                    good.replace(b'missing', b'unrelated'),
                    good.replace(b'destination/second', b'destination/first')):
            self.assertFalse(decisions.output_matches(row, '/bin/cp', bad))
        # Identical directory targets at descent and deletion must have distinct
        # prompt actions; a transcript cannot reuse the first question twice.
        row = next(r for r in decisions.cases() if r['id'] == 'rm/decisions-recursive-final-n')
        good = (b"/bin/rm: descend into directory 'branch'? "
                b"/bin/rm: remove regular file 'branch/leaf'? "
                b"/bin/rm: remove directory 'branch'? ")
        self.assertTrue(decisions.output_matches(row, '/bin/rm', good))
        self.assertFalse(decisions.output_matches(row, '/bin/rm',
                         good.replace(b'remove directory', b'descend into directory')))
        self.assertEqual(decisions.steps(row), [
            {'expect': 'branch'}, {'expect': '?'}, {'send': 'y\n'},
            {'expect': 'branch/leaf'}, {'expect': '?'}, {'send': 'y\n'},
            {'expect': 'branch'}, {'expect': '?'}, {'send': 'n\n'}])

    def test_sequence_effect_oracle_rejects_stopped_or_reversed_continuation(self):
        from host_filesystem_cases import setup
        row = next(r for r in decisions.cases() if r['id'] == 'mv/decisions-multiple-ny')
        for fault in ('stopped', 'reversed', 'source-retained', 'good'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root:
                root = Path(root)
                setup(root, row)
                if fault == 'reversed':
                    (root / 'first').replace(root / 'destination/first')
                elif fault == 'source-retained':
                    (root / 'destination/second').write_bytes(decisions.SECOND)
                elif fault == 'good':
                    (root / 'second').replace(root / 'destination/second')
                errors, _ = effect_errors(root, row)
                self.assertEqual(bool(errors), fault != 'good')

    def test_recursive_decision_partial_setup_failure_is_cleaned(self):
        row = next(r for r in decisions.cases() if r['id'] == 'rm/decisions-recursive-symlink')
        original = Path.symlink_to
        def fail_branch(path, *args, **kwargs):
            if path.parent.name == 'branch':
                raise OSError('fixture symlink setup failed')
            return original(path, *args, **kwargs)
        with tempfile.TemporaryDirectory() as root, patch.object(Path, 'symlink_to', fail_branch):
            record = run_case(Path('/bin/sh'), {'rm': {'path': '/bin/rm'}}, os.defpath,
                              row, 'pty-direct', Path(root), None)
            self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
            self.assertTrue(record['cleanup'])
            self.assertEqual(list(Path(root).iterdir()), [])

    def test_sequence_timeout_after_first_response_cleans_owned_process(self):
        # Reach the second prompt wait: early fixture timeout alone does not
        # prove cleanup after a partially completed interaction.
        row = next(r for r in decisions.cases() if r['id'] == 'cp/decisions-multiple-yy')
        for mode in decisions.MODES:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root:
                root = Path(root)
                provider = root / 'slow'
                provider.write_text('#!' + sys.executable + ' -S\nimport os,sys,time\n'
                                    'print(os.getpid(),flush=True)\n'
                                    'sys.stderr.write("destination/first? "); sys.stderr.flush()\n'
                                    'sys.stdin.readline()\n'
                                    'sys.stderr.write("response-received\\n"); sys.stderr.flush()\n'
                                    'time.sleep(60)\n')
                provider.chmod(0o700)
                record = run_case(Path('/bin/sh'), {'cp': {'path': str(provider)}}, os.defpath,
                                  row, mode, root, None, timeout=1)
                self.assertEqual(record['verdict'], 'FAIL')
                self.assertIn(b'response-received', bytes.fromhex(record['terminal_output']['hex']))
                self.assertTrue(any('timeout' in e and 'destination/second' in e for e in record['errors']))
                pid = int(bytes.fromhex(record['actual']['stdout']['hex']))
                with self.assertRaises(ProcessLookupError):
                    os.kill(pid, 0)
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(root.iterdir()), [provider])

    def test_overwrite_oracles_reject_wrong_decisions_status_and_channel(self):
        row = next(r for r in interactive.cases() if r['id'] == 'cp/prompt-interactive-n')
        def capture(binary, invocation, cwd, *args, **kwargs):
            (cwd / '.prompt-environment.json').write_text(json.dumps(dict(
                phase='armed', provider='/bin/cp', stdin_tty=True, stderr_tty=True,
                stdout_tty=False, foreground=True)))
            (cwd / '.prompt-stdout').write_bytes(b'')
            return 0, {'output': interactive.prompt_outputs(row, '/bin/cp')[0]}, []
        for fault in ('effect', 'status', 'stdout', 'prompt', 'marker'):
            def corrupt(*args, **kwargs):
                status, output, errors = capture(*args, **kwargs)
                cwd = args[2]
                if fault == 'effect':
                    (cwd / 'target').write_bytes(interactive.SOURCE)
                elif fault == 'status':
                    status = 1
                elif fault == 'stdout':
                    (cwd / '.prompt-stdout').write_bytes(output['output'])
                    output['output'] = b''
                elif fault == 'prompt':
                    output['output'] += b'unexpected diagnostic'
                else:
                    (cwd / '.prompt-environment.json').unlink()
                return status, output, errors
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root, \
                    patch('host_filesystem.smoke.capture', side_effect=corrupt):
                record = run_case(Path('/bin/true'), {'cp': {'path': '/bin/cp'}}, os.defpath,
                                  row, 'pty-direct', Path(root), None)
                self.assertEqual(record['verdict'], 'FAIL')
                self.assertIn('captured', record)
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_overwrite_diagnostic_requires_missing_operand_after_prompt(self):
        row = next(r for r in interactive.cases() if r.get('terminal_diagnostic'))
        prompt = interactive.prompt_outputs(row, '/bin/cp')[0]
        self.assertTrue(interactive.output_matches(row, '/bin/cp', prompt + b'cp: missing: no such file\n'))
        for bad in (prompt, b'cp: missing: no such file\n', prompt + b'unrelated error\n'):
            self.assertFalse(interactive.output_matches(row, '/bin/cp', bad))

    def test_overwrite_terminal_setup_failure_retains_cleanup(self):
        row = next(interactive.cases())
        with tempfile.TemporaryDirectory() as root, patch(
                'host_filesystem.smoke.capture', side_effect=pty_harness.PtyUnavailable('no owned PTY')):
            record = run_case(Path('/bin/true'), {'cp': {'path': '/bin/cp'}}, os.defpath,
                              row, 'pty-direct', Path(root), None)
            self.assertEqual(record['verdict'], 'FAIL')
            self.assertIn('no owned PTY', record['error'])
            self.assertTrue(record['cleanup'])
            self.assertEqual(list(Path(root).iterdir()), [])

    def test_overwrite_partial_fixture_setup_failure_is_cleaned(self):
        original = Path.write_bytes
        def fail_target(path, data):
            if path.name == 'target':
                raise OSError('injected target setup failure')
            return original(path, data)
        with tempfile.TemporaryDirectory() as root, patch.object(Path, 'write_bytes', fail_target):
            record = run_case(Path('/bin/true'), {'cp': {'path': '/bin/cp'}}, os.defpath,
                              next(interactive.cases()), 'pty-direct', Path(root), None)
            self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
            self.assertTrue(record['cleanup'])
            self.assertEqual(list(Path(root).iterdir()), [])

    def test_overwrite_timeout_kills_owned_provider_and_cleans_fixture(self):
        for mode in ('pty-direct', 'pty-string', 'pty-file'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root:
                root = Path(root)
                provider = root / 'slow'
                provider.write_text('#!' + sys.executable + ' -S\nimport os,time\n'
                                    'print(os.getpid(),flush=True)\ntime.sleep(60)\n')
                provider.chmod(0o700)
                record = run_case(Path('/bin/sh'), {'cp': {'path': str(provider)}}, os.defpath,
                                  next(interactive.cases()), mode, root, None, timeout=1)
                self.assertEqual(record['verdict'], 'FAIL')
                self.assertTrue(any('timeout' in e for e in record['errors']))
                pid = int(bytes.fromhex(record['actual']['stdout']['hex']))
                with self.assertRaises(ProcessLookupError):
                    os.kill(pid, 0)
                self.assertTrue(record['cleanup'])
                self.assertEqual(list(root.iterdir()), [provider])

    def test_accounting_rejects_wrong_totals_duplicates_and_missing_paths(self):
        row = next(r for r in isolated.cases() if r.get('accounting'))
        with tempfile.TemporaryDirectory() as root:
            environment = isolated.setup(Path(root), row)
            expected = environment['expected']
            good = b''.join(f'{count}\t{name}\n'.encode() for name, count in expected.items())
            self.assertTrue(isolated.accounting_matches(environment, good))
            for bad in (good + good, good.splitlines(keepends=True)[0],
                        good.replace(b'account/sub', b'wrong/sub'),
                        b''.join(f'{count + 1}\t{name}\n'.encode() for name, count in expected.items())):
                self.assertFalse(isolated.accounting_matches(environment, bad))
            (Path(root) / 'account/top').write_bytes(b'changed')
            self.assertEqual(isolated.verify(Path(root), environment),
                             ['accounting fixture changed during execution'])

    def test_hardlink_accounting_counts_inode_once(self):
        row = next(r for r in isolated.cases() if r.get('accounting', {}).get('hardlink'))
        with tempfile.TemporaryDirectory() as root:
            environment = isolated.setup(Path(root), row)
            count = environment['expected']['account']
            duplicate = environment['measurements']['account/sub/twin']['blocks']
            self.assertGreater(duplicate, 0)
            self.assertTrue(isolated.accounting_matches(environment, f'{count}\taccount\n'.encode()))
            self.assertFalse(isolated.accounting_matches(environment, f'{count + (duplicate + 1) // 2}\taccount\n'.encode()))

    def test_isolated_partial_setup_failure_is_cleaned(self):
        row = next(r for r in isolated.cases() if r.get('accounting', {}).get('hardlink'))
        with tempfile.TemporaryDirectory() as root, patch.object(isolated.os, 'link', side_effect=OSError('fixture link failure')):
            record = run_case(Path('/bin/true'), {'du': {'path': '/bin/true'}}, os.defpath,
                              row, 'direct', Path(root), None)
            self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
            self.assertTrue(record['cleanup'])
            self.assertEqual(list(Path(root).iterdir()), [])

    def test_unrepresentable_timestamp_is_setup_failure(self):
        row = next(r for r in isolated.cases() if r.get('timestamp_environment'))
        original = os.utime
        def ignore_subseconds(path, *args, **kwargs):
            if 'ns' not in kwargs:
                return original(path, *args, **kwargs)
        with tempfile.TemporaryDirectory() as root, patch.object(isolated.os, 'utime', side_effect=ignore_subseconds):
            record = run_case(Path('/bin/true'), {'touch': {'path': '/bin/true'}}, os.defpath,
                              row, 'direct', Path(root), None)
            self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
            self.assertIn('cannot represent', record['error'])
            self.assertTrue(record['cleanup'])

    def test_nanosecond_effect_oracle_rejects_truncated_timestamp(self):
        row = next(r for r in isolated.cases() if r.get('timestamp_environment'))
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            (root / 'empty').touch()
            os.utime(root / 'empty', ns=(isolated.STAMP_NS, isolated.STAMP_NS))
            self.assertEqual(effect_errors(root, row)[0], [])
            truncated = isolated.STAMP_NS // 1000000000 * 1000000000
            os.utime(root / 'empty', ns=(truncated, truncated))
            self.assertEqual(effect_errors(root, row)[0], ['effect mismatch: empty'])

    def test_isolated_timeout_cleanup_for_each_environment(self):
        for capability in ('accounting', 'timestamp_environment', 'files'):
            with self.subTest(capability=capability), tempfile.TemporaryDirectory() as root:
                root = Path(root)
                provider = root / 'slow'
                provider.write_text('#!' + sys.executable + ' -S\nimport os,time\nprint(os.getpid(),flush=True)\ntime.sleep(60)\n')
                provider.chmod(0o700)
                row = next(r for r in isolated.cases() if r.get(capability))
                record = run_case(provider, {row['utility']: {'path': str(provider)}}, os.defpath,
                                  row, 'direct', root, None, timeout=2)
                self.assertEqual(record['verdict'], 'FAIL')
                self.assertTrue(record['cleanup'])
                self.assertTrue(any('timeout' in e for e in record['errors']))
                pid = int(bytes.fromhex(record['actual']['stdout']['hex']))
                with self.assertRaises(ProcessLookupError):
                    os.kill(pid, 0)
                self.assertEqual(list(root.iterdir()), [provider])

    def test_numeric_magic_negative_samples_have_distinct_oracles(self):
        rows = {r['id']: r for r in isolated.cases() if r['utility'] == 'file'}
        for key, positive in rows.items():
            if key.endswith('-yes'):
                negative = rows[key[:-4] + '-no']
                self.assertEqual(positive['files']['magic'], negative['files']['magic'])
                self.assertNotEqual(positive['files']['sample'], negative['files']['sample'])
                self.assertFalse(stdout_matches(positive['stdout'], negative['stdout'], None, None, positive))

    def test_permission_setup_rejects_root_and_cleans_private_tree(self):
        row = next(r for r in residual_cases() if r.get('permission_denied'))
        with tempfile.TemporaryDirectory() as root, patch('host_filesystem_residual_cases.os.geteuid', return_value=0):
            record = run_case(Path('/bin/true'), {'cp': {'path': '/bin/true'}}, os.defpath,
                              row, 'direct', Path(root), None)
            self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
            self.assertTrue(record['cleanup'])
            self.assertEqual(list(Path(root).iterdir()), [])

    def test_permission_denial_must_be_independently_proved(self):
        import host_filesystem_residual_cases as residual
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            row = next(r for r in residual_cases() if r.get('permission_denied'))
            with patch.object(residual.os, 'geteuid', return_value=10001):
                residual.setup(root, row)
            # Simulate a filesystem that ignores mode bits. It cannot qualify.
            with patch.object(Path, 'chmod'):
                with self.assertRaisesRegex(OSError, 'unexpectedly succeeded'):
                    residual.arm(root, row)
            residual.restore(root, row)

    def test_residual_timeout_cleanup_for_each_environment(self):
        for capability in ('permission_denied', 'files', 'byte_link'):
            with self.subTest(capability=capability), tempfile.TemporaryDirectory() as root:
                root = Path(root)
                provider = root / 'slow'
                provider.write_text('#!' + sys.executable + ' -S\nimport os,time\nprint(os.getpid(),flush=True)\ntime.sleep(60)\n')
                provider.chmod(0o700)
                row = next(r for r in residual_cases() if r.get(capability))
                record = run_case(provider, {row['utility']: {'path': str(provider)}}, os.defpath,
                                  row, 'direct', root, None, timeout=2)
                self.assertEqual(record['verdict'], 'FAIL')
                self.assertTrue(record['cleanup'])
                self.assertTrue(any('timeout' in e for e in record['errors']))
                pid = int(bytes.fromhex(record['actual']['stdout']['hex']))
                with self.assertRaises(ProcessLookupError):
                    os.kill(pid, 0)
                self.assertEqual(list(root.iterdir()), [provider])

    def test_residual_effect_failure_is_not_hidden_by_permission_restore(self):
        row = next(r for r in residual_cases() if r['utility'] == 'rm')
        def corrupt(*args, **kwargs):
            directory = args[2]
            (directory / 'denied').chmod(0o700)
            (directory / 'denied/leaf').unlink()
            return 1, {'stdout': b'', 'stderr': b'denied'}, []
        with tempfile.TemporaryDirectory() as root, patch('host_filesystem.smoke.capture', side_effect=corrupt):
            record = run_case(Path('/bin/true'), {'rm': {'path': '/bin/true'}}, os.defpath,
                              row, 'direct', Path(root), None)
            self.assertEqual(record['verdict'], 'FAIL')
            self.assertIn('effect mismatch: denied/leaf', record['errors'])
            self.assertTrue(record['cleanup'])

    def test_magic_setup_write_failure_is_not_a_provider_result(self):
        original = Path.write_bytes
        def fail_sample(path, data):
            if path.name == 'sample':
                raise OSError('injected fixture write failure')
            return original(path, data)
        row = next(r for r in residual_cases() if r.get('files'))
        with tempfile.TemporaryDirectory() as root, patch.object(Path, 'write_bytes', fail_sample):
            record = run_case(Path('/bin/true'), {'file': {'path': '/bin/true'}}, os.defpath,
                              row, 'direct', Path(root), None)
            self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
            self.assertTrue(record['cleanup'])
            self.assertEqual(list(Path(root).iterdir()), [])

    def test_byte_link_setup_failure_is_not_a_provider_result(self):
        original = os.symlink
        def fail_bytes(target, link, *args, **kwargs):
            if isinstance(target, bytes):
                raise OSError('injected fixture symlink failure')
            return original(target, link, *args, **kwargs)
        row = next(r for r in residual_cases() if r.get('byte_link'))
        with tempfile.TemporaryDirectory() as root, patch('os.symlink', side_effect=fail_bytes):
            record = run_case(Path('/bin/true'), {'readlink': {'path': '/bin/true'}}, os.defpath,
                              row, 'direct', Path(root), None)
            self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
            self.assertTrue(record['cleanup'])
            self.assertEqual(list(Path(root).iterdir()), [])

    def test_magic_and_byte_oracles_reject_changed_output(self):
        for row in residual_cases():
            if row.get('files') or row.get('byte_link'):
                output = row['stdout']
                self.assertTrue(stdout_matches(output, output, Path('.'), Path('.'), row))
                self.assertFalse(stdout_matches(output, output + b'wrong', Path('.'), Path('.'), row))

    def test_complete_unique_case_inventory(self):
        rows = list(cases()) + list(audit_cases()) + list(terminal_cases()) + list(extended_cases("Linux")) + list(remaining_cases()) + list(residual_cases()) + list(isolated.cases()) + list(interactive.cases()) + list(decisions.cases()) + list(metadata.cases()) + list(recursive.cases()) + list(path_limits.cases()) + list(cwd_cases.cases()) + list(creation.cases()) + list(output_cases.cases("Linux")) + list(cwd_cases.logical_cases()) + list(magic_cases.cases()) + list(calendar_cases.cases()) + list(reference_cases.cases()) + list(datetime_cases.cases()) + list(timezone_cases.cases()) + list(day_rules.cases()) + list(transition_times.cases()) + list(magic_strings.cases()) + list(magic_messages.cases()) + list(magic_types.cases()) + list(magic_defaults.cases()) + list(link_bytes.cases()) + list(creation.omitted_who_cases()) + list(creation.parent_graph_cases()) + list(removal.cases()) + list(link_graphs.cases()) + list(link_permissions.cases()) + list(touch_permissions.cases()) + list(touch_current.cases()) + list(touch_objects.cases()) + list(ls_blocks.cases()) + list(ls_totals.cases()) + list(ls_identity.cases()) + list(ls_sockets.cases()) + list(ls_visibility.cases()) + list(ls_recursive.cases()) + list(ls_operands.cases()) + list(ls_names.cases()) + list(ls_output.cases("Linux")) + list(ls_utf8.cases()) + list(ls_stream.cases()) + list(ls_long.cases()) + list(ls_modes.cases()) + list(ls_dates.cases()) + list(ls_times.cases()) + list(ls_ctime.cases()) + list(ls_size.cases()) + list(ls_size_links.cases()) + list(ls_time_links.cases()) + list(ls_ctime_links.cases()) + list(ls_time_links.nanosecond_cases()) + list(ls_time_links.precedence_cases()) + list(ls_selectors.cases()) + list(ls_dangling.cases()) + list(ls_dangling.cyclic_cases()) + list(ls_link_limits.cases()) + list(ls_recursive_cycles.cases())
        self.assertEqual({r['utility'] for r in rows}, set(UTILITIES))
        self.assertEqual(len({r['id'] for r in rows}), len(rows))
        self.assertTrue(all('gap' not in r for r in rows))

    def test_remaining_capability_setup_failure_is_cleaned(self):
        with tempfile.TemporaryDirectory() as root:
            row = next(r for r in remaining_cases() if r.get('utf8'))
            record = run_case(Path('/bin/true'), {row['utility']: {'path': '/bin/true'}},
                              os.defpath, row, 'direct', Path(root), None)
            self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
            self.assertTrue(record['cleanup'])

    def test_allocation_markers_reject_missing_unarmed_and_malformed_results(self):
        from host_filesystem import allocation_marker_matches
        expected = dict(requested=2, triggered=1, calls_min=2, calls_max=4)
        self.assertTrue(allocation_marker_matches(expected, dict(requested=2, triggered=1, calls=3)))
        for marker in ({}, [], dict(requested=2, triggered=0, calls=2),
                       dict(requested=2, triggered=1, calls=1), dict(requested=2, triggered=1, calls=5),
                       dict(requested=2, triggered=True, calls=2)):
            self.assertFalse(allocation_marker_matches(expected, marker))
        with tempfile.TemporaryDirectory() as root:
            row = case('readlink', 'unarmed-allocation', ['link'], status='nonzero', err='nonempty',
                       allocation_fault=expected)
            with patch('host_filesystem.smoke.capture', return_value=(1, {'stdout': b'', 'stderr': b'failed'}, [])):
                record = run_case(Path('/bin/true'), {'readlink': {'path': '/bin/true'}}, os.defpath,
                                  row, 'direct', Path(root), None)
            self.assertEqual(record['verdict'], 'FAIL')
            self.assertTrue(any('allocation marker' in e for e in record['errors']))
            self.assertTrue(record['cleanup'])

    def test_child_markers_cannot_hang_or_redirect_the_oracle(self):
        # The outer watchdog catches a regression that blocks in the parent
        # after smoke.capture has already reaped the provider.
        tests = Path(__file__).resolve().parent
        for action in ('allocation', 'kernel'):
            for kind in ('fifo', 'symlink', 'directory', 'oversized', 'nonobject'):
                with self.subTest(action=action, kind=kind), tempfile.TemporaryDirectory() as root:
                    root = Path(root)
                    marker = '.allocation-fault.json' if action == 'allocation' else '.io-fault.json'
                    row = case('readlink', 'invalid-marker', ['link'], status='nonzero', err='nonempty')
                    if action == 'allocation':
                        row['allocation_fault'] = dict(requested=1, triggered=1, calls_min=1, calls_max=1)
                    else:
                        row['io_action'] = 'broken-pipe'
                    provider = root / 'provider'
                    payload = (dict(requested=1, triggered=1, calls=1) if action == 'allocation'
                               else dict(phase='armed', action='broken-pipe',
                                         provider=str(provider), errno=errno.EPIPE))
                    encoded = json.dumps(payload)
                    program = (
                        '#!' + sys.executable + '\n'
                        'import os,sys\nfrom pathlib import Path\n'
                        f'p=Path({marker!r})\np.unlink(missing_ok=True)\n'
                    )
                    if kind == 'fifo':
                        program += 'os.mkfifo(p)\n'
                    elif kind == 'symlink':
                        program += f"Path('payload').write_text({encoded!r})\np.symlink_to('payload')\n"
                    elif kind == 'directory':
                        program += 'p.mkdir()\n'
                    elif kind == 'oversized':
                        program += f"p.write_text({encoded!r} + ' ' * 4096)\n"
                    else:
                        program += "p.write_text('[]')\n"
                    provider.write_text(program + "print('injected error',file=sys.stderr)\nsys.exit(1)\n")
                    provider.chmod(0o700)
                    script = (
                        'import json,os,sys\nfrom pathlib import Path\n'
                        f'sys.path.insert(0,{str(tests)!r})\n'
                        'from host_filesystem import run_case\n'
                        f'record=run_case(Path({str(provider)!r}),'
                        f'{{"readlink":{{"path":{str(provider)!r}}}}},os.defpath,'
                        f'{row!r},"direct",Path({str(root)!r}),None)\n'
                        'print(json.dumps(record))\n'
                    )
                    result = subprocess.run([sys.executable, '-c', script],
                                            capture_output=True, text=True, timeout=5, check=True)
                    record = json.loads(result.stdout)
                    self.assertEqual(record['verdict'], 'FAIL')
                    self.assertTrue(any('marker' in e for e in record['errors']))
                    self.assertTrue(record['cleanup'])
                    self.assertFalse(list(root.glob('csh-filesystem-*')))

    def test_dd_oracle_rejects_padded_input_as_whole_record(self):
        row = next(r for r in remaining_cases() if r['id'] == 'dd/remaining-sync')
        good = b'0+1 records in\n1+0 records out\n4 bytes copied, 1 s, 4 B/s\n'
        self.assertTrue(stderr_matches(row, good))
        self.assertFalse(stderr_matches(row, good.replace(b'0+1', b'1+0')))
        self.assertFalse(stderr_matches(row, good.replace(b'4 bytes', b'5 bytes')))

    def test_each_remaining_contract_has_environment_reason_and_owner(self):
        root = Path(__file__).resolve().parent
        ledger = json.loads((root / 'host_filesystem_residuals.json').read_text())
        self.assertFalse(ledger['full_contracts_qualified'])
        self.assertEqual({r['utility'] for r in ledger['utilities']}, set(UTILITIES))
        self.assertEqual(len(ledger['utilities']), len(UTILITIES))
        for row in ledger['utilities']:
            self.assertEqual(row['next_owner'], utility_owner(row['utility']))
            self.assertEqual(row['status'], 'open')
            self.assertTrue(all(row[key] for key in ('reason', 'required_environment', 'remaining', 'implementation_owner')))
        link = next(r for r in ledger['utilities'] if r['utility'] == 'readlink')
        self.assertEqual(set(link['csh106_assertions']), {r['id'] for r in link_bytes.cases()})
        self.assertTrue(set(link['csh106_assertions']) <= set(link['assertions']))
        for utility in ('mkdir', 'mkfifo'):
            entry = next(r for r in ledger['utilities'] if r['utility'] == utility)
            self.assertEqual(set(entry['csh107_assertions']),
                             {r['id'] for r in creation.omitted_who_cases() if r['utility'] == utility})
            self.assertTrue(set(entry['csh107_assertions']) <= set(entry['assertions']))
        entry = next(r for r in ledger['utilities'] if r['utility'] == 'mkdir')
        self.assertEqual(set(entry['csh108_assertions']), {r['id'] for r in creation.parent_graph_cases()})
        self.assertTrue(set(entry['csh108_assertions']) <= set(entry['assertions']))
        entry = next(r for r in ledger['utilities'] if r['utility'] == 'rmdir')
        self.assertEqual(set(entry['csh109_assertions']), {r['id'] for r in removal.cases()})
        self.assertTrue(set(entry['csh109_assertions']) <= set(entry['assertions']))
        entry = next(r for r in ledger['utilities'] if r['utility'] == 'ln')
        self.assertEqual(set(entry['csh110_assertions']), {r['id'] for r in link_graphs.cases()})
        self.assertTrue(set(entry['csh110_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh111_assertions']), {r['id'] for r in link_permissions.cases()})
        self.assertTrue(set(entry['csh111_assertions']) <= set(entry['assertions']))
        entry = next(r for r in ledger['utilities'] if r['utility'] == 'touch')
        self.assertEqual(set(entry['csh112_assertions']), {r['id'] for r in touch_permissions.cases()})
        self.assertTrue(set(entry['csh112_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh113_assertions']), {r['id'] for r in touch_current.cases()})
        self.assertTrue(set(entry['csh113_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh114_assertions']), {r['id'] for r in touch_objects.cases()})
        self.assertTrue(set(entry['csh114_assertions']) <= set(entry['assertions']))
        entry = next(r for r in ledger['utilities'] if r['utility'] == 'ls')
        self.assertEqual(set(entry['csh115_assertions']), {r['id'] for r in ls_blocks.cases()})
        self.assertTrue(set(entry['csh115_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh116_assertions']), {r['id'] for r in ls_totals.cases()})
        self.assertTrue(set(entry['csh116_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh117_assertions']), {r['id'] for r in ls_identity.cases()})
        self.assertTrue(set(entry['csh117_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh118_assertions']), {r['id'] for r in ls_sockets.cases()})
        self.assertTrue(set(entry['csh118_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh145_assertions']), {r['id'] for r in ls_recursive_cycles.cases()})
        self.assertTrue(set(entry['csh145_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh119_assertions']), {r['id'] for r in ls_visibility.cases()})
        self.assertEqual(set(entry['csh141_assertions']), {r['id'] for r in ls_dangling.cyclic_cases()})
        self.assertTrue(set(entry['csh141_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh140_assertions']), {r['id'] for r in ls_dangling.cases()})
        self.assertTrue(set(entry['csh140_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh139_assertions']), {r['id'] for r in ls_selectors.cases()})
        self.assertTrue(set(entry['csh139_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh138_assertions']), {r['id'] for r in ls_time_links.precedence_cases()})
        self.assertTrue(set(entry['csh138_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh137_assertions']), {r['id'] for r in ls_time_links.nanosecond_cases()})
        self.assertTrue(set(entry['csh137_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh135_assertions']), {r['id'] for r in ls_ctime_links.cases()})
        self.assertTrue(set(entry['csh135_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh134_assertions']), {r['id'] for r in ls_time_links.cases()})
        self.assertTrue(set(entry['csh134_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh133_assertions']), {r['id'] for r in ls_size_links.cases()})
        self.assertTrue(set(entry['csh133_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh132_assertions']), {r['id'] for r in ls_size.cases()})
        self.assertTrue(set(entry['csh132_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh131_assertions']), {r['id'] for r in ls_ctime.cases()})
        self.assertTrue(set(entry['csh131_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh130_assertions']), {r['id'] for r in ls_times.cases()})
        self.assertTrue(set(entry['csh130_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh128_assertions']), {r['id'] for r in ls_dates.cases()})
        self.assertTrue(set(entry['csh128_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh127_assertions']), {r['id'] for r in ls_modes.cases()})
        self.assertTrue(set(entry['csh127_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh126_assertions']), {r['id'] for r in ls_long.cases()})
        self.assertTrue(set(entry['csh126_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh125_assertions']), {r['id'] for r in ls_stream.cases()})
        self.assertTrue(set(entry['csh125_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh124_assertions']), {r['id'] for r in ls_utf8.cases()})
        self.assertTrue(set(entry['csh124_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh123_assertions']), {r['id'] for r in ls_output.cases('Linux')})
        self.assertTrue(set(entry['csh123_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh122_assertions']), {r['id'] for r in ls_names.cases()})
        self.assertTrue(set(entry['csh122_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh121_assertions']), {r['id'] for r in ls_operands.cases()})
        self.assertTrue(set(entry['csh121_assertions']) <= set(entry['assertions']))
        self.assertEqual(set(entry['csh120_assertions']), {r['id'] for r in ls_recursive.cases()})
        self.assertTrue(set(entry['csh120_assertions']) <= set(entry['assertions']))
        manifest = json.loads((root / 'host_contracts.json').read_text())
        conditions = {c for owner in manifest['owners'] if 'basename' in owner['utilities'] for c in owner['conditions']}
        self.assertEqual({r['id'] for r in ledger['conditions']}, conditions)
        self.assertTrue(all(r['next_owner'] == utility_owner('basename') for r in ledger['conditions']))

    def test_missing_provider_is_setup_failure_and_cleaned(self):
        with tempfile.TemporaryDirectory() as root:
            row = case('cp', 'missing-provider', ['data', 'copy'])
            record = run_case(Path('/missing-shell'), {'cp': {'path': None}}, os.defpath,
                              row, 'direct', Path(root), None)
            self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'setup'))
            self.assertTrue(record['cleanup'])
            self.assertEqual(list(Path(root).iterdir()), [])

    def test_timeout_is_fatal_and_owned_process_disappears(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            provider = root / 'slow'
            provider.write_text('#!' + sys.executable + ' -S\nimport os,time\nprint(os.getpid(),flush=True)\ntime.sleep(60)\n')
            provider.chmod(0o700)
            record = run_case(provider, {'basename': {'path': str(provider)}}, os.defpath,
                              case('basename', 'timeout', ['a']), 'direct', root, None, timeout=1)
            self.assertEqual(record['verdict'], 'FAIL')
            self.assertTrue(any('timeout' in error for error in record['errors']))
            pid = int(bytes.fromhex(record['actual']['stdout']['hex']))
            with self.assertRaises(ProcessLookupError):
                os.kill(pid, 0)
            self.assertTrue(record['cleanup'])
            self.assertFalse(list(root.glob('csh-filesystem-*')))

    def test_unavailable_terminal_is_failure_with_cleanup(self):
        with tempfile.TemporaryDirectory() as root:
            row = next(terminal_cases())
            with patch('host_filesystem.smoke.capture', side_effect=pty_harness.PtyUnavailable('no terminal')):
                record = run_case(Path('/bin/rm'), {'rm': {'path': '/bin/rm'}}, os.defpath,
                                  row, 'pty-direct', Path(root), None)
            self.assertEqual(record['verdict'], 'FAIL')
            self.assertIn('no terminal', record['error'])
            self.assertTrue(record['cleanup'])

    def test_corrupt_archive_is_failed_assertion_with_cleanup(self):
        import tarfile
        with tempfile.TemporaryDirectory() as root:
            row = case('pax', 'corrupt-archive', [], archive='write')
            with patch('host_filesystem.smoke.capture', return_value=(0, {'stdout': b'', 'stderr': b''}, [])), \
                    patch('host_filesystem.effect_errors', side_effect=tarfile.ReadError('bad archive')):
                record = run_case(Path('/bin/pax'), {'pax': {'path': '/bin/pax'}}, os.defpath,
                                  row, 'direct', Path(root), None)
            self.assertEqual((record['verdict'], record['phase']), ('FAIL', 'assertion'))
            self.assertIn('bad archive', record['error'])
            self.assertTrue(record['cleanup'])

    def test_fault_setup_failure_cannot_satisfy_error_oracle(self):
        with tempfile.TemporaryDirectory() as root:
            row = case('dd', 'broken-pipe', ['if=data'], status='nonzero', err='nonempty', io_action='broken-pipe')
            with patch('host_filesystem.smoke.capture', return_value=(125, {'stdout': b'', 'stderr': b'loader failed'}, [])):
                record = run_case(Path('/missing-shell'), {'dd': {'path': '/bin/dd'}}, os.defpath,
                                  row, 'direct', Path(root), None)
            self.assertEqual(record['verdict'], 'FAIL')
            self.assertTrue(any('kernel fault marker' in e for e in record['errors']))
            self.assertTrue(record['cleanup'])

    def test_real_kernel_fault_control_does_not_accept_success(self):
        import errno
        import shutil
        with tempfile.TemporaryDirectory() as root:
            provider = shutil.which('true', path=os.defpath)
            row = case('dd', 'success-under-fault', [], status='nonzero', err='nonempty', io_action='broken-pipe')
            record = run_case(Path(provider), {'dd': {'path': provider}}, os.defpath,
                              row, 'direct', Path(root), None)
            self.assertEqual(record['kernel_fault']['phase'], 'armed')
            self.assertEqual(record['kernel_fault']['errno'], errno.EPIPE)
            self.assertEqual(record['verdict'], 'FAIL')
            self.assertIn('status mismatch', record['errors'])
            self.assertTrue(record['cleanup'])

    def test_archive_oracle_rejects_duplicate_members(self):
        import tarfile
        from host_filesystem_extended import archive_errors
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            with tarfile.open(root / 'archive', 'w') as archive:
                for _ in range(2):
                    archive.addfile(tarfile.TarInfo('archived'))
            errors, _ = archive_errors(root, {'archive_output': 'append'})
            self.assertEqual(errors, ['archive member set mismatch'])

    def test_effect_oracle_rejects_link_instead_of_regular_copy(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            (root / 'data').write_bytes(DATA)
            (root / 'copy').symlink_to('data')
            errors, _ = effect_errors(root, case('cp', 'bytes', [], effects={'copy': {'content': DATA}}))
            self.assertEqual(errors, ['effect mismatch: copy'])

    def test_archive_oracle_does_not_open_fifo(self):
        from host_filesystem_extended import archive_errors
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            os.mkfifo(root / 'archive')
            errors, _ = archive_errors(root, {'archive_output': 'types'})
            self.assertEqual(errors, ['archive is not a bounded regular file'])

    def test_new_required_contract_failures_are_not_allowed(self):
        row = next(r for r in audit_cases() if r['utility'] == 'readlink')
        self.assertFalse(stderr_matches(row, b''))
        self.assertTrue(stderr_matches(row, b'not a symbolic link\n'))

    def test_df_oracle_checks_percentage_header_and_record_count(self):
        good = b'Filesystem 1024-blocks Used Available Capacity Mounted on\n/dev/example 120 30 70 30% /\n'
        self.assertTrue(stdout_matches('df-portable', good, None, None, {}))
        for bad in (good.replace(b'30%', b'31%'), good + b'junk\n', good.replace(b'1024-blocks', b'512-blocks')):
            self.assertFalse(stdout_matches('df-portable', bad, None, None, {}))

    def test_clause_map_preserves_every_provider_and_normative_section(self):
        root = Path(__file__).resolve().parent
        mapping = json.loads((root / 'host_filesystem_contracts.json').read_text())
        self.assertEqual({r['utility'] for r in mapping['utilities']}, set(UTILITIES))
        ids = {r['id'] for r in list(cases()) + list(audit_cases()) + list(terminal_cases()) + list(extended_cases("Linux")) + list(remaining_cases()) + list(residual_cases()) + list(isolated.cases()) + list(interactive.cases()) + list(decisions.cases()) + list(metadata.cases()) + list(recursive.cases()) + list(path_limits.cases()) + list(cwd_cases.cases()) + list(creation.cases()) + list(output_cases.cases("Linux")) + list(cwd_cases.logical_cases()) + list(magic_cases.cases()) + list(calendar_cases.cases()) + list(reference_cases.cases()) + list(datetime_cases.cases()) + list(timezone_cases.cases()) + list(day_rules.cases()) + list(transition_times.cases()) + list(magic_strings.cases()) + list(magic_messages.cases()) + list(magic_types.cases()) + list(magic_defaults.cases()) + list(link_bytes.cases()) + list(creation.omitted_who_cases()) + list(creation.parent_graph_cases()) + list(removal.cases()) + list(link_graphs.cases()) + list(link_permissions.cases()) + list(touch_permissions.cases()) + list(touch_current.cases()) + list(touch_objects.cases()) + list(ls_blocks.cases()) + list(ls_totals.cases()) + list(ls_identity.cases()) + list(ls_sockets.cases()) + list(ls_visibility.cases()) + list(ls_recursive.cases()) + list(ls_operands.cases()) + list(ls_names.cases()) + list(ls_output.cases("Linux")) + list(ls_utf8.cases()) + list(ls_stream.cases()) + list(ls_long.cases()) + list(ls_modes.cases()) + list(ls_dates.cases()) + list(ls_times.cases()) + list(ls_ctime.cases()) + list(ls_size.cases()) + list(ls_size_links.cases()) + list(ls_time_links.cases()) + list(ls_ctime_links.cases()) + list(ls_time_links.nanosecond_cases()) + list(ls_time_links.precedence_cases()) + list(ls_selectors.cases()) + list(ls_dangling.cases()) + list(ls_dangling.cyclic_cases()) + list(ls_link_limits.cases()) + list(ls_recursive_cycles.cases())}
        for row in mapping['utilities']:
            self.assertFalse(row['full_contract_qualified'])
            self.assertTrue(row['remaining'])
            self.assertTrue(set(row['assertions']) <= ids)
            self.assertEqual(set(row['normative_headings']), set(row['sections']))
            self.assertTrue(all(value['disposition'] for value in row['sections'].values()))
            self.assertEqual(row['owner'], utility_owner(row['utility']))
        self.assertEqual({i for row in mapping['utilities'] for i in row['assertions']}, ids)
        for row in extended_cases('Linux'):
            mapping_row = next(r for r in mapping['utilities'] if r['utility'] == row['utility'])
            bucket = 'strict_provider_audit' if row.get('provider_audit') else 'passing_scope'
            self.assertIn(row['id'], mapping_row['extended_qualification'][bucket])


if __name__ == '__main__':
    unittest.main()
