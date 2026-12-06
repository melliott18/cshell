"""Retry inherited harness errors and execute only recipes Make prevented.

Keep the original failed invocation. No source, expectation or deadline changes.
Linux runs in a snapshot of the stopped original container; tmpfs-only helpers
are rebuilt before use. Native uses the same checkout and built providers.
"""
import ast
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

sys.path.insert(0, str(Path('tests').resolve()))
from host_utilities import source_identity, sha

label = sys.argv[1]
assert label in ('native', 'linux')
output = Path('build/csh141-validation')
record_path = output / f'{label}-recovery-commands.json'
if record_path.exists():
    raise SystemExit('refusing to overwrite recovery evidence')
original = (output / f'{label}-command-0.log').read_text()
methods = sorted(set(re.findall(r'^(?:ERROR|FAIL): (test_\w+) ', original, re.M)))
assert methods, 'no failed harness methods to retry'
baseline = json.loads(Path('docs/evidence/csh-141/implementation-baseline.json').read_text())
harness = Path('tests/test_host_filesystem.py').read_text()
actual = {n.name: hashlib.sha256(ast.get_source_segment(harness, n).encode()).hexdigest()
          for n in ast.walk(ast.parse(harness)) if isinstance(n, ast.FunctionDef)}
for method in methods:
    assert actual[method] == baseline['inherited_harness_tests'][method], method
search_path = str(Path('build/host-profile/bin').resolve()) + ':' + os.confstr('CS_PATH')
commands = []
if label == 'linux':
    commands.append(['make', 'build/tests/host_utility_helper', 'build/tests/host_printf_faults',
                     'build/tests/host_ed_faults', 'build/tests/host_paths_faults'])
commands += [
    [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_host_filesystem.py',
     *[part for method in methods for part in ('-k', method)]],
    [sys.executable, 'tests/host_text_contracts.py'],
    [sys.executable, 'tests/host_utilities.py', './cshell', 'build/tests/host_utility_helper',
     '--path', search_path, '--locale-path', str(Path('build/host-profile/locales').resolve()),
     '--strict-gaps', '--boundaries', '--printf-faults', 'build/tests/host_printf_faults',
     '--record', 'build/tests/host-profile-results.json'],
    [sys.executable, 'tests/host_filesystem.py', './cshell', '--audit', '--provider-audit',
     '--path', search_path, '--record', 'build/tests/host-filesystem-profile.json'],
    [sys.executable, 'tests/host_text.py', './cshell', '--path', search_path,
     '--boundaries', '--record', 'build/tests/host-text-results.json'],
    [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_host_languages.py'],
    [sys.executable, 'tests/host_languages.py', './cshell', '--path', search_path,
     '--ed-faults', 'build/tests/host_ed_faults', '--record', 'build/tests/host-languages-profile-results.json'],
]
identity = dict(uid=os.getuid(), gid=os.getgid(), source_identity=source_identity(),
                binary_sha256=sha(Path('cshell')), manifest_sha256=sha(Path('build/host-profile/manifest.json')),
                retried_methods=methods)
if label == 'linux':
    identity['capacity_bytes'] = {p: os.statvfs(p).f_blocks * os.statvfs(p).f_frsize for p in ('/tmp', '/work/build/tests')}
(output / f'{label}-recovery-identity.json').write_text(json.dumps(identity, indent=2) + '\n')
records = []
for number, argv in enumerate(commands):
    start = time.monotonic()
    log = output / f'{label}-recovery-{number}.log'
    print('Starting', label, 'recovery', number, flush=True)
    with log.open('wb') as stream:
        result = subprocess.run(argv, stdout=stream, stderr=subprocess.STDOUT)
    records.append(dict(argv=argv, status=result.returncode, seconds=time.monotonic()-start, log=log.name))
    record_path.write_text(json.dumps(records, indent=2)+'\n')
    print('Finished', label, 'recovery', number, result.returncode, flush=True)
    if result.returncode:
        raise SystemExit(result.returncode)
    if label == 'linux' and number == 0:
        helpers = {name: sha(Path(name)) for name in argv[1:]}
        (output / 'linux-recovery-helper-sha256.json').write_text(json.dumps(helpers, indent=2) + '\n')
for path in Path('build/tests').glob('*.json'):
    if path.name.startswith(('host-filesystem-', 'host-profile-', 'host-languages-', 'host-text-')):
        json.loads(path.read_text())
        (output / (label + '-' + path.name + '.gz')).write_bytes(gzip.compress(path.read_bytes(), mtime=0))
