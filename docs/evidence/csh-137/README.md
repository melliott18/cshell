# CSH-137: ls symbolic-link nanosecond sorting

CSH-137 adds 72 cases / 288 assertions for modification/access-time sorting of
private symbolic links and regular referents separated by one nanosecond. The
matrix crosses directory entries and reverse-authored operands, physical/-H/-L
selection, short/named/numeric long output and reversal. Selected providers are
unchanged; full filesystem contracts remain open.

The worktree starts at CSH-135 commit `15c5b9d`, stacked on integrated `main`
`c062f2b`. CSH-135 remains an integration prerequisite. The retained Issue 8
[ls specification](ls.html), OPTIONS -t/-u and -H/-L, supplies time sorting and
link/referent selection; -r reverses the complete ordering, including filename
ties. STDOUT supplies the long fields and -k supplies 1024-byte allocation units.
The normative URL and SHA-256 remain in the section map. This is the unchanged
specification copy retained by CSH-135.

The CSH-134 private acyclic graph is reused: four links to three regular files,
with alpha and delta sharing a referent. Authored access and modification ranks
are unchanged but their spacing is one nanosecond after 2000-01-02 00:00:00 UTC.
Expected sort order comes from authored ranks, never from utility output. All
long-format dates display January 2, 2000, so the expected order cannot be derived
from the printed date. The shared referent and equal link timestamps exercise
C-name secondary keys, including reversal.

All byte, readlink, stat-referent and account probes precede the final nofollow
utime calls. Each timestamp must read back exactly through lstat; unsupported
precision is a setup failure, never a skip or provider result. Measured inode,
type, mode, size, ownership and allocation distinguish links from referents.
Directory totals sum selected raw 512-byte counts before rounding to 1024 bytes.
Post-exec checks preserve metadata including ctime and regular-file atime, bytes,
link text and directory entries. Link/directory atimes may change on traversal.
These are real kernel timestamp changes in owned private fixtures; no injected
libc fault, privileged clock change or filesystem exhaustion is claimed.

Four new harness tests cover the matrix and independently constructed outputs,
malformed fields and ordering, all four execution modes, exact nanosecond
readback, simulated timestamp truncation during setup, failed exec and timeout
cleanup. Shared CSH-134 tests continue checking metadata/content/link/identity
mutations. Historical cases, IDs, expectations, provider sources, pins, flags,
deadlines and allowances remain unchanged. Stock Apple -H sorting failures
remain strict failures, separately retained from selected GNU provider results.

## Reproduction

Use GNU prerequisites on PATH and a private TMPDIR owned by the invoking UID and
primary GID. The native run copies the existing verified gfind prerequisite into
this worktree's `build/prerequisites`, then builds the pinned providers locally.
Create `build/csh137-tmp` before validation (`mkdir -p build/csh137-tmp`).

```sh
PATH="$PWD/build/prerequisites:$PATH" make -j4 cshell host-profile
PATH="$PWD/build/prerequisites:$PATH" TMPDIR="$PWD/build/csh137-tmp" python3 docs/evidence/csh-137/validate.py native
sh docs/evidence/csh-137/linux.sh
python3 docs/evidence/csh-137/collect.py
python3 docs/evidence/csh-137/verify.py
```

Linux reuses the CSH-119 provider image with current inputs mounted read-only,
rebuilding changed source under UID/GID 10001. Fixture and report tmpfs mounts
each have a 512 MiB limit. The scripts run all 56 required targets and separate
stock full/provider audits. Nonzero stock audit status must accompany a parseable
report. Compressed raw records retain exact source/executable hashes, provider
build logs, channels, statuses, effects, setup and cleanup.

All 21 utility residuals and four original U-040 conditions retain
[CSH-137](../../tickets/CSH-137-filesystem-environment-residuals.md) as their
qualification owner. The existing per-utility environment requirements remain
explicit; vendors retain implementation ownership. Arbitrary timestamp
resolutions, dangling/cyclic links, other graphs, clocks/ranges, non-C collation,
terminal layouts and resource failures remain unqualified. U-034/U-040 remain
partial. No sanitizer, hosted CI or separately hosted native-Linux result is
claimed; this change contains no C source changes.

## Validation — 2026-11-30

Docker Linux completed all 56 required targets with status 0. The complete
filesystem profile passed 16,683 assertions, including all 288 new assertions;
the focused nanosecond target also passed all 288. The 279 filesystem harness
tests and 13 ownership tests passed. General host and language profiles passed
1,162 and 1,089 assertions respectively, with zero profile gaps.

Linux stock full/provider audits retain exactly the predecessor's 578/eight
failures. The Linux evidence verifier confirms unchanged predecessor
expectations and failure identities, exact source/provider hashes, unchanged
ls binary hash, limits, independently read-back nanoseconds and cleanup. The
validation container has been removed; fixture and report mounts were each
limited to 512 MiB. No validation retry was needed.

Native macOS 14.8.7 arm64 (UID 501/GID 20) completed all 56 required targets
with status 0. The complete filesystem profile passed 16,611 assertions,
including all 288 new assertions; the focused target also passed all 288. The
279 filesystem harness tests and 13 ownership tests passed. General host,
language and text profiles passed 1,162, 1,089 and 866 assertions respectively.
The text profile retains two existing unavailable capacity witnesses; general
host profile gaps are zero.

The native full stock audit retains all 1,165 predecessor failures and adds
exactly 48 strict Apple ls -H operand nanosecond-sorting failures, for 1,213.
Its stock provider audit retains exactly 16 failures. All predecessor
expectations and failure identities remain unchanged. The combined verifier
passes for both platforms, including exact coverage, actual source and provider
hashes, unchanged ls binaries, independent timestamp probes and cleanup.
Native fixtures are removed; the Linux validation container is removed. No
validation retry, assertion relaxation or provider change was required.

The 24 ticket-registry tests and offline/live identity checks pass with 137
shared reservations. CSH-137 is ready for review on
`test/CSH-137-filesystem-environments`; CSH-135 remains the integration
prerequisite. All 21 utility residuals and four original conditions remain
explicitly open under CSH-137.
