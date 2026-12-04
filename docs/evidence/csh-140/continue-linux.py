"""Rebuild tmpfs-only test helpers and resume the five prevented profiles.

The first recovery passed the one-test retry and text-contract check but
failed because a Docker snapshot excludes tmpfs helper executables. Retain
that attempt and rebuild helpers with the unchanged Make rules before retrying
the failed profile recipe and running the four remaining recipes.
"""
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, str(Path('tests').resolve()))
from host_utilities import source_identity, sha

output = Path('build/csh140-validation')
output.mkdir(exist_ok=True)
if (output / 'linux-completion-commands.json').exists():
    raise SystemExit('preserve the previous recovery records before another attempt')
search_path = str(Path('build/host-profile/bin').resolve()) + ':' + os.confstr('CS_PATH')
commands = [
    ['make', 'build/tests/host_utility_helper', 'build/tests/host_printf_faults',
     'build/tests/host_ed_faults', 'build/tests/host_paths_faults'],
    [sys.executable, 'tests/host_utilities.py', './cshell', 'build/tests/host_utility_helper',
     '--path', search_path, '--locale-path', str(Path('build/host-profile/locales').resolve()),
     '--strict-gaps', '--boundaries', '--printf-faults', 'build/tests/host_printf_faults',
     '--record', 'build/tests/host-profile-results.json'],
    [sys.executable, 'tests/host_filesystem.py', './cshell', '--audit', '--provider-audit',
     '--path', search_path, '--record', 'build/tests/host-filesystem-profile.json'],
    [sys.executable, 'tests/host_text.py', './cshell', '--path', search_path,
     '--boundaries', '--record', 'build/tests/host-text-results.json'],
    [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_host_languages.py'],
    [sys.executable, 'tests/host_languages.py', './cshell', '--path', search_path,
     '--ed-faults', 'build/tests/host_ed_faults', '--record', 'build/tests/host-languages-profile-results.json'],
]
identity = dict(uid=os.getuid(), gid=os.getgid(),
                capacity_bytes={p: os.statvfs(p).f_blocks * os.statvfs(p).f_frsize for p in ('/tmp', '/work/build/tests')},
                source_identity=source_identity(), binary_sha256=sha(Path('cshell')),
                manifest_sha256=sha(Path('build/host-profile/manifest.json')))
(output / 'linux-completion-identity.json').write_text(json.dumps(identity, indent=2) + '\n')
records = []
for number, argv in enumerate(commands):
    start = time.monotonic()
    log = output / f'linux-completion-{number}.log'
    with log.open('wb') as stream:
        result = subprocess.run(argv, stdout=stream, stderr=subprocess.STDOUT)
    record = dict(argv=argv, status=result.returncode, seconds=time.monotonic()-start, log=log.name)
    records.append(record)
    print(number, result.returncode, flush=True)
    (output / 'linux-completion-commands.json').write_text(json.dumps(records, indent=2)+'\n')
    if result.returncode:
        raise SystemExit(result.returncode)
    if number == 0:
        helpers = {name: sha(Path(name)) for name in argv[1:]}
        (output / 'linux-completion-helper-sha256.json').write_text(json.dumps(helpers, indent=2) + '\n')
for path in Path('build/tests').glob('*.json'):
    if path.name.startswith(('host-filesystem-', 'host-profile-', 'host-languages-', 'host-text-')):
        json.loads(path.read_text())
        (output / ('linux-' + path.name + '.gz')).write_bytes(gzip.compress(path.read_bytes(), mtime=0))
