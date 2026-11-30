# CSH-135: ls symbolic-link change-time sorting

CSH-135 adds 36 cases / 144 assertions for status-change-time sorting of private
symbolic links. The matrix crosses directory entries and reverse-authored
operands, physical/-H/-L selection, short/named/numeric long output and reversal.
Selected providers are unchanged; full filesystem contracts remain open.

Based on integrated `main` commit `c062f2b`, including CSH-134 and the CSH-136
shared CI repairs. The retained Issue 8 [ls specification](ls.html), OPTIONS
-c/-t and -H/-L, supplies the selected clock and link/referent rules. DESCRIPTION
and OPERANDS distinguish command-line links from directory entries; -r, -k and
STDOUT supply reversal, allocation units and long fields. The section map keeps
the normative URL and SHA-256. The online specification returned HTTP 403 during
this task; the retained CSH-134 copy is unchanged. No provider invocation supplies
expected output.

The fixture reuses the independently measured CSH-134 graph: four links to three
regular files, with alpha and delta sharing a referent. Access/modification dates
are authored old UTC values. A final nofollow utime/lstat sequence preserves those
dates while establishing strictly increasing kernel change times in this order:

1. Link charlie, delta, bravo, alpha.
2. Referent a (alpha/delta), ccc (charlie), bbbbbbb (bravo).

Each step retries for at most two monotonic seconds and requires strict measured
ordering. A final readback catches mutations to earlier inodes and verifies all
authored access/modification timestamps. These are real kernel timestamp updates,
not injected libc failures or privileged clock changes.

The expected newest-first link order is alpha, bravo, delta, charlie. The referent
order is bravo, charlie, alpha, delta, including the C-name tie on the shared inode.
-H follows operand links; -L follows both operand and directory-entry links.
Reverse cases reverse the complete order, including ties. Long listings require
the selected type, size, link count, named/numeric accounts and exact recent UTC
date fields. Change times may share a displayed minute; the sorting oracle still
requires their independently established strict order. Directory totals sum raw
selected 512-byte block counts before rounding to 1024 bytes.

Post-exec checks preserve metadata including ctime and regular-file atime, bytes,
link text and directory entries. Link/directory atime may change during traversal.
Before/after wall-clock checks require every measured change time to be recent and
nonfuture. Clock movement or unsupported timestamp behavior fails the fixture.

Seven new harness tests check independent expected output, malformed fields and
order, all four execution modes, metadata/content/link/identity mutations, partial
setup failure, failed exec and timeout cleanup, bounded coarse-clock failure and
clock-category rejection. Stock Apple ls failures for -H operand sorting remain
strict failures. GNU coreutils 9.7 ls must pass every selected assertion. No
provider source, pin, flag, deadline or allowance is changed.

## Reproduction

Use GNU prerequisites on PATH and a private TMPDIR owned by the invoking UID and
primary GID. Build `make -j4 cshell host-profile`. The native run uses the existing
verified gfind prerequisite, copied into this worktree's `build/prerequisites`.

```sh
PATH="$PWD/build/prerequisites:$PATH" TMPDIR="$PWD/build/csh135-tmp" python3 docs/evidence/csh-135/validate.py native
sh docs/evidence/csh-135/linux.sh
python3 docs/evidence/csh-135/collect.py
python3 docs/evidence/csh-135/verify.py
```

Linux uses the CSH-119 provider image with current source, tools, tests and
accounting mounted read-only. Make rebuilds changed inputs using the container's
Linux toolchain under UID/GID 10001. Both the fixture tmpfs and separate report
tmpfs have 512 MiB limits. The scripts run all 55 required targets and then retain
separate stock full and provider audits. Nonzero audit status must be accompanied
by a parseable report. Provider manifests, build logs and exact source/executable
hashes are retained alongside channel/status/effect/setup/cleanup records.

All 21 utility residuals and four original U-040 conditions transfer to
[CSH-137](../../tickets/CSH-137-filesystem-environment-residuals.md) /
[issue #289](https://github.com/melliott18/cshell/issues/289). U-034/U-040 remain
partial. Dangling/cyclic links, other graphs, arbitrary timestamp resolution,
clock changes and boundaries, non-C collation, terminal layouts and resource
failures remain unqualified. No sanitizer, hosted CI or separately hosted
native-Linux result is claimed; this ticket changes no C source.

## Validation result — 2026-11-28

Selected filesystem profiles pass **16,323 assertions on native macOS 14.8.7
arm64** (UID 501/GID 20) and **16,395 on Docker Linux arm64/glibc 2.36**
(UID/GID 10001), with zero failures. All 144 new assertions pass on each platform.
Both complete filesystem harnesses pass 275 tests; ownership harnesses pass 13.
General host profiles pass 1,162 assertions with zero gaps. Native text passes
866 assertions with two existing unavailable capacity witnesses, and native
languages pass 1,089 assertions. The 24 ticket-registry tests and offline/live
identity checks pass with 137 shared reservations.

All 55 native Make targets passed in one invocation. The initial Linux command
returned 2 for the single existing inventory timeout-test failure described below;
its focused targets and stock audits completed. The unchanged inventory harness
and the skipped general profile passed through the explicit `make test-host-profile`
recovery. Original and recovery logs/statuses are retained separately. No source,
provider, assertion, allowance or limit changes were made between attempts.

Stock full audits retain 1,165 native and 578 Linux failures; stock provider audits
retain 16 and eight. Exactly 24 native failures are new: -H operand change-time
sorting. Every predecessor expectation and stock failure identity is preserved.
The combined verifier passes for both platforms, checking exact case/mode coverage,
actual source/provider provenance, unchanged ls hashes, limits, independent clock
and timestamp probes, channel/status results and cleanup. All 187 tracked shell
and provider source files match the integration baseline recorded in
`implementation-baseline.json`.

Native fixtures are removed. Both Linux fixture/report tmpfs limits remained
512 MiB. Validation containers and the temporary recovery image are removed after
collection. Raw builds and provider manifests are retained; no sanitizer, hosted
CI or separately hosted native-Linux result is claimed.

CSH-135 is ready for review. CSH-137 / issue #289 owns all 21 remaining utility
contracts and four retained conditions. U-034/U-040 remain partial.

## Retained Linux harness failure

The initial 55-target Linux command returned 2. Its only failed recipe was
`test-host-inventory`: the existing
`test_nested_timeout_after_decline_cleans_every_terminal_mode` test failed its
immediate PID-disappearance assertion in `pty-string` mode after a timeout.
The failure's cause was not established. The same test passed unchanged in a
separate three-mode retry (`initial-timeout-retry.log.gz`). The original failure
and command status remain in `linux-command-0.log.gz` and `linux-commands.json`.

Make continued the independent focused targets, including all 144 new assertions,
but skipped `test-host-profile` because inventory is its prerequisite. The explicit
recovery reruns `make test-host-profile`, including the complete inventory harness
and profile dependencies. It uses a snapshot of the original container's compiled
providers with the same current inputs, UID/GID and two 512 MiB tmpfs limits.
No assertion, source, provider, limit or allowance changes between attempts.
The verifier requires the exact original failure and successful recovery, along
with the retained stock audits and unchanged predecessor expectations.

To reproduce this recovery after inspecting that specific original failure:

```sh
sh docs/evidence/csh-135/recover-linux.sh
```
