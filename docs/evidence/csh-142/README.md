# CSH-142: measured ls link-resolution limits

[CSH-143](../csh-143/README.md) records the subsequent validation follow-up.
The attempts and blockers below describe this original submission and remain
preserved as historical evidence.

This branch is stacked on CSH-141 commit `d7285cb`. Acceptance requires its
integration. The new target supplies 180 cases / 720 assertions per platform;
all 21 residual contracts and four retained U-040 conditions remain open.

## Independent boundary and output oracle

The retained Issue 8 [ls specification](../csh-139/ls.html), DESCRIPTION,
OPTIONS and STDOUT, supplies physical/referent selection, fields and ordering.
The fixture creates a strictly decreasing acyclic chain ending at a known
regular inode. Independent `stat` probes find the first ELOOP, bounded by 128
links. Every prior depth must resolve to the authored inode. An absent boundary,
a wrong inode, ENOENT, EACCES or any other error fails setup, never skips.

The listed graph contains two regular files, a direct valid link, a link at
the last successful depth and links one and two hops beyond it. Operands and
directory entries cross physical, -H, -L and both option orders; short inode,
named and numeric long fields; plain/-F/-p indicators; and C-order reversal.
The chain is outside the listed directory. Every chain link has independently
checked nofollow metadata and literal text, and every depth is reprobed after
execution. Exact listings, measured totals, diagnostics, continuation,
unchanged objects and namespace, and cleanup are mandatory in direct, string,
file and stdin modes. Atime is excluded because traversal can update it.

Failed-operand omission, failed-entry placeholders and diagnostic bytes remain
selected GNU provider policies, not POSIX-prescribed output. No provider or shell
implementation, provider pin, deadline, predecessor expectation or allowance is
changed. The measured boundary belongs to this path graph and platform; it is
not a general SYMLOOP_MAX, recursive traversal or arbitrary graph qualification.

The fixture resolves its directory prefix before kernel probes. The provider
executes relative paths after chdir, so unresolved ancestor aliases would
otherwise consume additional link hops in the absolute probe paths.

## Reproduction

From the repository root, use the existing GNU prerequisites and private temp
space. The Linux script reuses the recorded predecessor image and rebuilds
through Make with current read-only source mounts. It runs as UID/GID 10001
with independent 512 MiB fixture and report tmpfs mounts.

```sh
mkdir -p build/csh142-tmp
PATH="$PWD/build/prerequisites:$PATH" TMPDIR="$PWD/build/csh142-tmp" python3 docs/evidence/csh-142/validate.py native
sh docs/evidence/csh-142/linux.sh
make test-tickets > build/csh142-tickets.log 2>&1
python3 tools/tickets.py check --live > build/csh142-identities.log 2>&1
python3 docs/evidence/csh-142/collect.py
python3 docs/evidence/csh-142/verify.py
```

The ten commands are recorded individually and run sequentially, including the
full filesystem harness, ownership harness, focused and predecessor targets,
full selected filesystem profile and strict stock full/provider audits. A
nonzero command never silently skips subsequent commands. The driver refuses
to overwrite completed evidence. Other utility families are not rerun because
this change only extends filesystem evidence and residual ownership.

The verifier checks source and provider hashes, unchanged implementation and
provider files, predecessor expectations/verdicts and stock failure identities,
all 21 residual environments/reasons and four conditions, exact new case sets,
independent boundary measurements, output, status and cleanup. No hosted CI
or sanitizer result is claimed by these local runs.

## Development attempts

The first native run passed 288 physical assertions and failed 432 followed-link
assertions: Python absolute probes included Darwin's `/var` symlink while the
provider's cwd-relative paths did not. This consumed one extra resolution hop,
measuring 31 instead of 32. Resolving the fixture prefix before probing fixes
the oracle; the next run passes all 720 assertions. An explicit ancestor-alias
regression prevents recurrence. The initial six-test harness also exposed an
incorrect test expectation that a mutated link must raise rather than return a
verification error; the test now requires the actual rejection mechanism.
Both original failures and subsequent development runs are retained separately.
The final focused harness contains eight tests, including bounded-probe failure
and ancestor-alias controls. Historical failures are not counted as passes.

The first full native harness completed 307 tests with 14 errors caused by a
local import in the shared `layout()` function shadowing predecessor constants.
The import now uses distinct names. All six dangling-link harness tests pass
after the repair. A full post-repair harness rerun is recorded separately by
`recover-harness.py`; the first invocation remains a failure. Review also fixed
the new chain-mutation test so it exercises the chain itself rather than the
already-covered failed display link. All eight focused tests pass afterward.

The first Linux launch failed before container creation: Docker reported its
`/var/lib/docker/overlay2` backing filesystem was read-only. The launch log and
image identity are retained; they are not Linux qualification evidence.

## Native recovery and Linux blocker

All 307 native filesystem harness tests pass on the corrected source. The full
selected profile records 21,650 passes and one failure in the unchanged
`touch/current-existing-777-access` file-mode witness. Its realtime clock moved
backward 53,897,000 ns while the monotonic clock advanced 30,318,000 ns. The
fixture correctly rejects that interval. A separate unchanged CSH-113 target
replay passes all 240 assertions; the original failure remains in its report.
No clock bound or expectation was relaxed. The verifier requires that exact
failure and recorded backwards interval before accepting its separate replay.

Reproduce the separately retained recovery commands after the driver:

```sh
PATH="$PWD/build/prerequisites:$PATH" TMPDIR="$PWD/build/csh142-tmp" python3 docs/evidence/csh-142/recover-clock.py
PATH="$PWD/build/prerequisites:$PATH" TMPDIR="$PWD/build/csh142-tmp" python3 docs/evidence/csh-142/recover-harness.py native
```

During development, the first harness-recovery launcher omitted its required
`native` argument and exited before running tests. The corrected invocation is
retained separately. Recovery commands ran alongside the remaining profile and
stock checks; each original driver command still ran sequentially.

Local Linux validation is blocked before container creation by Docker's
read-only backing filesystem. No Docker restart was performed because it would
interrupt unrelated running applications. The repository's existing filesystem
CI workflow will provide separate hosted checks when the draft PR is opened;
no hosted result is claimed here. CSH-142 acceptance remains blocked by Linux
validation and prerequisite integration.

## Final native verification

`python3 docs/evidence/csh-142/verify.py native` passes. The [summary](summary.json)
retains exact totals and added stock failure identities.

| Evidence | Native macOS |
| --- | --- |
| New link-limit target | 720 passed; boundary 32 links |
| Predecessor dangling and cyclic targets | 720 passed each |
| Full selected filesystem profile | 21,650 passed; one recorded clock-step failure |
| Separate unchanged touch-current replay | 240 passed |
| Filesystem harness on corrected source | 307 passed |
| Ownership harness | 13 passed |
| Selected provider audit | 168 passed |
| Strict stock full/provider audits | 3,453 / 16 failures retained |
| Ticket tests | 24 passed; 142 live reservations |

Every predecessor case expectation and stock failure identity is preserved.
The only selected-profile interruption is the independently measured clock
step described above. The stock full audit adds exactly 432 differences for
followed over-limit links; they are explicit selected-provider error policies.
The shell and selected ls executable hashes are identical to CSH-141, and every
other implementation/provider input is unchanged. All case records require
cleanup, and the native fixture root is empty. No Linux container was created.

The recovery scripts reproduce the retained exceptional runs; a clean future
run does not need them. They refuse to overwrite their records. The combined
native/Linux verifier remains available for a later successful Linux run; this
submission invokes only its native verification mode.
