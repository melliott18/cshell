# CSH-140: ls dangling links and failed dereferences

This implementation is stacked on CSH-139 (`6d1601e`), whose integration is
still an acceptance prerequisite. It adds 180 cases / 720 assertions per
platform in `test-host-filesystem-ls-dangling`. No shell or selected-provider
C code, provider pin, predecessor expectation, allowance or timeout changes.

## Clause-derived matrix and policy boundary

The retained Issue 8 [ls specification](../csh-139/ls.html), DESCRIPTION,
OPTIONS and STDOUT, distinguishes information about a symbolic link from
information about its referent. `-d` makes operand listings physical unless
-H/-L is supplied; directory entries stay physical with -H. The last -H/-L
wins. -i supplies the selected inode; -l/-n supply link count, mode, accounts
or IDs, size and an old UTC date. -k sets 1024-byte directory totals. C-name
ordering and -r apply to the entire list.

| Selection | Operand links (`-d`) | Directory-entry links |
| --- | --- | --- |
| Physical | Link metadata | Link metadata |
| -H; -L -H | Referent metadata | Link metadata |
| -L; -H -L | Referent metadata | Referent metadata |

The graph contains two regular files (`a-file`, `z-file`), a valid link to
`z-file`, and three dangling links: missing final `absent`, a two-link chain
through that link, and missing prefix `absent-parent/leaf`. Both absent
components are independently checked by lstat. Each dangling link must exist
as a symlink with the authored size/text; stat must fail with ENOENT. The
valid link's stat device/inode must equal its referent and differ from its
own lstat inode. All timestamps are authored January 2, 2000 UTC and checked
by nofollow utime/lstat readback. All fixtures use one unprivileged identity.

Each graph crosses the five option sequences above with short inode, named
long and numeric long output, plain/-F/-p indicators, and forward/reverse
sorting. Operands are authored in reverse name order. Known regular files
and a valid link establish continued processing and distinguish following
from physical metadata. Long physical links include exact authored link text.
STDOUT allows either the link indicator before the arrow or the form that
omits it; these non-executable regular and missing referents have no trailing
type indicator. Resolving a target solely for that indicator must not cause
an error when physical metadata is selected.

The specification does not prescribe placeholder bytes for unavailable
metadata, exact diagnostic wording, or a universal continuation transcript.
This fixture explicitly selects GNU's observed/documented implementation
policy: failed operands are omitted; failed directory entries retain a
question-mark inode, known link type and unknown long fields; other entries
continue in C order. Those rows contribute no allocation to totals. Short
-F failed entries retain `@`; long failed entries do not. These policy checks
are stricter than a portable POSIX error-output requirement and must not be
interpreted as independent proof of another provider's nonconformance.

A requested failed dereference requires nonzero status and exactly one
ENOENT diagnostic identifying each broken path. C-locale GNU/Apple diagnostic
spellings and basename/absolute executable prefixes are accepted; diagnostic
order follows unspecified directory traversal and is not constrained. Missing,
duplicate, unrelated, wrong-errno or stdout diagnostics are rejected. Success
requires status zero and empty stderr. All actual channel bytes/statuses and
exec arguments are retained.

Post-exec lstat metadata (device/inode/mode/IDs/link count/size/blocks/mtime/
ctime), regular bytes, link text, continued ENOENT and exact directory entries
must remain unchanged. Atime is not a post-exec assertion for this matrix;
traversal can update link/directory atime. All private graphs are removed.
Six focused harness tests construct independent output for every case,
reject altered fields/order/continuation/diagnostics, check mutations, route
portable physical controls through all modes, and require cleanup after
partial setup, wrong probe results, exec failure and timeout.

## Reproduction

Use GNU prerequisites on PATH and a private TMPDIR owned by the fixture UID/GID.
The verified gfind prerequisite was copied from the predecessor; selected
native providers are built in this worktree with their existing pins.

```sh
mkdir -p build/csh140-tmp
PATH="$PWD/build/prerequisites:$PATH" make -j4 cshell host-profile > build/csh140-build.log 2>&1
PATH="$PWD/build/prerequisites:$PATH" TMPDIR="$PWD/build/csh140-tmp" python3 docs/evidence/csh-140/validate.py native
sh docs/evidence/csh-140/linux.sh
make test-tickets > build/csh140-tickets.log 2>&1
python3 tools/tickets.py check --live > build/csh140-identities.log 2>&1
python3 docs/evidence/csh-140/collect.py
python3 docs/evidence/csh-140/verify.py
```

The driver runs all 58 predecessor selected targets plus the new focused
target, then separate nonzero stock full and provider audits. Linux uses the
same pinned CSH-119 image, current source inputs mounted read-only, rebuilt
changed inputs and UID/GID 10001. Fixture and report tmpfs mounts are each
512 MiB. Collection retains compressed logs, full JSON reports, manifest and
build provenance; verification compares every predecessor expectation and
stock failure identity, source hashes, providers and cleanup.

## Remaining scope and lifecycle

[CSH-140](../../tickets/CSH-140-filesystem-environment-residuals.md) still owns
all 21 individually open utility contracts and four retained conditions.
Their original environments, reasons, implementation owners and histories are
preserved. Cyclic links, arbitrary graphs/races/errors, non-C collation and
diagnostics, other formats and filesystem/resource limits remain unqualified.
U-034/U-040 remain partial. No filesystem exhaustion, libc fault, sanitizer or
hosted CI qualification is claimed. No successor is reserved and no issue is
closed here: a successor and lifecycle alignment are required before eventual
closure after CSH-139 integrates and this implementation is accepted.

## Validation

Both focused targets pass all 720 assertions. Full selected filesystem
profiles pass 20,211 assertions on native macOS and 20,283 on unprivileged
Linux, including every new assertion. Every fixture is cleaned up. The
combined [verifier](verify.py) passes unchanged predecessor expectations and
failure identities, exact source/provider provenance and all bounded probes;
see [summary.json](summary.json) and the compressed raw reports.

All 59 native selected targets pass in one invocation (2,085.1 seconds).
Linux completes all required recipes with the retained retry and helper
rebuild below; its original Make status remains 2. The native harness passes
293 tests in 480.157 seconds. Linux initially passes 292 of 293 in 416.479
seconds, and its one unchanged retry passes in 3.494 seconds. Both ownership
harnesses pass 13 tests. The six focused tests, 14 section-map/ownership tests,
24 ticket tests and live identity check (140 reservations) pass.

Stock full/provider audits retain 2,589/16 native and 1,154/eight Linux
failures. All 2,157 predecessor native full-audit failures remain, with 432
new differences: Apple lists dangling operands using link metadata, but
silently omits dangling directory entries. Both behaviors return zero status
and no diagnostics for the selected failed-dereference cases. The selected
GNU error/continuation policy deliberately rejects that behavior; these
profile differences are not a blanket POSIX nonconformance claim. Linux adds
no stock failures. Audits take 609.5/5.1 seconds natively and 848.9/2.0 seconds
on Linux. Both remain separate nonzero commands.

Native macOS 14.8.7 arm64 uses UID 501/GID 20. Docker Linux arm64/glibc 2.36
uses UID/GID 10001. Sources, shell and selected-provider manifest are identical
between the initial and recovery Linux runs. Rebuilt utility, printf-fault
and ed-fault helpers match the predecessor's recorded hashes. Both tmpfs
mounts remain capped at 512 MiB. No sanitizer or hosted CI run is claimed.

Development retains the initial fixture-name collision with the common
`dangling` fixture, the corrected fixture's output checks (including the
initial overly strict -F indicator expectation), the first harness mock
binding error and the mistyped section-map test name. These are harness
implementation attempts, not utility failures or qualifying evidence.

## Retained Linux harness failure

The initial Linux harness runs 293 tests with one failure in the unchanged
`test_nested_timeout_after_decline_cleans_every_terminal_mode`, `pty-string`:
its immediate `os.kill(pid, 0)` check sees the killed helper PID before it has
disappeared. The later process snapshot contains no `slow-rm` helper. This
is consistent with delayed reaping; it is not a dangling-link utility failure. The
original failed assertion and nonzero Make status remain in the evidence.
The baseline includes the unchanged predecessor test's source digest.

Because `test-host-inventory` fails, Make skips its final text-contract check
and the five `test-host-profile` recipes. The remaining independent selected
targets finish, including all 720 new assertions. Recovery retries only that
one test, the prevented text-contract check and the five prevented profile
recipes. It does not change deadlines, expectations, providers or source.

After the original driver finishes, snapshot its stopped container to reuse
its exact built providers and shell, then run:

```sh
docker commit cshell-csh140-validation cshell-test:csh-140-recovery
CSH140_BASE_IMAGE=cshell-test:csh-140-recovery \
CSH140_CONTAINER_NAME=cshell-csh140-recovery \
CSH140_IMAGE_RECORD=build/csh140-linux/linux-recovery-image.json \
CSH140_VALIDATION_SCRIPT=docs/evidence/csh-140/recover-linux.py \
sh docs/evidence/csh-140/linux.sh
python3 docs/evidence/csh-140/collect.py
python3 docs/evidence/csh-140/verify.py
```

The first recovery passes the inherited test unchanged and the text-contract
check. Its host-utilities recipe then fails because `docker commit` does not
include the helper executables on the `/work/build/tests` tmpfs. The partial
log retains all missing-helper failures and its final FileNotFoundError;
source/shell/provider hashes and limits are unchanged. This infrastructure
mistake is not counted as a passing profile.

`continue-linux.py` rebuilds only the four tmpfs helper executables using the
unchanged Make rules, records their hashes and compiler commands, then retries
the incomplete host-utilities recipe and runs the four remaining profile
recipes. It does not rerun the successful inherited-test/text-contract checks,
independent targets or stock audits:

```sh
CSH140_BASE_IMAGE=cshell-test:csh-140-recovery \
CSH140_CONTAINER_NAME=cshell-csh140-completion \
CSH140_IMAGE_RECORD=build/csh140-linux/linux-completion-image.json \
CSH140_VALIDATION_SCRIPT=docs/evidence/csh-140/continue-linux.py \
sh docs/evidence/csh-140/linux.sh
python3 docs/evidence/csh-140/collect.py
python3 docs/evidence/csh-140/verify.py
```

Both recovery attempts record identical source, shell and provider-manifest
hashes, UID/GID 10001 and both 512 MiB capacities. The first retains statuses
0/0/1; all six completion commands must pass. Scripts refuse to overwrite a
previous command record. Remove the three owned containers and temporary
recovery image after evidence collection.
