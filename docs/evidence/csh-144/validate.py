"""Gate fresh Linux qualification on independent boundary stability checks.

Run inside the disposable Linux validation container. The CSH-142 command
sequence and all assertion policies remain unchanged; every attempt is retained.
"""
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
OUT = Path('build/csh142-validation')


def run_step(argv, log, run=subprocess.run):
    start = time.monotonic()
    with log.open('xb') as stream:
        result = run(argv, stdout=stream, stderr=subprocess.STDOUT)
    record = dict(argv=argv, status=result.returncode,
                  seconds=time.monotonic() - start, log=log.name)
    log.with_suffix('.json').write_text(json.dumps(record, indent=2) + '\n')
    return result.returncode


def main(run=subprocess.run):
    OUT.mkdir(exist_ok=True)
    if list(OUT.glob('linux-*')):
        raise SystemExit('refusing to overwrite an existing Linux attempt')
    probe = [sys.executable, str(HERE.with_name('csh-143') / 'diagnose-boundary.py'),
             '--iterations', '10000']
    if run_step(probe, OUT / 'linux-stability-before.log', run):
        return 1
    status = run_step([sys.executable, str(HERE / 'suite.py'), 'linux'],
                      OUT / 'linux-validation.log', run)
    # Even a failed qualification must retain the independent closing check.
    after = run_step(probe, OUT / 'linux-stability-after.log', run)
    return int(bool(status or after))


if __name__ == '__main__':
    raise SystemExit(main())
