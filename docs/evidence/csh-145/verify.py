"""Recheck retained CSH-145 records, source identities and unchanged history."""
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'tests'))
import host_filesystem_ls_recursive as recursive
import host_filesystem_ls_recursive_cycles as cycles
import host_filesystem_ls_dangling as dangling
from host_utilities import source_identity


def load(name):
    return json.loads(gzip.decompress((HERE / (name + '.json.gz')).read_bytes()))


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify():
    summary = {}
    current_sources = {name: digest for name, digest in source_identity()["files"].items()
                       if not name.startswith("build/")}
    for platform in ('native', 'linux'):
        reports = {}
        for selection, generator in (('recursive-cycles', cycles.cases),
                                     ('recursive', recursive.cases),
                                     ('cyclic', dangling.cyclic_cases)):
            report = load(platform + '-' + selection)
            rows = {row['id']: row for row in generator()}
            expected = {(name, mode) for name in rows for mode in ('direct', 'string', 'file', 'stdin')}
            records = report['cases']
            require(len(records) == len(expected) and {(r['id'], r['mode']) for r in records} == expected,
                    platform + '/' + selection + ': missing/duplicate assertions')
            require(report['totals'] == {'PASS': len(expected), 'FAIL': 0}, 'failed totals')
            require(report['uid'] != 0 and not report['full_contracts_qualified'], 'incorrect scope/identity')
            require({name: digest for name, digest in report['source_identity']['files'].items()
                     if not name.startswith('build/')} == current_sources, 'source set/hash mismatch')
            for name, digest in report['source_identity']['files'].items():
                if name.startswith('build/'):
                    continue  # Generated provider paths differ by platform; hashes remain in each report.
                require(sha(ROOT / name) == digest, 'source changed: ' + name)
            for record in records:
                require(record['verdict'] == 'PASS' and not record['errors'] and record['cleanup'], 'failed assertion/cleanup')
                if selection == 'recursive-cycles':
                    env = record['ls_recursive_cycles_environment']
                    require(env['spec'] == rows[record['id']]['ls_recursive_cycles'], 'cycle specification mismatch')
                    require(env['before'] == record['ls_recursive_cycles_observed'], 'cycle metadata changed')
                    require(cycles.output_matches(env, bytes.fromhex(record['actual']['stdout']['hex'])), 'cycle output mismatch')
                    require(cycles.diagnostics_match(rows[record['id']], bytes.fromhex(record['actual']['stderr']['hex']),
                                                    report['providers']['ls']['path']), 'cycle diagnostic mismatch')
                    expected_error = cycles.follows(env['spec'])
                    require((record['actual']['status'] > 0) if expected_error else record['actual']['status'] == 0,
                            'cycle status mismatch')
            reports[selection] = report
        require(len({r['binary_sha256'] for r in reports.values()}) == 1, 'shell changed between checks')
        require(len({r['providers']['ls']['sha256'] for r in reports.values()}) == 1, 'provider changed between checks')
        stock = load(platform + '-stock-recursive-cycles')
        expected = {(r['id'], m) for r in cycles.cases() for m in ('direct', 'string', 'file', 'stdin')}
        require(len(stock['cases']) == 480 and {(r['id'], r['mode']) for r in stock['cases']} == expected, 'incomplete stock audit')
        failed = {(r['id'], r['mode']) for r in stock['cases'] if r['verdict'] == 'FAIL'}
        expected_failures = ({(r['id'], m) for r in cycles.cases() if cycles.follows(r['ls_recursive_cycles'])
                              for m in ('direct', 'string', 'file', 'stdin')} if platform == 'native' else set())
        require(failed == expected_failures, 'stock failure identities changed')
        require(stock['totals'] == {'PASS': 480 - len(failed), 'FAIL': len(failed)}, 'incorrect stock totals')
        require(all(r['cleanup'] and r['errors'] == (['stderr mismatch'] if r['verdict'] == 'FAIL' else [])
                    for r in stock['cases']), 'unexpected stock error or cleanup failure')
        summary[platform] = dict(totals={k: r['totals'] for k, r in reports.items()},
                                 stock=stock['totals'], binary_sha256=reports['recursive-cycles']['binary_sha256'],
                                 ls_sha256=reports['recursive-cycles']['providers']['ls']['sha256'])
    history = json.loads((HERE / 'history-sha256.json').read_text())
    for name, digest in history.items():
        require(sha(ROOT / name) == digest, 'historical evidence changed: ' + name)
    for label, file in (('native', 'native-ownership-tickets.log.gz'), ('linux', 'linux-ownership-harness.log.gz')):
        log = gzip.decompress((HERE / file).read_bytes()).decode()
        require(re.search(r'Ran 313 tests in [\d.]+s\s+OK', log) is not None, label + ': missing complete harness pass')
        require(re.search(r'Ran 13 tests in [\d.]+s\s+OK', log) is not None, label + ': missing ownership pass')
    print(json.dumps(summary, indent=2))
    print('CSH-145 bounded evidence verified; complete contracts and integration remain open.')


if __name__ == '__main__':
    verify()
