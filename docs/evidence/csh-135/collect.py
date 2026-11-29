"""Retain reports and losslessly compress raw logs after validation completes."""
import gzip
from pathlib import Path
import shutil
import sys
import json

here = Path(__file__).resolve().parent
root = here.parents[2]
for folder in ('csh135-validation', 'csh135-linux'):
    for path in (root / 'build' / folder).iterdir():
        if not path.is_file():
            continue
        if path.suffix == '.log':
            (here / (path.name + '.gz')).write_bytes(gzip.compress(path.read_bytes(), mtime=0))
        elif path.suffix in ('.json', '.gz'):
            shutil.copyfile(path, here / path.name)

for source, destination in (
    ('csh135-build.log', 'native-build.log.gz'),
    ('csh135-focused-harness.log', 'native-focused-harness.log.gz'),
    ('csh135-tickets.log', 'ticket-tests.log.gz'),
    ('csh135-identities.log', 'ticket-identities.log.gz'),
):
    path = root / 'build' / source
    (here / destination).write_bytes(gzip.compress(path.read_bytes(), mtime=0))
