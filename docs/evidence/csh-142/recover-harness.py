"""Retain a complete post-repair harness rerun; never erase the first result."""
import json
from pathlib import Path
import subprocess
import sys
import time

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / 'tests'))
from host_utilities import source_identity, sha
label = sys.argv[1]
out = root / 'build/csh142-validation'
record_path = out / f'{label}-harness-recovery.json'
if record_path.exists():
    raise SystemExit('refusing to overwrite recovery evidence')
original = json.loads((out / f'{label}-commands.json').read_text())
assert len(original) >= 4 and original[3]['status'] != 0
assert all(r['status'] == r['expected_status'] for i, r in enumerate(original) if i not in (3, 6))
if len(original) > 6 and original[6]['status'] != 0:
    profile = json.loads((root / 'build/tests/host-filesystem-profile.json').read_text())
    failed = [r for r in profile['cases'] if r['verdict'] == 'FAIL']
    assert [(r['id'], r['mode'], r['errors']) for r in failed] == [('touch/current-existing-777-access', 'file', ['touch clock interval moved or is invalid'])]
record = dict(source_identity=source_identity(), binary_sha256=sha(root / 'cshell'),
              argv=[sys.executable, 'tests/test_host_filesystem.py'],
              log=f'{label}-harness-recovery.log', original_status=original[3]['status'])
start = time.monotonic()
with (out / record['log']).open('wb') as stream:
    process = subprocess.run(record['argv'], stdout=stream, stderr=subprocess.STDOUT, cwd=root)
record.update(status=process.returncode, seconds=time.monotonic()-start)
record_path.write_text(json.dumps(record, indent=2) + '\n')
raise SystemExit(process.returncode)
