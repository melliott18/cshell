"""Verify bounded coverage without losing predecessor failures or provenance."""
import ast
import errno
import gzip
import hashlib
import json
import re
from pathlib import Path
import stat
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'tests'))
from host_filesystem_ls_dangling import cases, output_matches, diagnostics_match, follows, FILES, LINKS, BROKEN
from host_filesystem_metadata import STAMP
from host_utilities import source_identity, serial


def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def keys(report, failed=False):
    return {(r['id'], r['mode']) for r in report['cases'] if not failed or r['verdict'] == 'FAIL'}


def stable(row):
    result = dict(row['expected'])
    for field in ('cwd_identity', 'creation_existing_identity', 'creation_preserved'):
        result.pop(field, None)
    return result


def verify(platforms=('native', 'linux')):
    assert set(platforms) <= {'native', 'linux'}
    authored = {r['id']: r for r in cases()}
    expected = {(name, mode) for name in authored for mode in ('direct', 'string', 'file', 'stdin')}
    assert len(authored) == 180 and len(expected) == 720
    mapping = json.loads((ROOT / 'tests/host_filesystem_contracts.json').read_text())
    entry = next(u for u in mapping['utilities'] if u['utility'] == 'ls')
    assert hashlib.sha256((HERE.with_name('csh-139') / 'ls.html').read_bytes()).hexdigest() == entry['source_sha256']
    assert set(entry['csh140_assertions']) == set(authored)
    baseline = json.loads((HERE / 'implementation-baseline.json').read_text())
    for name, digest in baseline['unchanged_files'].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name
    retry = baseline['retried_test']
    source = (ROOT / retry['path']).read_text()
    node = next(n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.FunctionDef) and n.name == retry['name'])
    assert hashlib.sha256(ast.get_source_segment(source, node).encode()).hexdigest() == retry['sha256']
    residuals = json.loads((ROOT / 'tests/host_filesystem_residuals.json').read_text())
    for row in residuals['utilities']:
        fields = {k: row[k] for k in ('required_environment', 'reason', 'implementation_owner', 'status', 'next_owner')}
        assert fields == baseline['residual_dispositions'][row['utility']]
        assert row['remaining'].startswith(baseline['remaining_contracts'][row['utility']])
    assert residuals['conditions'] == baseline['retained_conditions']
    assert len(residuals['utilities']) == 21 and len(residuals['conditions']) == 4
    previous = HERE.with_name('csh-139')
    summary = {}
    if 'linux' in platforms:
        capacity = json.loads((HERE / 'linux-report-capacity.json').read_text())
        assert all(capacity[path]['capacity_bytes'] == 512 * 1024 * 1024
                   for path in ('/tmp', '/work/build/tests'))
    for platform in platforms:
        commands = json.loads((HERE / f'{platform}-commands.json').read_text())
        statuses = [r['status'] for r in commands]
        harness_retry = platform == 'linux' and statuses[0] == 2
        assert statuses == ([2, 2, 1] if harness_retry else [0, 2, 1]), commands
        if harness_retry:
            recovery = json.loads((HERE / 'linux-recovery-commands.json').read_text())
            assert [r['status'] for r in recovery] == [0, 0, 1]
            partial = gzip.decompress((HERE / 'linux-recovery-2.log.gz').read_bytes()).decode()
            assert "FileNotFoundError: [Errno 2] No such file or directory: '/work/build/tests/host_utility_helper'" in partial
            completion = json.loads((HERE / 'linux-completion-commands.json').read_text())
            assert len(completion) == 6 and all(r['status'] == 0 for r in completion)
            helpers = json.loads((HERE / 'linux-completion-helper-sha256.json').read_text())
            assert set(helpers) == set(completion[0]['argv'][1:])
            assert all(re.fullmatch('[a-f0-9]{64}', value) for value in helpers.values())
            old_utility = read(previous / 'linux-host-profile-results.json.gz')
            new_utility = read(HERE / 'linux-host-profile-results.json.gz')
            assert helpers['build/tests/host_utility_helper'] == old_utility['helper_sha256'] == new_utility['helper_sha256']
            assert helpers['build/tests/host_printf_faults'] == old_utility['printf_faults']['sha256'] == new_utility['printf_faults']['sha256']
            old_languages = read(previous / 'linux-host-languages-profile-results.json.gz')
            new_languages = read(HERE / 'linux-host-languages-profile-results.json.gz')
            assert helpers['build/tests/host_ed_faults'] == old_languages['ed_faults']['sha256'] == new_languages['ed_faults']['sha256']
            retry_log = gzip.decompress((HERE / 'linux-recovery-0.log.gz').read_bytes()).decode()
            assert 'Ran 1 test in ' in retry_log and '\nOK\n' in retry_log
            assert 'test_nested_timeout_after_decline_cleans_every_terminal_mode' in recovery[0]['argv']
        assert len(commands[0]['argv'][2:]) == 59
        log = gzip.decompress((HERE / f'{platform}-command-0.log.gz').read_bytes()).decode()
        assert 'Ran 293 tests in ' in log and 'Ran 13 tests in ' in log
        if harness_retry:
            assert log.count('FAILED (failures=1)') == 1
            assert len(re.findall(r'^FAIL: ', log, re.M)) == 1 and not re.search(r'^ERROR: ', log, re.M)
            assert "test_nested_timeout_after_decline_cleans_every_terminal_mode) (mode='pty-string')" in log
            assert 'AssertionError: ProcessLookupError not raised' in log
            assert log.count('make: ***') == 1 and 'test-host-inventory] Error 1' in log
            assert "Target 'test-host-profile' not remade because of errors" in log
        else:
            assert 'FAILED (' not in log and 'make: ***' not in log
        files = dict(source_identity()['files'])
        for header in ('host-test-provider.h', 'host-newgrp-provider.h'):
            files['build/' + header] = hashlib.sha256(gzip.decompress((HERE / f'{platform}-{header}.gz').read_bytes())).hexdigest()
        digest = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
        reports = {}
        for path in HERE.glob(platform + '-host-*.json.gz'):
            report = read(path)
            if 'source_identity' not in report:
                continue
            assert report['source_identity']['sha256'] == digest, path
            if 'filesystem' in path.name:
                assert all(r['cleanup'] for r in report['cases']), path
            if not path.name.endswith(('-filesystem-audit.json.gz', '-stock-provider-audit.json.gz')):
                assert report['totals'].get('FAIL', report['totals'].get('failed', report['totals'].get('fail'))) == 0, path
                assert report['totals'].get('gaps', 0) == 0, path
            reports[path.name] = report['totals']
        old = read(previous / f'{platform}-host-filesystem-profile.json.gz')
        new = read(HERE / f'{platform}-host-filesystem-profile.json.gz')
        focused = read(HERE / f'{platform}-host-filesystem-ls-dangling.json.gz')
        assert keys(new) - keys(old) == keys(focused) == expected
        assert keys(old) <= keys(new)
        assert focused['totals'] == dict(PASS=720, FAIL=0)
        assert new['totals']['PASS'] == old['totals']['PASS'] + 720
        assert focused['ticket'] == 'CSH-140' and focused['predecessor'] == 'CSH-139'
        assert not focused['full_contracts_qualified'] and focused['uid'] != 0
        current = {(r['id'], r['mode']): r for r in new['cases']}
        for row in old['cases']:
            other = current[(row['id'], row['mode'])]
            assert stable(row) == stable(other) and row['verdict'] == other['verdict'], row['id']
        manifest = read(HERE / f'{platform}-host-profile-manifest.json.gz')
        for utility, provider in manifest['executables'].items():
            if utility in new['providers']:
                assert provider['sha256'] == new['providers'][utility]['sha256'], utility
        assert focused['providers']['ls'] == new['providers']['ls']
        if harness_retry:
            identity = json.loads((HERE / 'linux-recovery-identity.json').read_text())
            assert identity == json.loads((HERE / 'linux-completion-identity.json').read_text())
            assert identity['uid'] == identity['gid'] == new['uid'] == new['gid'] == 10001
            assert set(identity['capacity_bytes'].values()) == {512 * 1024 * 1024}
            assert identity['source_identity'] == focused['source_identity'] == new['source_identity']
            assert identity['binary_sha256'] == focused['binary_sha256'] == new['binary_sha256']
            assert identity['manifest_sha256'] == hashlib.sha256(gzip.decompress((HERE / 'linux-host-profile-manifest.json.gz').read_bytes())).hexdigest()
        patch = ROOT / 'tools/host-profile/vendor/coreutils/ls-time-selector-sort.patch'
        assert manifest['executables']['ls']['source']['patch_sha256'] == hashlib.sha256(patch.read_bytes()).hexdigest()
        assert focused['limits'] == old['limits']
        for row in focused['cases']:
            assert row['verdict'] == 'PASS' and not row['errors'] and row['cleanup']
            assert row['expected'] == serial(authored[row['id']])
            env = row['ls_dangling_environment']
            spec = authored[row['id']]['ls_dangling']
            assert env['spec'] == spec
            expected_status = (2 if spec['graph'] == 'operands' else 1) if follows(spec) else 0
            assert row['actual']['status'] == expected_status
            stderr = bytes.fromhex(row['actual']['stderr']['hex'])
            assert diagnostics_match(authored[row['id']], stderr, focused['providers']['ls']['path'])
            assert output_matches(env, bytes.fromhex(row['actual']['stdout']['hex']))
            assert row['ls_dangling_observed'] == env['before']
            assert env['uid'] == env['euid'] == focused['uid']
            assert row['invocation']['env']['LC_ALL'] == 'C'
            assert row['invocation']['env']['TZ'] == 'UTC0'
            assert env['probes'] == {n: dict(lstat_type='symlink', stat_errno=errno.ENOENT) for n in BROKEN}
            for name, content in {**FILES, **LINKS}.items():
                info = env['before'][name]
                assert info['size'] == len(content) and info['mtime_ns'] == STAMP
                assert stat.S_IFMT(info['mode']) == (stat.S_IFLNK if name in LINKS else stat.S_IFREG)
            if row['mode'] == 'direct':
                assert row['invocation']['args'] == row['expected']['args']
                assert row['executable'] == focused['providers']['ls']['path']
        stock = {}
        for suffix in ('audit', 'stock-provider-audit'):
            name = f'{platform}-host-filesystem-{suffix}.json.gz'
            old_report, new_report = read(previous / name), read(HERE / name)
            assert keys(new_report) - keys(old_report) == (expected if suffix == 'audit' else set()), name
            assert keys(old_report) <= keys(new_report)
            assert keys(old_report, True) <= keys(new_report, True), name
            added_failures = ({(r['id'], mode) for r in authored.values() if follows(r['ls_dangling'])
                               for mode in ('direct', 'string', 'file', 'stdin')}
                              if platform == 'native' and suffix == 'audit' else set())
            assert keys(new_report, True) - keys(old_report, True) == added_failures, name
            by_key = {(r['id'], r['mode']): r for r in new_report['cases']}
            for row in old_report['cases']:
                other = by_key[(row['id'], row['mode'])]
                assert stable(row) == stable(other) and row['verdict'] == other['verdict'], row['id']
            for row in new_report['cases']:
                if row['id'] in authored:
                    assert row['expected'] == serial(authored[row['id']]) and row['cleanup']
                    assert row['phase'] != 'setup' and 'error' not in row
                    assert set(row['errors']) <= {'stdout mismatch', 'stderr mismatch', 'status mismatch'}
                    assert row['ls_dangling_environment']['before'] == row['ls_dangling_observed']
                    if (row['id'], row['mode']) in added_failures:
                        assert row['errors'] == ['status mismatch', 'stdout mismatch', 'stderr mismatch']
                        assert row['actual']['status'] == 0 and row['actual']['stderr'] == {'hex': ''}
                        out = bytes.fromhex(row['actual']['stdout']['hex'])
                        for broken in BROKEN:
                            if row['expected']['ls_dangling']['graph'] == 'operands':
                                assert str(row['ls_dangling_environment']['before'][broken]['inode']).encode() in out
                            else:
                                assert broken.encode() not in out
                    else:
                        assert row['verdict'] == 'PASS' and not row['errors']
            stock[suffix] = dict(totals=new_report['totals'], new_failure_identities=sorted(keys(new_report, True) - keys(old_report, True)))
        summary[platform] = dict(reports=reports, required_command_passed=not harness_retry, required_recipes_completed=True, harness_retry=harness_retry, tmpfs_helper_rebuild=harness_retry, stock=stock,
                                 provider_sha256=focused['providers']['ls']['sha256'], source_sha256=digest)
    if 'linux' in platforms:
        for name, code in (('linux-container', 1), ('linux-recovery-container', 1), ('linux-completion-container', 0)):
            state = json.loads((HERE / (name + '.json')).read_text())[0]['State']
            assert state['Status'] == 'exited' and state['ExitCode'] == code
        cleanup = json.loads((HERE / 'linux-cleanup.json').read_text())
        assert cleanup['removed_containers'] == ['cshell-csh140-validation', 'cshell-csh140-recovery', 'cshell-csh140-completion']
        assert cleanup['removed_image'] == 'cshell-test:csh-140-recovery' and cleanup['native_fixture_root_empty']
    (HERE / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print('PASS:', ', '.join(platforms), '720 new assertions per platform; predecessor expectations, stock failures, provenance and cleanup retained.')


if __name__ == '__main__':
    verify(tuple(sys.argv[1:]) or ('native', 'linux'))
