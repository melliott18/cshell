"""Retain reports and losslessly compress raw logs after validation completes."""
import gzip
import hashlib
from pathlib import Path
import shutil
import sys
import json

here = Path(__file__).resolve().parent
root = here.parents[2]
for folder in ('csh141-validation', 'csh141-linux'):
    for path in (root / 'build' / folder).iterdir():
        if not path.is_file():
            continue
        if path.name.endswith('-host-languages-results.json.gz'):
            # This validation invokes only host-languages-profile-results.
            # Reused checkouts can retain the unrelated earlier stock report.
            destination = here / 'preexisting'
            destination.mkdir(exist_ok=True)
            shutil.copyfile(path, destination / path.name)
            (here / path.name).unlink(missing_ok=True)
        elif path.name == 'native-text-after-audits.json.gz':
            report = json.loads(gzip.decompress(path.read_bytes()))
            actual = report.get('source_identity', {}).get('files', {}).get('tests/host_filesystem.py')
            expected = hashlib.sha256((root / 'tests/host_filesystem.py').read_bytes()).hexdigest()
            name = path.name if actual == expected else 'native-preexisting-text-report.json.gz'
            shutil.copyfile(path, here / name)
        elif path.suffix == '.log':
            (here / (path.name + '.gz')).write_bytes(gzip.compress(path.read_bytes(), mtime=0))
        elif path.name == 'native-development-cyclic.json':
            (here / (path.name + '.gz')).write_bytes(gzip.compress(path.read_bytes(), mtime=0))
        elif path.suffix in ('.json', '.gz'):
            shutil.copyfile(path, here / path.name)

for source, destination in (
    ('csh141-build-retry.log', 'native-build.log.gz'),
    ('csh141-focused-harness-retry.log', 'native-focused-harness.log.gz'),
    ('csh141-tickets.log', 'ticket-tests.log.gz'),
    ('csh141-identities.log', 'ticket-identities.log.gz'),
    ('csh141-identities-final.log', 'ticket-identities-final.log.gz'),
):
    path = root / 'build' / source
    # Focused development logs are optional when reproducing the full run.
    if not path.exists() and 'harness' in source:
        continue
    (here / destination).write_bytes(gzip.compress(path.read_bytes(), mtime=0))

# Keep interrupted development builds separate from qualifying provenance.
path = root / 'build/csh141-build.log'
(here / 'native-build-interrupted.log.gz').write_bytes(gzip.compress(path.read_bytes(), mtime=0))
