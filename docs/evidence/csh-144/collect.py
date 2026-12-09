"""Collect CSH-144 records, preserving all distinct failed attempts."""
import gzip
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def retain(source, destination):
    data = source.read_bytes()
    if source.suffix == '.log':
        data = gzip.compress(data, mtime=0)
        destination = destination.with_name(destination.name + '.gz')
    if destination.exists() and destination.read_bytes() != data:
        raise SystemExit('refusing to replace evidence: ' + str(destination))
    destination.write_bytes(data)


if __name__ == '__main__':
    for name in ('csh144-linux', 'csh144-validation', 'csh144-native-build-failure',
                 'csh144-native-capacity-failure', 'csh144-linux-incomplete',
                 'csh144-linux-timer-failure'):
        source_dir = ROOT / 'build' / name
        if not source_dir.exists():
            continue
        destination = HERE if name in ('csh144-linux', 'csh144-validation') else HERE / name
        destination.mkdir(exist_ok=True)
        for source in sorted(source_dir.iterdir()):
            if source.is_file() and source.suffix in ('.log', '.json', '.gz') and not source.name.endswith('.tar.gz'):
                retain(source, destination / source.name)
