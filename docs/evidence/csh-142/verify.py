"""Verify measured boundaries, unchanged predecessor cases and residual ownership."""
import ast
import gzip
import hashlib
import json
from pathlib import Path
import stat
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'tests'))
from host_filesystem_ls_link_limits import cases, BROKEN, ROOT as LIST_ROOT, CHAIN, MAX_LINKS
from host_filesystem_ls_dangling import output_matches, diagnostics_match, follows
from host_filesystem_metadata import STAMP
from host_utilities import serial, source_identity


def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def keys(report, failed=False):
    return {(r['id'], r['mode']) for r in report['cases'] if not failed or r['verdict'] == 'FAIL'}


def stable(row):
    result = dict(row['expected'])
    for name in ('cwd_identity', 'creation_existing_identity', 'creation_preserved'):
        result.pop(name, None)
    return result


def transfer(value):
    if isinstance(value, dict):
        return {k: transfer(v) for k, v in value.items()}
    if isinstance(value, list):
        return [transfer(v) for v in value]
    return 'CSH-142' if value == 'CSH-141' else value


def verify(platforms, evidence_dirs=None, summary_path=None, unqualified_profile_failures=None):
    """Check evidence integrity; explicitly retained failures remain unqualified.

    The default CLI still requires the original acceptance conditions. A caller
    auditing known failed evidence must expose unqualified_profile_failures and
    return a failing qualification status, as the CSH-143 wrapper does.
    """
    baseline = json.loads((HERE / 'baseline.json').read_text())
    for name, digest in baseline['unchanged_files'].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name
    text = (ROOT / 'tests/test_host_filesystem.py').read_text()
    methods = {n.name: hashlib.sha256(ast.get_source_segment(text, n).encode()).hexdigest()
               for n in ast.walk(ast.parse(text)) if isinstance(n, ast.FunctionDef)}
    for name, digest in baseline['harness_methods'].items():
        if name not in ('test_complete_unique_case_inventory', 'test_clause_map_preserves_every_provider_and_normative_section'):
            assert methods[name] == digest, name
    residuals = json.loads((ROOT / 'tests/host_filesystem_residuals.json').read_text())
    assert len(residuals['utilities']) == 21 and len(residuals['conditions']) == 4
    assert residuals['conditions'] == transfer(baseline['residuals']['conditions'])
    prior = {r['utility']: r for r in baseline['residuals']['utilities']}
    authored = {r['id']: r for r in cases()}
    expected = {(name, mode) for name in authored for mode in ('direct', 'string', 'file', 'stdin')}
    assert len(authored) == 180 and len(expected) == 720
    for row in residuals['utilities']:
        old = prior[row['utility']]
        for field in ('status', 'next_owner', 'implementation_owner', 'reason', 'required_environment'):
            assert row[field] == transfer(old[field]), (row['utility'], field)
        assert row['remaining'].startswith(old['remaining'])
        assert set(row['assertions']) - set(old['assertions']) == (set(authored) if row['utility'] == 'ls' else set())
        for field in old:
            if field.endswith('_assertions'):
                assert row[field] == old[field]
    mapping = json.loads((ROOT / 'tests/host_filesystem_contracts.json').read_text())
    ls = next(r for r in mapping['utilities'] if r['utility'] == 'ls')
    assert set(ls['csh142_assertions']) == set(authored)
    assert hashlib.sha256((HERE.with_name('csh-139') / 'ls.html').read_bytes()).hexdigest() == ls['source_sha256']
    result = {}
    for label in platforms:
        evidence = (evidence_dirs or {}).get(label, HERE)
        retained_failures = (unqualified_profile_failures or {}).get(label)
        commands = json.loads((evidence / f'{label}-commands.json').read_text())
        assert len(commands) == 10
        assert all(r['status'] == r['expected_status'] for i, r in enumerate(commands) if i not in (3, 6)), commands
        recovered = commands[3]['status'] != 0
        recovery = None
        if recovered:
            recovery = json.loads((evidence / f'{label}-harness-recovery.json').read_text())
            assert recovery['status'] == 0 and recovery['original_status'] == commands[3]['status']
            harness_name = recovery['log'] + '.gz'
        else:
            harness_name = f'{label}-command-3.log.gz'
        harness = gzip.decompress((evidence / harness_name).read_bytes()).decode()
        assert 'Ran 307 tests in ' in harness and '\nOK\n' in harness and 'FAILED' not in harness
        assert 'Ran 13 tests in ' in gzip.decompress((evidence / f'{label}-command-2.log.gz').read_bytes()).decode()
        files = source_identity()['files']
        for header in ('host-test-provider.h', 'host-newgrp-provider.h'):
            files['build/' + header] = hashlib.sha256(gzip.decompress((evidence / f'{label}-{header}.gz').read_bytes())).hexdigest()
        source_hash = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
        if recovery is not None:
            assert recovery['source_identity']['sha256'] == source_hash
        clock_recovery = None
        replay = {}
        if retained_failures:
            assert commands[6]['status'] == 1
        elif commands[6]['status'] != 0:
            assert label == 'native' and commands[6]['status'] == 1
            clock_recovery = json.loads((evidence / 'native-clock-recovery.json').read_text())
            assert clock_recovery['status'] == 0 and clock_recovery['source_identity']['sha256'] == source_hash
            clock_report = read(evidence / 'native-host-filesystem-touch-current.json.gz')
            assert clock_report['source_identity']['sha256'] == source_hash
            assert clock_report['totals'] == {'PASS': 240, 'FAIL': 0}
            assert all(r['cleanup'] and not r['errors'] for r in clock_report['cases'])
            replay = {(r['id'], r['mode']): r for r in clock_report['cases']}
        reports = {}
        for suffix in ('profile', 'ls-link-limits', 'ls-dangling', 'ls-cyclic', 'provider-audit', 'audit', 'stock-provider-audit'):
            report = read(evidence / f'{label}-host-filesystem-{suffix}.json.gz')
            assert report['source_identity']['sha256'] == source_hash, (label, suffix)
            assert all(r['cleanup'] for r in report['cases']), (label, suffix)
            if suffix not in ('audit', 'stock-provider-audit') and not (suffix == 'profile' and (clock_recovery or retained_failures)):
                assert report['totals']['FAIL'] == 0
            assert not report['full_contracts_qualified'] and report['uid'] != 0
            reports[suffix] = report
        current, focused = reports['profile'], reports['ls-link-limits']
        old = read(HERE.with_name('csh-141') / f'{label}-host-filesystem-profile.json.gz')
        previous_inputs, current_inputs = old['source_identity']['files'], current['source_identity']['files']
        assert {p for p in previous_inputs if previous_inputs[p] != current_inputs.get(p)} == {
            'Makefile', 'tests/host_contracts.json', 'tests/host_filesystem.py',
            'tests/host_filesystem_contracts.json', 'tests/host_filesystem_ls_dangling.py',
            'tests/host_filesystem_residuals.json', 'tests/test_host_filesystem.py'}
        assert set(current_inputs) - set(previous_inputs) == {'tests/host_filesystem_ls_link_limits.py'}
        assert focused['ticket'] == 'CSH-142' and focused['predecessor'] == 'CSH-141'
        assert focused['totals'] == {'PASS': 720, 'FAIL': 0}
        assert keys(current) - keys(old) == keys(focused) == expected
        failures = [r for r in current['cases'] if r['verdict'] == 'FAIL']
        if retained_failures:
            assert [(r['id'], r['mode'], r['errors']) for r in failures] == retained_failures
        elif clock_recovery:
            assert [(r['id'], r['mode'], r['errors']) for r in failures] == [('touch/current-existing-777-access', 'file', ['touch clock interval moved or is invalid'])]
            clock = failures[0]['touch_current_observed']
            assert clock['end']['realtime_ns'] < clock['start']['realtime_ns']
            assert clock['end']['monotonic_ns'] > clock['start']['monotonic_ns']
        else:
            assert not failures
        assert current['totals']['PASS'] == old['totals']['PASS'] + 720 - len(failures)
        assert focused['limits'] == old['limits']
        by_key = {(r['id'], r['mode']): r for r in current['cases']}
        for row in old['cases']:
            other = by_key[(row['id'], row['mode'])]
            if other['verdict'] == 'FAIL' and clock_recovery:
                recovered_row = replay[(row['id'], row['mode'])]
                assert stable(other) == stable(recovered_row)
                other = recovered_row
            assert stable(row) == stable(other) and row['verdict'] == other['verdict'], row['id']
        manifest = read(evidence / f'{label}-manifest.json.gz')
        for name, provider in manifest['executables'].items():
            if name in current['providers']:
                assert provider['sha256'] == current['providers'][name]['sha256'], name
        assert focused['providers']['ls'] == current['providers']['ls']
        assert focused['binary_sha256'] == current['binary_sha256'] == old['binary_sha256']
        assert focused['providers']['ls']['sha256'] == old['providers']['ls']['sha256']
        limits = set()
        error_number = 62 if label == 'native' else 40
        for row in focused['cases']:
            env = row['ls_dangling_environment']
            chain = env['chain']
            limit = chain['limit']
            limits.add(limit)
            assert 2 <= limit < MAX_LINKS
            assert chain['first_failure'] == limit + 1 and chain['max_links'] == MAX_LINKS
            assert chain['probes'] == {f'{i:03d}': 0 if i <= limit else error_number for i in range(1, limit + 2)}
            assert chain['links'] == {f'{i:03d}': '../' + LIST_ROOT + '/z-file' if i == 1 else f'{i - 1:03d}' for i in range(1, limit + 2)}
            assert tuple(chain['identity']) == (env['before']['z-file']['device'], env['before']['z-file']['inode'])
            assert env['spec'] == {**authored[row['id']]['ls_dangling'], 'links': {
                'b-boundary': f'../{CHAIN}/{limit - 1:03d}', 'c-over': f'../{CHAIN}/{limit:03d}',
                'd-over-two': f'../{CHAIN}/{limit + 1:03d}', 'e-valid': 'z-file'}}
            assert env['probes'] == {n: {'lstat_type': 'symlink', 'stat_errno': error_number} for n in BROKEN}
            for name, info in chain['before'].items():
                assert stat.S_ISLNK(info['mode']) and info['mtime_ns'] == STAMP
                assert info['size'] == len(chain['links'][name]) and info['inode'] > 0
            assert row['expected'] == serial(authored[row['id']])
            assert row['verdict'] == 'PASS' and not row['errors'] and row['cleanup']
            assert row['ls_dangling_observed'] == env['before']
            assert output_matches(env, bytes.fromhex(row['actual']['stdout']['hex']))
            assert diagnostics_match(authored[row['id']], bytes.fromhex(row['actual']['stderr']['hex']), focused['providers']['ls']['path'])
            assert row['actual']['status'] == ((2 if env['spec']['graph'] == 'operands' else 1) if follows(env['spec']) else 0)
        stock = {}
        for suffix in ('audit', 'stock-provider-audit'):
            before = read(HERE.with_name('csh-141') / f'{label}-host-filesystem-{suffix}.json.gz')
            after = reports[suffix]
            assert keys(after) - keys(before) == (expected if suffix == 'audit' else set())
            assert keys(before, True) <= keys(after, True)
            by_key = {(r['id'], r['mode']): r for r in after['cases']}
            for row in before['cases']:
                other = by_key[(row['id'], row['mode'])]
                assert stable(row) == stable(other) and row['verdict'] == other['verdict'], (label, suffix, row['id'])
            added = keys(after, True) - keys(before, True)
            expected_added = ({(r['id'], mode) for r in authored.values() if follows(r['ls_dangling']) for mode in ('direct', 'string', 'file', 'stdin')}
                              if label == 'native' and suffix == 'audit' else set())
            assert added == expected_added
            for row in after['cases']:
                if row['id'] in authored:
                    assert row['phase'] == 'assertion' and 'error' not in row
                    assert set(row['errors']) <= {'stdout mismatch', 'stderr mismatch', 'status mismatch'}
                    assert row['ls_dangling_observed'] == row['ls_dangling_environment']['before']
            stock[suffix] = dict(totals=after['totals'], new_failure_identities=sorted(added))
        if label == 'linux':
            assert current['uid'] == current['gid'] == 10001
            assert set(json.loads((evidence / 'linux-capacity.json').read_text()).values()) == {512 * 1024 * 1024}
        result[label] = dict(clock_replay_passed=bool(clock_recovery), harness_recovery_passed=bool(recovery), totals={k: v['totals'] for k, v in reports.items()}, measured_limits=sorted(limits),
                             source_sha256=source_hash, provider_sha256=focused['providers']['ls']['sha256'], stock=stock)
        if retained_failures:
            result[label]['unqualified_profile_failures'] = retained_failures
    (summary_path or HERE / 'summary.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: dict(totals=v['totals'], measured_limits=v['measured_limits']) for k, v in result.items()}, indent=2))

    return result


if __name__ == '__main__':
    verify(sys.argv[1:] or ('native', 'linux'))
