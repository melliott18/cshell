# CSH-138: ls size/time sorting option precedence

This bounded continuation starts from integrated CSH-137 (`9539c95`) and adds
144 cases / 576 assertions. It covers `-S -t`, `-t -S`, `-S -t -S`, and
`-t -S -t`; directory entries and reverse-authored operands; physical, `-H`, and
`-L` selection; short, named long and numeric long listings; and reversal.
It changes no shell or vendor C code, selected provider, allowance, or deadline.

The retained Issue 8 [ls specification](ls.html), OPTIONS mutually-exclusive
sets, requires the last `-S`/`-t` option to select the sort key. The `-S`, `-t`,
`-r`, `-H` and `-L` definitions establish size/time keys, reversed ordering and
link/referent selection. STDOUT establishes long fields; `-k` establishes the
1024-byte allocation unit. The source URL and digest are in the section map.

The CSH-134 private graph is reused: four links to three regular files, with
alpha and delta sharing a referent. Size keys are authored file bytes or link
text lengths, independently confirmed with lstat/stat. This ticket's authored
mtime ranks differ from the older cases so size and time order cannot agree:

| Selected metadata | Size order | Modification-time order |
| --- | --- | --- |
| Link itself | bravo, charlie, alpha, delta | alpha, delta, bravo, charlie |
| Regular referent | alpha, delta, charlie, bravo | charlie, bravo, alpha, delta |

Equal keys use C filename order; reversal also reverses ties. Old UTC dates
are January 3–5, 2000. The selected mtime field remains the printed date even
when size determines ordering. Long fields use measured modes, link counts,
account names/IDs and sizes. Directory totals sum raw selected 512-byte counts
before rounding to 1024 bytes, counting every displayed name.

All referent/content/account probes precede final nofollow timestamp stamping.
Exact lstat readback is mandatory; unavailable precision is a setup failure.
Post-exec checks preserve inode/device, modes, ownership, link counts, size,
allocation, mtime, ctime and regular-file atime, plus bytes, link text and entries.
Link/directory atime may change during traversal. Owned temporary graphs are
removed after success, setup/exec failure and timeout. These are kernel-backed
ordinary files, with no injected libc fault or filesystem exhaustion claim.

Four new harness tests exercise all cases with independently constructed output,
reject the opposite sort selection and malformed fields/order, run all four
execution modes, and enforce setup/exec/timeout cleanup. Existing shared tests
retain metadata/content/link/identity mutation detection. Apple's stock `-H`
operand sorting remains a strict failure, never an allowance for the selected
GNU coreutils 9.7 provider.

## Reproduction

Use GNU prerequisites on PATH and a private TMPDIR owned by the invoking UID
and primary GID. On this host the existing verified `gfind` prerequisite was
copied into `build/prerequisites`; pinned providers were built in this worktree.

```sh
mkdir -p build/csh138-tmp
PATH="$PWD/build/prerequisites:$PATH" make -j4 cshell host-profile > build/csh138-build.log 2>&1
PATH="$PWD/build/prerequisites:$PATH" TMPDIR="$PWD/build/csh138-tmp" python3 docs/evidence/csh-138/validate.py native
sh docs/evidence/csh-138/linux.sh
make test-tickets > build/csh138-tickets.log 2>&1
python3 tools/tickets.py check --live > build/csh138-identities.log 2>&1
python3 docs/evidence/csh-138/collect.py
python3 docs/evidence/csh-138/verify.py
```

The validation driver runs all 57 inherited/new targets, followed by separate
strict stock full and provider audits. Docker reuses the pinned CSH-119 image
with current inputs mounted read-only and changed source rebuilt as UID/GID
10001. Fixture and report tmpfs mounts each have a 512 MiB cap. Collection keeps
raw logs, report channels/status/effects/cleanup, exact source and executable
hashes, manifests and provider build logs. The verifier compares every previous
expectation and stock failure identity against CSH-137, then checks the new
matrix, exact timestamps, provenance, and cleanup.

## Boundaries and ownership

This ticket owns only the declared matrix. CSH-137 retains all other utility
residuals and their explicit environment/reason, including interactions of
`-u`/`-c` with `-S`, dangling/cyclic links, arbitrary graphs, time boundaries,
non-C collation, terminal layouts and resources. Vendor implementation ownership
is unchanged. U-034/U-040 remain partial. No sanitizer or hosted native-Linux
run is claimed by this change.

## Validation record

The initial three-test focused harness passes (66.576 seconds). After adding
explicit opposite-key and timestamp assertions plus the setup-failure test,
the four-test oracle/ledger harness passes (2.156 seconds). These early runs are separate and do not replace validation of the final source.

The final-source filesystem harness passes all 283 tests on native macOS
(472.374 seconds) and Docker/Linux (386.074 seconds). Both ownership harnesses
pass all 13 tests. Full selected filesystem profiles pass 17,187 native and
17,259 Linux assertions, including all 576 new assertions on each platform.
All 57 selected validation targets pass with status 0 on both platforms; the
dedicated sort-precedence target also passes all 576 assertions on each.
Native stock full/provider audits retain 1,309/16 failures; Linux retains
578/eight. Exactly 96 native failures are new, all from the existing Apple
`ls -H` operand-sorting behavior. The verifier proves every predecessor
expectation and stock failure identity unchanged, the complete new matrix,
exact timestamps and fields, unchanged selected ls binaries, one final source
digest per platform, and cleanup. All three command statuses are the expected
`0, 2, 1` (selected, strict stock full audit, strict stock provider audit).
No validation retry or selected allowance was introduced.

The 24 ticket tests and offline/live identity checks pass (138 reservations).
Native macOS 14.8.7 arm64 uses UID 501/GID 20; Docker Linux arm64/glibc 2.36
uses UID/GID 10001. The native selected/stock/provider commands take
1644.705/398.760/3.678 seconds (see exact JSON records); Linux takes about
1,737/479/six seconds. Local native file/iconv build hashes differ from the
predecessor; their exact paths, build flags and hashes are retained. The
selected ls hash is unchanged on both platforms. Provider sources and pins
remain unchanged. No separately hosted CI result is claimed.

See [summary.json](summary.json), command JSON records, compressed raw logs
and reports, provider manifests/build logs, [implementation baseline](implementation-baseline.json),
and [verify.py](verify.py). The validation container was removed after evidence
collection; its final state is retained. Both fixture/report tmpfs capacities
were exactly 512 MiB. The worktree remains available for review.
