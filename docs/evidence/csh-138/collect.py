"""Retain reports and losslessly compress raw logs after validation completes."""
import gzip
from pathlib import Path
import shutil
import sys
import json

here = Path(__file__).resolve().parent
root = here.parents[2]
for folder in ('csh138-validation', 'csh138-linux'):
    for path in (root / 'build' / folder).iterdir():
        if not path.is_file():
            continue
        if path.suffix == '.log':
            (here / (path.name + '.gz')).write_bytes(gzip.compress(path.read_bytes(), mtime=0))
        elif path.suffix in ('.json', '.gz'):
            shutil.copyfile(path, here / path.name)

for source, destination in (
    ('csh138-build.log', 'native-build.log.gz'),
    ('csh138-focused-harness.log', 'native-focused-harness.log.gz'),
    ('csh138-oracle-harness.log', 'native-oracle-harness.log.gz'),
    ('csh138-tickets.log', 'ticket-tests.log.gz'),
    ('csh138-identities.log', 'ticket-identities.log.gz'),
):
    path = root / 'build' / source
    # Focused development logs are optional when reproducing the full run.
    if not path.exists() and 'harness' in source:
        continue
    (here / destination).write_bytes(gzip.compress(path.read_bytes(), mtime=0))
