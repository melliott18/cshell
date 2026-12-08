"""Verify the unchanged CSH-142 native evidence and CSH-143 Linux completion."""
import importlib.util
import gzip
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('csh142_verify', HERE.with_name('csh-142') / 'verify.py')
verifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verifier)

if __name__ == '__main__':
    # The original failure stays a failure. An unchanged complete replay is
    # separately checked by CSH-142's verifier; it does not establish a cause.
    initial = gzip.decompress((HERE / 'linux-command-3.log.gz').read_bytes()).decode()
    assert initial.count('\nFAIL: ') == 1 and '\nERROR: ' not in initial
    assert "(case='ls/link-limits-operands-physical-l-F-1')" in initial
    assert "['resolution chain boundary changed: 031'] != []" in initial
    assert 'Ran 307 tests in ' in initial and 'FAILED (failures=1)' in initial
    stress = [json.loads(line) for line in gzip.decompress(
        (HERE / 'linux-boundary-stress.log.gz').read_bytes()).decode().splitlines()]
    assert stress[0]['uid'] == 10001
    assert stress[-1]['iterations'] == 10000 and stress[-1]['rechecks_per_chain'] == 5
    assert stress[-1]['failures'] == len(stress[1:-1]) == 32
    for record in stress[1:-1]:
        if 'observed' in record:
            changed = [(record['chain']['probes'][key], value)
                       for key, value in record['observed'].items()
                       if value != record['chain']['probes'][key]]
            assert changed and set(changed) == {(0, 40)}
        else:
            assert record['errors'] and all(error.startswith('resolution chain boundary changed: ')
                                            for error in record['errors'])
    verifier.verify(('native', 'linux'), evidence_dirs={'linux': HERE},
                    summary_path=HERE / 'summary.json', unqualified_profile_failures={
                        'linux': [('ls/link-limits-directory-H-l-p-0', 'stdin',
                                   ['resolution chain boundary changed: 029'])]})
    path = HERE / 'summary.json'
    summary = json.loads(path.read_text())
    summary['linux']['initial_harness_failure'] = dict(
        test='test_ls_link_limits_matrix_and_independent_oracle',
        case='ls/link-limits-operands-physical-l-F-1',
        observation='resolution chain boundary changed: 031',
        cause='unconfirmed', owner='CSH-143', resolved=False)
    summary['linux']['qualification_passed'] = False
    summary['linux']['boundary_stress'] = stress[-1]
    path.write_text(json.dumps(summary, indent=2) + '\n')
    print('Evidence integrity verified; Linux qualification remains BLOCKED by retained boundary failures.')
    sys.exit(1)
