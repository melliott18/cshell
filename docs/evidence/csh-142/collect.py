"""Collect only outputs explicitly produced by this ticket's validation driver."""
import gzip
from pathlib import Path
import shutil

here = Path(__file__).resolve().parent
root = here.parents[2]
for folder in ('csh142-validation', 'csh142-linux'):
    for path in (root / 'build' / folder).glob('*'):
        if path.is_file():
            if path.suffix == '.log':
                (here / (path.name + '.gz')).write_bytes(gzip.compress(path.read_bytes(), mtime=0))
            elif path.suffix in ('.gz', '.json'):
                shutil.copyfile(path, here / path.name)
for path in (root / 'build').glob('csh142-*'):
    if path.is_file() and path.suffix in ('.log', '.json'):
        (here / (path.name + '.gz')).write_bytes(gzip.compress(path.read_bytes(), mtime=0))
