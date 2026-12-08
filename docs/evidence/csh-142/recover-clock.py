"""Record an unchanged CSH-113 replay after a measured backwards clock step."""
import gzip
import json
from pathlib import Path
import subprocess
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'tests'))
from host_utilities import source_identity
out = Path('build/csh142-validation')
record_path = out / 'native-clock-recovery.json'
if record_path.exists():
    raise SystemExit('refusing to overwrite recovery evidence')
record = dict(argv=['make', 'test-host-filesystem-touch-current'], source_identity=source_identity(),
              log='native-clock-recovery.log')
start = time.monotonic()
with (out / record['log']).open('wb') as stream:
    process = subprocess.run(record['argv'], stdout=stream, stderr=subprocess.STDOUT)
record.update(status=process.returncode, seconds=time.monotonic()-start)
record_path.write_text(json.dumps(record, indent=2)+'\n')
p = Path('build/tests/host-filesystem-touch-current.json')
(out / ('native-' + p.name + '.gz')).write_bytes(gzip.compress(p.read_bytes(), mtime=0))
raise SystemExit(process.returncode)
