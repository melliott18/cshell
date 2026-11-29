"""Explicit retry of inventory and the profile skipped by its failed prerequisite.

Use only after inspecting the original logs; preserve their nonzero command.
"""
import gzip
import json
import os
from pathlib import Path
import subprocess
import time

output = Path('build/csh135-validation')
original = json.loads((output / 'linux-commands.json').read_text())
assert [r['status'] for r in original] == [2, 2, 1], original
log = (output / 'linux-command-0.log').read_text()
assert 'FAIL: test_nested_timeout_after_decline_cleans_every_terminal_mode' in log
assert 'FAILED (failures=1)' in log and log.count('make: ***') == 1
capacity = {p: dict(capacity_bytes=os.statvfs(p).f_blocks * os.statvfs(p).f_frsize)
            for p in ('/tmp', '/work/build/tests')}
(output / 'linux-recovery-capacity.json').write_text(json.dumps(capacity, indent=2) + '\n')
command = ['make', 'test-host-profile']
start = time.monotonic()
with (output / 'linux-recovery.log').open('wb') as stream:
    result = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT)
record = dict(argv=command, status=result.returncode, seconds=time.monotonic() - start,
              log='linux-recovery.log')
(output / 'linux-recovery-commands.json').write_text(json.dumps([record], indent=2) + '\n')
for path in Path('build/tests').glob('*.json'):
    if path.name.startswith(('host-filesystem-', 'host-profile-', 'host-languages-')):
        json.loads(path.read_text())
        (output / ('linux-' + path.name + '.gz')).write_bytes(gzip.compress(path.read_bytes(), mtime=0))
raise SystemExit(result.returncode)
