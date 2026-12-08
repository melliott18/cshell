"""Repeated independent boundary probes; a diagnostic, never an allowance."""
import json
import argparse
import os
from pathlib import Path
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tests'))
from host_filesystem_ls_dangling import setup, verify
from host_filesystem_ls_link_limits import cases, resolution, CHAIN

row = next(r for r in cases() if r['id'] == 'ls/link-limits-operands-physical-l-F-1')
parser = argparse.ArgumentParser()
parser.add_argument('--iterations', type=int, default=100)
args = parser.parse_args()
print(json.dumps({'uid': os.getuid(), 'uname': list(os.uname()), 'case': row['id']}), flush=True)
failures = []
start = time.monotonic()
for iteration in range(args.iterations):
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        environment = setup(root, row)
        chain = environment['chain']
        for repeat in range(5):
            observed = {name: resolution(root / CHAIN / name, tuple(chain['identity']))
                        for name in chain['links']}
            if observed != chain['probes']:
                record = dict(iteration=iteration, repeat=repeat, chain=chain, observed=observed)
                failures.append(record)
                print(json.dumps(record), flush=True)
        errors, _ = verify(root, environment)
        if errors:
            record = dict(iteration=iteration, errors=errors)
            failures.append(record)
            print(json.dumps(record), flush=True)
print(json.dumps(dict(iterations=args.iterations, rechecks_per_chain=5, failures=len(failures),
                      seconds=time.monotonic() - start)), flush=True)
raise SystemExit(bool(failures))
