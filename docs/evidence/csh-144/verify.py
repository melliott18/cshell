"""Verify CSH-144 qualification without modifying CSH-142/143 history."""
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
spec = importlib.util.spec_from_file_location('csh142_verify', HERE.with_name('csh-142') / 'verify.py')
verifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verifier)


def records(path):
    return [json.loads(line) for line in gzip.decompress(path.read_bytes()).decode().splitlines()]


def stability(evidence, when):
    command = json.loads((evidence / f'linux-stability-{when}.json').read_text())
    assert command['status'] == 0
    assert command['argv'][-2:] == ['--iterations', '10000']
    rows = records(evidence / f'linux-stability-{when}.log.gz')
    assert len(rows) == 2, 'any intermediate record is a failed probe'
    assert rows[0]['uid'] == 10001
    assert rows[-1]['iterations'] == 10000
    assert rows[-1]['rechecks_per_chain'] == 5 and rows[-1]['failures'] == 0
    return rows[-1]


def compare(row, passing):
    assert row['uid'] == 10001 and row['iterations'] == 100000
    assert set(row['failures']) == {'dotdot', 'absolute', 'local'}
    assert bool(any(row['failures'].values())) != passing
    for failures in row['failures'].values():
        for iteration, depth, observed in failures:
            assert 0 <= iteration < 100000
            assert 20 < depth <= 40 and observed == 40


def main():
    for name, digest in json.loads((HERE / 'history-sha256.json').read_text()).items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name
    before, after = (json.loads((HERE / f'isolated-graphs-{when}.json').read_text())
                     for when in ('before', 'after'))
    compare(before, True)
    compare(after, True)
    controlled, supervisor = records(HERE / 'isolated-mount-churn.log.gz')
    compare(controlled, False)
    assert controlled['uname'][2] == before['uname'][2] == after['uname'][2]
    assert supervisor['cleanup'] and supervisor['mount_cycles'] > 0
    assert supervisor['probe_status'] == 1
    failed = HERE / 'csh144-linux-timer-failure'
    failed_command = json.loads((failed / 'linux-stability-before.json').read_text())
    failed_probes = records(failed / 'linux-stability-before.log.gz')
    assert failed_command['status'] == 1
    assert failed_probes[-1]['iterations'] == 10000
    assert failed_probes[-1]['failures'] == len(failed_probes[1:-1]) == 8
    assert not (failed / 'linux-commands.json').exists()
    probes = {when: stability(HERE, when) for when in ('before', 'after')}
    for label in ('native', 'linux'):
        commands = json.loads((HERE / f'{label}-commands.json').read_text())
        assert len(commands) == 10 and all(r['status'] == r['expected_status'] for r in commands)
    image = json.loads((HERE / 'rebuilt-image.json').read_text())[0]
    container = json.loads((HERE / 'linux-container-final.json').read_text())[0]
    assert container['Image'] == image['Id']
    assert container['State']['Status'] == 'exited' and container['State']['ExitCode'] == 0
    assert not container['State']['OOMKilled'] and not container['State']['Error']
    assert container['HostConfig']['NetworkMode'] == 'none'
    historical = json.loads((HERE.with_name('csh-143') / 'summary.json').read_text())
    assert historical['linux']['qualification_passed'] is False
    assert historical['linux']['totals']['profile']['FAIL'] == 1
    result = verifier.verify(('native', 'linux'), {'native': HERE, 'linux': HERE}, HERE / 'summary.json')
    result['linux']['qualification_passed'] = True
    result['linux']['image_id'] = image['Id']
    result['linux']['stability'] = probes
    result['linux']['controlled_mount_activity'] = {
        'failures': {k: len(v) for k, v in controlled['failures'].items()}, **supervisor}
    result['acceptance'] = {
        'scope': 'unchanged CSH-142 bounded qualification on an isolated Linux kernel',
        'historical_shared_kernel_failures_preserved': True,
        'full_contracts_qualified': False,
        'remaining_gates': ['CSH-139 through CSH-143 integration'],
        'residual_owner': 'CSH-142'}
    (HERE / 'summary.json').write_text(json.dumps(result, indent=2) + '\n')
    print('CSH-144 bounded qualification passed; prerequisite integration and residual contracts remain open.')


if __name__ == '__main__':
    main()
