"""Retain completion evidence without replacing an existing different record."""
import gzip
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]

for folder in ('csh142-linux', 'csh143-validation'):
    for source in sorted((ROOT / 'build' / folder).iterdir()):
        if not source.is_file() or source.suffix not in ('.log', '.json', '.gz'):
            continue
        data = source.read_bytes()
        name = source.name
        if source.suffix == '.log':
            data = gzip.compress(data, mtime=0)
            name += '.gz'
        destination = HERE / name
        if destination.exists() and destination.read_bytes() != data:
            raise SystemExit('refusing to replace evidence: ' + str(destination))
        destination.write_bytes(data)
