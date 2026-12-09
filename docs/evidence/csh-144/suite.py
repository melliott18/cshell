"""Run the unchanged CSH-142 command sequence in a fresh CSH-144 directory; retain each command result."""
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import time

label = sys.argv[1]
assert label in ('native', 'linux')
out = Path(os.environ.get('CSH144_OUTPUT', 'build/csh142-validation'))
out.mkdir(exist_ok=True)
if (out / f'{label}-commands.json').exists():
    raise SystemExit('refusing to overwrite completed evidence')
if label == 'linux':
    (out / 'linux-capacity.json').write_text(json.dumps({
        p: os.statvfs(p).f_blocks * os.statvfs(p).f_frsize
        for p in ('/tmp', '/work/build/tests')}, indent=2) + '\n')
selected_path = str(Path('build/host-profile/bin').resolve()) + ':' + os.confstr('CS_PATH')
commands = [
    (['make', '-j4', 'cshell', 'host-profile', 'build/tests/host_utility_helper'], 0),
    ([sys.executable, 'tests/host_contract_inventory.py'], 0),
    ([sys.executable, 'tests/test_host_contract_inventory.py'], 0),
    ([sys.executable, 'tests/test_host_filesystem.py'], 0),
    (['make', 'test-host-filesystem-ls-link-limits'], 0),
    (['make', 'test-host-filesystem-ls-dangling', 'test-host-filesystem-ls-cyclic'], 0),
    ([sys.executable, 'tests/host_filesystem.py', './cshell', '--audit', '--provider-audit',
      '--path', selected_path, '--record', 'build/tests/host-filesystem-profile.json'], 0),
    (['make', 'test-host-filesystem-provider-audit'], 0),
    (['make', 'test-host-filesystem-audit'], 2),
    ([sys.executable, 'tests/host_filesystem.py', './cshell', '--extended-only', '--provider-audit',
      '--record', 'build/tests/host-filesystem-stock-provider-audit.json'], 1),
]
records = []
for number, (argv, expected_status) in enumerate(commands):
    log = out / f'{label}-command-{number}.log'
    if log.exists():
        raise SystemExit('refusing to overwrite ' + str(log))
    start = time.monotonic()
    print('Starting', label, number, argv, flush=True)
    with log.open('wb') as stream:
        result = subprocess.run(argv, stdout=stream, stderr=subprocess.STDOUT)
    record = dict(argv=argv, status=result.returncode, expected_status=expected_status,
                  seconds=time.monotonic() - start, log=log.name)
    records.append(record)
    (out / f'{label}-commands.json').write_text(json.dumps(records, indent=2) + '\n')
    print('Finished', label, number, result.returncode, flush=True)
    if number == 0 and result.returncode:
        raise SystemExit('build failed; dependent checks not run')
for name in ('profile', 'ls-link-limits', 'ls-dangling', 'ls-cyclic', 'provider-audit', 'audit', 'stock-provider-audit'):
    p = Path(f'build/tests/host-filesystem-{name}.json')
    json.loads(p.read_text())
    (out / (label + '-' + p.name + '.gz')).write_bytes(gzip.compress(p.read_bytes(), mtime=0))
for name in ('build/host-profile/manifest.json', 'build/host-test-provider.h', 'build/host-newgrp-provider.h'):
    p = Path(name)
    (out / (label + '-' + p.name + '.gz')).write_bytes(gzip.compress(p.read_bytes(), mtime=0))
raise SystemExit(0 if all(r['status'] == r['expected_status'] for r in records) else 1)
