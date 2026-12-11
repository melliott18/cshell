"""Retain one bounded CSH-145 validation attempt; never overwrite prior results."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

parser = argparse.ArgumentParser()
parser.add_argument('platform', choices=('native', 'linux'))
parser.add_argument('output', type=Path)
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=False)
selected = str(Path('build/host-profile/bin').resolve()) + ':' + os.confstr('CS_PATH')
base = [sys.executable, 'tests/host_filesystem.py', './cshell']
commands = [('ownership-harness', ['make', 'test-host-inventory'], 0)]
for name in ('recursive-cycles', 'recursive', 'cyclic'):
    commands.append((name, base + ['--ls-' + name + '-only', '--path', selected,
                                  '--record', str(args.output / (args.platform + '-' + name + '.json'))], 0))
commands.append(('stock-recursive-cycles', base + ['--ls-recursive-cycles-only', '--record',
                 str(args.output / (args.platform + '-stock-recursive-cycles.json'))],
                 1 if args.platform == 'native' else 0))
records = []
for name, argv, expected in commands:
    log = args.output / (args.platform + '-' + name + '.log')
    print('Starting', name, flush=True)
    start = time.monotonic()
    with log.open('xb') as stream:
        status = subprocess.run(argv, stdout=stream, stderr=subprocess.STDOUT).returncode
    records.append(dict(name=name, argv=argv, status=status, expected_status=expected,
                        seconds=time.monotonic() - start, log=log.name))
    (args.output / (args.platform + '-commands.json')).write_text(json.dumps(records, indent=2) + '\n')
    print('Finished', name, status, flush=True)
raise SystemExit(int(any(r['status'] != r['expected_status'] for r in records)))
