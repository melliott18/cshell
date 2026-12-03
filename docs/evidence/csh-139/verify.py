"""Check new coverage, retained expectations/failures and exact run provenance."""
import gzip
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'tests'))
from host_filesystem_ls_selectors import cases, output_matches
from host_filesystem_ls_ctime_links import CHANGE_ORDER, clock_matches
from host_filesystem_ls_time_links import LINKS, FILES, TIMES, DAY, timestamp_ranks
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
    mapping = json.loads((ROOT / 'tests/host_filesystem_contracts.json').read_text())
    entry = next(u for u in mapping['utilities'] if u['utility'] == 'ls')
    assert hashlib.sha256((HERE / 'ls.html').read_bytes()).hexdigest() == entry['source_sha256']
    assert set(entry['csh139_assertions']) == set(authored)
    baseline = json.loads((HERE / 'implementation-baseline.json').read_text())
    for name, digest in baseline['unchanged_files'].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name
    residuals = json.loads((ROOT / 'tests/host_filesystem_residuals.json').read_text())
    for row in residuals['utilities']:
        fields = {k: row[k] for k in ('required_environment', 'reason', 'implementation_owner', 'status')}
        assert hashlib.sha256(json.dumps(fields, sort_keys=True).encode()).hexdigest() == baseline['residual_dispositions'][row['utility']]
        assert row['next_owner'] == 'CSH-140'
    assert len(baseline['retained_conditions']) == len(residuals['conditions']) == 4
    for before, after in zip(baseline['retained_conditions'], residuals['conditions']):
        assert dict(before, next_owner='CSH-140') == after
    summary = {}
    previous = HERE.with_name('csh-138')
    capacity = json.loads((HERE / 'linux-report-capacity.json').read_text())
    assert all(capacity[path]['capacity_bytes'] == 512 * 1024 * 1024
               for path in ('/tmp', '/work/build/tests'))
    for platform in platforms:
        commands = json.loads((HERE / f'{platform}-commands.json').read_text())
        statuses = [r['status'] for r in commands]
        observer_retry = platform == 'native' and statuses[0] == 2
        assert statuses == ([2, 2, 1] if observer_retry else [0, 2, 1]), commands
        if observer_retry:
            recovery = json.loads((HERE / 'native-recovery-commands.json').read_text())
            assert len(recovery) == 3 and all(r['status'] == 0 for r in recovery)
            original = read(HERE / 'native-text-observer-failure.json.gz')
            retried = read(HERE / 'native-host-text-results.json.gz')
            assert original['totals'] == {'pass': 863, 'fail': 3, 'unavailable': 2}
            assert retried['totals'] == {'pass': 866, 'fail': 0, 'unavailable': 2}
            failed = {(r['id'], r['mode']): r for r in original['cases'] if r['verdict'] == 'FAIL'}
            assert set(failed) == {(u + '/write-termination', 'direct') for u in ('cat', 'head', 'cmp')}
            for failure in failed.values():
                assert '/usr/bin/sample' in failure['error'] and 'timed out after 4 seconds' in failure['error']
                assert failure['leader_reaped'] and failure['fixture_removed']
            for field in ('source_identity', 'inventory', 'limits', 'binary_sha256'):
                assert original[field] == retried[field], field
            retry_rows = {(r['id'], r['mode']): r for r in retried['cases']}
            assert len(retry_rows) == len(original['cases'])
            for row in original['cases']:
                key = (row['id'], row['mode'])
                other = retry_rows[key]
                assert row.get('expected') == other.get('expected')
                assert other['verdict'] == ('PASS' if key in failed else row['verdict'])
        log = gzip.decompress((HERE / f'{platform}-command-0.log.gz').read_bytes()).decode()
        assert 'Ran 287 tests in ' in log and 'Ran 13 tests in ' in log
        assert 'FAILED (' not in log
        if observer_retry:
            assert log.count('make: ***') == 1 and '[test-host-profile] Error 1' in log
        else:
            assert 'make: ***' not in log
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
        focused = read(HERE / f'{platform}-host-filesystem-ls-time-selectors.json.gz')
        assert keys(new) - keys(old) == keys(focused) == expected
        assert keys(old) <= keys(new)
        assert focused['totals'] == dict(PASS=2304, FAIL=0)
        assert new['totals']['PASS'] == old['totals']['PASS'] + 2304
        assert focused['ticket'] == 'CSH-139' and focused['predecessor'] == 'CSH-138'
        assert not focused['full_contracts_qualified'] and focused['uid'] != 0
        current = {(r['id'], r['mode']): r for r in new['cases']}
        for row in old['cases']:
            assert stable(row) == stable(current[(row['id'], row['mode'])]), row['id']
        manifest = read(HERE / f'{platform}-host-profile-manifest.json.gz')
        for utility, provider in manifest['executables'].items():
            if utility in new['providers']:
                assert provider['sha256'] == new['providers'][utility]['sha256'], utility
        assert focused['providers']['ls'] == new['providers']['ls']
        assert new['providers']['ls']['sha256'] != old['providers']['ls']['sha256']
        patch = ROOT / 'tools/host-profile/vendor/coreutils/ls-time-selector-sort.patch'
        assert manifest['executables']['ls']['source']['patch_sha256'] == hashlib.sha256(patch.read_bytes()).hexdigest()
        assert focused['limits'] == old['limits']
        for row in focused['cases']:
            assert row['verdict'] == 'PASS' and not row['errors'] and row['cleanup']
            assert row['expected'] == serial(authored[row['id']])
            assert row['actual']['status'] == 0 and row['actual']['stderr'] == {'hex': ''}
            env = row['ls_selectors_environment']
            observed = row['ls_selectors_observed']
            assert env['spec'] == authored[row['id']]['ls_selectors']
            assert output_matches(env, bytes.fromhex(row['actual']['stdout']['hex']))
            assert observed['measurements'] == env['before']
            assert clock_matches(env['ctimes'], env['clock_before_ns'])
            assert clock_matches(env['ctimes'], observed['clock_after_ns'])
            assert all(env['ctimes'][a] < env['ctimes'][b] for a, b in zip(CHANGE_ORDER, CHANGE_ORDER[1:]))
            assert env['uid'] == env['euid'] == focused['uid']
            assert row['invocation']['env']['LC_ALL'] == 'C'
            assert row['invocation']['env']['TZ'] == 'UTC0'
            assert env['owners'] and env['groups'] and env['unit_bytes'] == 1024
            assert env['timestamp_step_ns'] == DAY
            for key, times in env['timestamps'].items():
                assert times == {clock + '_ns': STAMP + timestamp_ranks(env['spec'])[clock][key] * DAY for clock in ('mtime', 'atime')}
            for name, content in FILES.items():
                key = 'targets/' + name
                info = env['before'][key]
                assert info['size'] == len(content)
                assert info['mtime_ns'] == STAMP + TIMES['mtime'][key] * DAY
                assert info['atime_ns'] == STAMP + TIMES['atime'][key] * DAY
            for name, target in LINKS.items():
                info = env['before']['links/' + name]
                assert info['size'] == len(target)
                referent = env['before']['targets/' + target.rsplit('/', 1)[1]]
                assert env['referents'][name] == {k: referent[k] for k in ('device', 'inode', 'size')}
                assert info['inode'] != referent['inode']
            assert env['entries'] == dict(links=sorted(LINKS), targets=sorted(FILES))
            if row['mode'] == 'direct':
                assert row['invocation']['args'] == row['expected']['args']
                assert row['executable'] == focused['providers']['ls']['path']
        for suffix in ('audit', 'stock-provider-audit'):
            name = f'{platform}-host-filesystem-{suffix}.json.gz'
            old_report, new_report = read(previous / name), read(HERE / name)
            assert keys(new_report) - keys(old_report) == (expected if suffix == 'audit' else set()), name
            old_failed, new_failed = keys(old_report, True), keys(new_report, True)
            assert old_failed <= new_failed, name
            expected_failures = ({(r['id'], mode) for r in authored.values()
                                  if r['ls_selectors']['switches'] in ('tSu', 'tSc', 'tcSu', 'tuSc')
                                  or (platform == 'native' and r['ls_selectors']['graph'] == 'operands'
                                      and r['ls_selectors']['follow'] == 'H')
                                  for mode in ('direct', 'string', 'file', 'stdin')}
                                 if suffix == 'audit' else set())
            # Apple's two defects cancel in short -H operand output for these
            # ctime sequences: physical-link size order equals referent ctime
            # order. Long fields still expose the wrong metadata. No fixture
            # expectation changes and no failing assertion becomes an allowance.
            coincident = ({(r['id'], mode) for r in authored.values()
                           if r['ls_selectors']['switches'] in ('tSc', 'tuSc')
                           and r['ls_selectors']['graph'] == 'operands'
                           and r['ls_selectors']['follow'] == 'H'
                           and r['ls_selectors']['form'] == '1'
                           for mode in ('direct', 'string', 'file', 'stdin')}
                          if platform == 'native' and suffix == 'audit' else set())
            expected_failures -= coincident
            assert new_failed - old_failed == expected_failures, name
            for row in new_report['cases']:
                if row['id'] in authored:
                    failed = (row['id'], row['mode']) in expected_failures
                    assert row['verdict'] == ('FAIL' if failed else 'PASS') and row['cleanup']
                    assert row['errors'] == (['stdout mismatch'] if failed else [])
                    assert row['expected'] == serial(authored[row['id']])
                    if (row['id'], row['mode']) in coincident:
                        assert output_matches(row['ls_selectors_environment'], bytes.fromhex(row['actual']['stdout']['hex']))
            by_key = {(r['id'], r['mode']): r for r in new_report['cases']}
            for row in old_report['cases']:
                other = by_key[(row['id'], row['mode'])]
                assert stable(row) == stable(other) and row['verdict'] == other['verdict'], row['id']
        summary[platform] = dict(reports=reports, required_command_passed=commands[0]['status'] == 0,
                                 required_recipes_completed=True, observer_retry=observer_retry)
    (HERE / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print('PASS:', ', '.join(platforms), '2304 new assertions per platform; predecessor expectations, stock failures, provenance and cleanup retained.')


if __name__ == '__main__':
    verify(tuple(sys.argv[1:]) or ('native', 'linux'))
