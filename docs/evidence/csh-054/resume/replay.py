"""Reproduce the scheduling window in private macOS builds of the recorded trees."""
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

REVISIONS = ("3a850d4", "1cb4964", "e94af3f", "09796b0")
FLAGS = ("-std=c99 -Wall -Wextra -Wpedantic -g -O1 "
         "-fsanitize=address,undefined -fno-omit-frame-pointer")
# No fabricated errno, output or signal. Stop the parent until the terminal's
# real SIGINT has terminated the helper. Leave the wait status to the shell.
WINDOW = """
static int after_exit(struct csh_jobs *jobs, struct csh_job *job)
{
    (void)jobs;
    if (job->id == 16 || (TWO && job->id == 24)) {
        siginfo_t info;
        int rc;
        do {
            rc = waitid(P_PID, (id_t)job->processes[0].pid, &info, WEXITED | WNOWAIT);
        } while (rc < 0 && errno == EINTR);
        if (rc < 0 || info.si_code != CLD_KILLED || info.si_status != SIGINT)
            abort();
    }
    return ORIGINAL;
}

"""
DRIVER = """
import difflib
from pathlib import Path
import sys
sys.path.insert(0, 'tests')
import smoke
case = next(c for c in smoke.load_suite(Path('build/tests/jobs-pty.json'))['cases']
            if c['name'] == 'repeated background resumes preserve prompt and terminal')
capture = smoke.capture
def observe(*args):
    status, output, failures = capture(*args)
    actual = bytes(output['output'])
    wanted = case['expect']['output'].encode()
    print('status', status, 'expected', len(wanted), 'captured', len(actual),
          'prefix matches', actual[:1000] == wanted[:1000])
    affected = [] if sys.argv[1] == '09796b0' else [16] + [24] * int(sys.argv[2])
    expected_extra = []
    for cycle in affected:
        expected_extra.extend(['+cshell: fg: cannot foreground job',
                               f'+[{cycle}]  Done(130) <checkout>/build/tests/jobs_helper hold'])
    delta = []
    for line in difflib.unified_diff(wanted.decode().splitlines(), actual.decode().splitlines(), n=0):
        if line.startswith(('+', '-')) and not line.startswith(('+++', '---')):
            delta.append(line.replace(str(Path.cwd()), '<checkout>'))
    for line in delta:
        print(line)
    if (failures or status != 130 or delta != expected_extra or
            len(wanted) != (7216 if affected else 7280) or
            actual[:1000] != wanted[:1000] or
            len(actual) != len(wanted) + 112 * len(affected)):
        raise SystemExit('unexpected replay result')
    return status, output, failures
smoke.capture = observe
errors = smoke.run_case(Path('cshell').resolve(), case, 5, 65536)
print('strict verdict:', 'FAIL' if errors else 'PASS')
if sys.argv[1] == '09796b0':
    if errors:
        raise SystemExit(str(errors))
elif len(errors) != 1 or not errors[0].startswith('output: expected'):
    raise SystemExit('expected exactly one historical output mismatch')
"""


def replay(revision):
    # 32 bytes, equal to /Users/runner/work/cshell/cshell on the hosted runner.
    with tempfile.TemporaryDirectory(dir='/private/tmp', prefix='csh054-rep-') as name:
        root = Path(name)
        if len(os.fsencode(root)) != 32:
            raise RuntimeError("unexpected path length")
        bundle = root / "sources.tar"
        subprocess.run(["git", "archive", "-o", bundle, revision, "src", "include",
                        "Makefile", "tests"], check=True)
        subprocess.run(["tar", "-xf", bundle], cwd=root, check=True,
                       env=dict(os.environ, LC_ALL="C"))
        path = root / 'src/jobs.c'
        source = path.read_text()
        original = 'continue_job(jobs, job)' if revision == '09796b0' else 'continue_job(job)'
        marker = 'int csh_jobs_foreground('
        lhs, rhs = source.split(marker)
        target = original + ' == -1) rc = -1;'
        if rhs.count(target) != 1:
            raise RuntimeError('foreground call changed')
        rhs = rhs.replace(target, 'after_exit(jobs, job) == -1) rc = -1;')
        for two in (0, 1):
            print(revision, 'forced cycles:', '16,24' if two else '16', flush=True)
            path.write_text(lhs + WINDOW.replace('TWO', str(two)).replace('ORIGINAL', original)
                            + marker + rhs)
            subprocess.run(["make", "-s", "-j4", "cshell", "build/tests/jobs-pty.json",
                            "CC=clang", "CFLAGS=" + FLAGS, "LDFLAGS=-fsanitize=address,undefined"],
                           cwd=root, check=True)
            subprocess.run([sys.executable, "-c", DRIVER, revision, str(two)], cwd=root, check=True,
                           env=dict(os.environ, MallocNanoZone="0"), timeout=20)


if __name__ == "__main__":
    if sys.platform != 'darwin':
        raise SystemExit("Darwin reproduction only")
    print(platform.platform(), flush=True)
    for ref in REVISIONS:
        replay(ref)
