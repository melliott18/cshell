# CSH-141: ls cyclic links and failed dereferences

This branch is stacked on CSH-140 commit `40dde06`. Its acceptance remains
blocked by CSH-140 integration. The new `test-host-filesystem-ls-cyclic` target
adds 180 cases / 720 assertions per platform. There are no shell or provider C
changes, provider pin changes, allowances or deadline relaxations.

## Scope and independent oracle

The retained Issue 8 [ls specification](../csh-139/ls.html), DESCRIPTION,
OPTIONS and STDOUT, supplies the physical/referent selection, metadata fields,
name ordering, reversal and indicator requirements. The CSH-140 oracle is
shared with the new graph without changing any previous case expectation.

The private graph contains regular controls `a-file` and `z-file`, a valid
`e-valid -> z-file` link, a self-link `b-self -> b-self`, and the mutual cycle
`c-cycle -> d-cycle -> c-cycle`. Independent pre-exec `stat` calls must fail
with ELOOP on all three cyclic names. ENOENT, EACCES and successful resolution
are setup failures, never skips. Nofollow lstat, authored link texts, sizes,
old UTC timestamps and valid referent identities establish every object before
provider execution. No cycle is inferred from ls output.

| Selection | Operand links with -d | Directory-entry links |
| --- | --- | --- |
| Physical | Link metadata | Link metadata |
| -H; -L -H | Referent metadata or ELOOP | Link metadata |
| -L; -H -L | Referent metadata or ELOOP | Referent metadata or ELOOP |

Every selection crosses short inode, named long and numeric long output,
plain/-F/-p indicators, and forward/reverse C-name order. Operand order is
reverse-authored. Exact inodes, modes, accounts/IDs, link counts, sizes, old
UTC dates and physical link texts are required. Directory totals use measured
raw 512-byte allocation counts before rounding to the selected 1024-byte unit.

As in CSH-140, omission of failed operands, question-mark directory-entry
fields, zero contribution of failed rows to totals, and continued sorted
output are **selected GNU provider policies**, not POSIX-prescribed error
bytes. Each failed dereference requires nonzero status and exactly one
C-locale ELOOP diagnostic naming that path; diagnostic order is unconstrained.
Physical listings require zero status and empty stderr even when -F inspects
unresolvable referents. The two permitted physical long-link indicator forms
remain accepted. Cross-provider transcript differences are not blanket POSIX
nonconformance claims.

Post-exec lstat metadata, regular bytes, link text, continued ELOOP and exact
directory entries must remain unchanged. Atime is not asserted because
traversal can update it. Every private graph is removed. Six additional
harness tests construct independent expected output for all 180 cases, reject
changed fields/order/continuation and missing/duplicate/wrong-errno diagnostics,
exercise mutations and routing, and require cleanup after partial setup,
incorrect probes, exec failure and timeout. The six dangling-link tests remain.

## Reproduction

Use GNU prerequisites on PATH, including the existing verified gfind, and a
private TMPDIR. The Linux script uses the pinned predecessor image, read-only
current inputs, unprivileged UID/GID 10001, and separate 512 MiB fixture and
report tmpfs mounts. It rebuilds changed providers and helpers through Make.

```sh
mkdir -p build/csh141-tmp
PATH="$PWD/build/prerequisites:$PATH" make -j4 cshell host-profile > build/csh141-build-retry.log 2>&1
PATH="$PWD/build/prerequisites:$PATH" TMPDIR="$PWD/build/csh141-tmp" python3 docs/evidence/csh-141/validate.py native
sh docs/evidence/csh-141/linux.sh
make test-tickets > build/csh141-tickets.log 2>&1
python3 tools/tickets.py check --live > build/csh141-identities.log 2>&1
```

The validation driver runs all 59 predecessor selected targets and the new
focused target, then separate strict stock full and provider audits. Reports
retain source/binary/provider identities, actual channels/statuses, invocation
arguments, independent probes and cleanup. The verifier compares every
predecessor expectation and verdict, requires all previous stock failure
identities, and checks the exact new 720-assertion set. No original evidence
is rewritten. See the command records and compressed reports in this folder.

## Remaining scope and lifecycle

[CSH-141](../../tickets/CSH-141-ls-cyclic-links.md) now owns all 21 individually
open utility contracts and four retained U-040 conditions. Their required
environments, reasons and implementation owners are preserved. This bounded
graph does not qualify recursive traversal cycles, long acyclic chains at
path-resolution limits, arbitrary graphs/races/errors, non-C locales or
resource exhaustion. U-034/U-040 remain partial. A reserved successor and
prerequisite integration are required before eventual closure.

## Development attempts

The first six cyclic harness tests and six predecessor dangling tests pass.
A development execution against the predecessor's selected provider passes all
720 cyclic assertions. Two overlapping native provider builds were stopped
and restarted as one sequential build before qualifying runs; their logs are
retained. One ledger-check invocation used a nonexistent unittest class name;
the corrected invocation passes all three selected checks. These attempts are
not qualifying full-profile evidence. No sanitizer or hosted CI result is
claimed here.

## Retained initial harness failures

Native macOS ran all 299 filesystem harness tests in 479.263 seconds: 298
passed, and the inherited `test_cwd_timeout_reaps_provider_and_cleans_every_mode`
reported errors in direct and string modes because the timed-out helper emitted
no PID bytes. Linux ran all 299 in 413.155 seconds: 298 passed, and the inherited
`test_ls_output_exec_failure_and_timeout_cleanup` reported a missing PID file
in its direct timeout subcase. Both original Make statuses remain nonzero.
The native cwd test passes unchanged in the separately retained diagnostic run.
All six cyclic-link harness tests passed on both platforms.

These are retained timeout-fixture failures, not qualifying passes. Host load
was above 250 during diagnosis; delayed helper startup is a possible cause,
not independently established. The evidence baseline hashes all 290 unchanged
inherited harness method bodies. `recover.py` refuses to retry a method whose
body differs, reruns only the failed inherited methods, then supplies the
text-contract check and five profile recipes skipped by Make. No source,
expectation or deadline is changed. Linux recovery rebuilds tmpfs-only helpers
before use and records their hashes, preserving the source, shell, provider
manifest, UID/GID and 512 MiB limits.

After both original drivers finish, preserve their records and run recovery:

```sh
PATH="$PWD/build/prerequisites:$PATH" TMPDIR="$PWD/build/csh141-tmp" python3 docs/evidence/csh-141/recover.py native
docker inspect cshell-csh141-validation > build/csh141-linux/linux-container.json
docker commit cshell-csh141-validation cshell-test:csh-141-recovery
CSH141_BASE_IMAGE=cshell-test:csh-141-recovery \
CSH141_CONTAINER_NAME=cshell-csh141-recovery \
CSH141_IMAGE_RECORD=build/csh141-linux/linux-recovery-image.json \
CSH141_VALIDATION_SCRIPT=docs/evidence/csh-141/recover.py \
sh docs/evidence/csh-141/linux.sh
docker inspect cshell-csh141-recovery > build/csh141-linux/linux-recovery-container.json
docker rm cshell-csh141-validation cshell-csh141-recovery
docker image rm cshell-test:csh-141-recovery
python3 - <<'PYTHON'
import json
from pathlib import Path
record = dict(removed_containers=['cshell-csh141-validation', 'cshell-csh141-recovery'],
              removed_image='cshell-test:csh-141-recovery',
              native_fixture_root_empty=not any(Path('build/csh141-tmp').iterdir()))
Path('build/csh141-linux/linux-cleanup.json').write_text(json.dumps(record, indent=2) + '\n')
PYTHON
python3 docs/evidence/csh-141/collect.py
python3 docs/evidence/csh-141/verify.py
```

The commands remove only the two owned containers and temporary recovery image
after their reports and states are retained. Recovery refuses to overwrite its command records. A successful retry does not
change the original invocation's failed status.

The original native driver copied a preexisting text report after Make skipped
the profile recipes. Collection labels it `native-preexisting-text-report.json.gz`;
it is not counted as this run's evidence. The recovery's newly executed
`native-host-text-results.json.gz` supplies the qualified text-profile record.

The first native verifier correctly rejected an unrelated preexisting stock
language report from the reused checkout. No command in this validation wrote
`host-languages-results.json`; the newly run profile writes
`host-languages-profile-results.json`. Collection retains the old report under
`preexisting/`, outside the qualifying report set. The initial verifier failure
is retained separately from the corrected collection and verification.

## Final validation

The [combined verifier](verify.py) passes; [summary.json](summary.json) records
all retained report totals and exact added failure identities. All 60 required
targets' recipes are complete after the two unchanged inherited-test retries
and the explicitly recorded skipped-recipe recovery. The original Make
invocations remain failures; neither their status nor their logs are rewritten.

| Evidence | Native macOS | Unprivileged Docker Linux |
| --- | --- | --- |
| New cyclic-link target | 720 passed, zero failures | 720 passed, zero failures |
| Complete selected filesystem profile | 20,931 passed, zero failures | 21,003 passed, zero failures |
| Filesystem harness | 298/299 initially; one unchanged test retry passed | 298/299 initially; one unchanged test retry passed |
| Ownership harness | 13 passed | 13 passed |
| Strict stock full audit | 3,021 failures retained | 1,154 failures retained |
| Strict stock provider audit | 16 failures retained | Eight failures retained |
| Recovery commands | Seven commands passed | Eight commands passed, including helper rebuild |

Every predecessor case expectation, selected verdict and stock failure identity
is preserved. The native full audit adds exactly 432 policy differences: Apple
returns zero with no diagnostics, uses link metadata for cyclic operands and
omits cyclic directory entries where the selected GNU policy requires failed
dereferences. Linux adds no stock failures. These are strict selected-profile
differences, not a blanket POSIX nonconformance claim.

Native macOS 14.8.7 arm64 uses UID 501/GID 20; Docker Linux 6.4.16 arm64/glibc
2.36 uses UID/GID 10001. All recorded source, shell, provider and manifest
identities match across each platform's original and recovery runs. Rebuilt
Linux utility/printf/ed helper hashes also match CSH-140. Both tmpfs capacities
remain 512 MiB, every filesystem case records cleanup, the native fixture root
is empty, and both owned containers and the temporary recovery image are removed.

The 24 ticket tests and live identity checks pass with 141 shared reservations.
CSH-140 is still open in draft PR #298, so this implementation is ready for
stacked review but acceptance remains blocked by its integration. No sanitizer
or hosted CI result is claimed.
