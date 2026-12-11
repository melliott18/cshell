# CSH-139: ls time selectors and sort-key interactions

This bounded continuation starts from `a9d3746` (integrated CSH-137/138 and
residual handoff). It adds 576 cases / 2304 assertions per platform. Sixteen
option sequences cross directory entries/reverse-authored operands,
physical/-H/-L metadata, short/named/numeric long output, and reversal.
No shell C code, predecessor expectation, allowance or timeout changes.

The retained Issue 8 [ls specification](ls.html), OPTIONS, explicitly makes
-c/-u compete with -S when -t is present, while the last -c/-u independently
selects the long timestamp. The source URL and SHA-256 remain in the section
map. -S/-t define descending primary keys with ascending C-name ties; -r
reverses the entire order. -H/-L select link or referent metadata; STDOUT and
-k define long fields and 1024-byte directory totals.

| Sequences | Sort key | Long timestamp |
| --- | --- | --- |
| uSt, tSu, Stu, tcSu | Access time | Access time |
| cSt, tSc, Stc, tuSc | Change time | Change time |
| tuS, tcuS, Su, uS | Size | Access time |
| tcS, tucS, Sc, cS | Size | Change time |

The existing private graph has four links and three regular referents;
alpha/delta share a referent. Authored byte lengths, pre-exec lstat/stat
identity probes and exact old UTC atime/mtime readback precede strictly ordered
nofollow utime/lstat change-time probes. Those preserve authored atime/mtime.
Before/after clock guards require recent, nonfuture ctime. This matrix always
selects access or change time; authored mtime is independently read back and
preserved. CSH-138 retains the separate size-versus-mtime ordering controls. Each ordering below
is distinct; size/access ties and shared-referent change-time ties use C names.

| Metadata | Size order | Access-time order | Change-time order |
| --- | --- | --- | --- |
| Link itself | bravo, charlie, alpha, delta | alpha, delta, bravo, charlie | alpha, bravo, delta, charlie |
| Referent | alpha, delta, charlie, bravo | charlie, bravo, alpha, delta | bravo, charlie, alpha, delta |

Long fields require measured modes, link counts, accounts/IDs, sizes and the
selected time independently of ordering. Totals sum selected raw 512-byte
counts before rounding to 1024 bytes, including every displayed alias.
Post-exec metadata, regular-file atime, bytes, link texts and directory entries
must remain unchanged. Link/directory atime can change during traversal.
Temporary graphs are removed after success, setup error, exec failure and timeout.
No filesystem exhaustion, injected libc fault or arbitrary timestamp claim is made.

## Provider repair

Both Apple stock ls and the predecessor GNU 9.7 provider retain size order
for `-t -S -u`. The independent failure witnesses are retained in
[development-provider-mismatch.json](development-provider-mismatch.json).
`ls-time-selector-sort.patch` changes only the selected GNU option parser:
a later -c/-u restores time sorting if -t occurred and size is currently
selected. A later -S still wins, and no-t controls keep size sorting. The time
field selection remains independent. No output/status wrapper is used.
The archive is unchanged; the build applies the patch and the manifest hashes
it. This is a local repair, not an upstream acceptance claim. Stock failures
remain strict on both platforms.

Four new harness tests independently construct all 576 expected outputs,
reject alternative keys/fields/order, rotate sixteen sequences through all
four modes, and test partial setup, exec-failure and timeout cleanup. Existing
shared tests retain metadata/content/link/identity and clock-failure detection.

## Reproduction

Use GNU prerequisites on PATH and a private TMPDIR owned by the fixture UID/GID.
The existing verified gfind prerequisite was copied to build/prerequisites;
all selected providers were built in this worktree.

```sh
mkdir -p build/csh139-tmp
PATH="$PWD/build/prerequisites:$PATH" make -j4 cshell host-profile > build/csh139-build.log 2>&1
PATH="$PWD/build/prerequisites:$PATH" TMPDIR="$PWD/build/csh139-tmp" python3 docs/evidence/csh-139/validate.py native
sh docs/evidence/csh-139/linux.sh
make test-tickets > build/csh139-tickets.log 2>&1
python3 tools/tickets.py check --live > build/csh139-identities.log 2>&1
python3 docs/evidence/csh-139/collect.py
python3 docs/evidence/csh-139/verify.py
```

The driver runs all 58 selected validation targets, followed by separate strict
stock full/provider audits. Docker reuses the pinned CSH-119 image with current
inputs mounted read-only and changed source rebuilt as UID/GID 10001. Fixture
and report tmpfs mounts each have a 512 MiB cap. Collection retains raw logs,
channels/status/effects/cleanup, exact source/executable identities, provider
manifests and build logs. The verifier requires every predecessor expectation
and failure identity, all new assertions and changed selected-ls patch provenance.

## Boundaries and handoff

[CSH-140](../../tickets/CSH-140-filesystem-environment-residuals.md) owns all
21 remaining utility contracts and four retained conditions, each with its
original environment and reason. Other permutations, dangling/cyclic links,
arbitrary graphs, time/size boundaries, non-C collation, terminal layouts and
resource failures remain unqualified. Vendor implementation ownership is
unchanged. U-034/U-040 remain partial. No sanitizer or hosted CI run is claimed.

## Validation record

The initial four-test focused harness passes (21.322 seconds), as do the 15
focused ownership/inventory/section-map tests. The final filesystem harness
passes all 287 tests on native macOS (498.052 seconds) and Docker/Linux
(403.799 seconds); both ownership harnesses pass all 13 tests.

Selected filesystem profiles pass 19,491 native and 19,563 Linux assertions,
including all 2,304 new assertions on each platform. Both dedicated selector
targets pass all 2,304 assertions. All 58 required Linux targets pass in one
invocation. Native completion includes the unchanged text/language recovery
below; the initial Make status remains 2. No source/provider, expectation,
allowance or deadline change was made for that retry.

Stock full/provider audits retain 2,157/16 native and 1,154/eight Linux failures.
All predecessor failures remain: 848 native and 576 Linux failures are new.
The combined verifier passes exact case/mode coverage, unchanged predecessor
expectations and verdicts, independent timestamp/metadata probes, source/build
provenance, the selected ls patch digest, inherited residual dispositions and
cleanup. See [summary.json](summary.json), command records, compressed raw logs
and reports, [baseline](implementation-baseline.json), and [verifier](verify.py).

Native macOS 14.8.7 arm64 uses UID 501/GID 20; Docker Linux arm64/glibc 2.36
uses UID/GID 10001. The selected/stock-full/stock-provider commands take
2200.8/599.8/5.9 seconds natively and 2903.9/251.7/1.9 seconds in Linux.
Both tmpfs limits are exactly 512 MiB. The stopped validation container was
removed after collection; its final state is retained. Native file/iconv build
hashes also differ from the predecessor with unchanged sources/pins; exact
paths, flags, binaries and build logs are retained. The repaired ls binary
changes on both platforms as expected. No sanitizer or hosted CI is claimed.
The 24 ticket tests and offline/live identity checks pass with 140 reservations.

## Retained native observer failure

The first native filesystem profile passes all 19,491 assertions, but the
subsequent inherited text recipe fails `cat`, `head` and `cmp` write-termination
observations in direct mode. In each case `/usr/bin/sample` exceeds its unchanged
four-second subprocess deadline. Each owned provider is reaped and its fixture
removed. The original report is retained in `native-initial/` and, after the
validation driver completes, as `native-text-observer-failure.json.gz`.
No shell/ls behavior failure is inferred from this observer timeout.

As in CSH-134, the failed text recipe and the language harness/profile it
prevented are retried on the same sources, binaries, provider inventory, limits
and expectations. Successful prerequisites and filesystem recipes are not
repeated. The original Make status remains nonzero; completion requires three
successful recovery recipe records and unchanged verdicts for every other text
case. The two existing unavailable disposable-filesystem capacity witnesses
remain unchanged. After the original validation driver has finished, run:

```sh
PATH="$PWD/build/prerequisites:$PATH" TMPDIR="$PWD/build/csh139-tmp" python3 docs/evidence/csh-139/recover-native.py
python3 docs/evidence/csh-139/collect.py
python3 docs/evidence/csh-139/verify.py
```

All three recovery recipes pass without changes: the text profile has 866
passes, zero failures and the same two unavailable capacity witnesses; the
language harness passes and the language profile has 1,089 passes and no
failures. Their durations are 43.338, 6.971 and 38.614 seconds. The verifier
requires identical source/provider identities, limits, shell binary, coverage
and expectations between original and retry, successful original cleanup, and
unchanged verdicts for every other text case. The original combined Make
command remains nonzero in the evidence. Linux required no retry.


### Stock short-output coincidence

The native full stock audit retains all 1,309 predecessor failures and adds
848, for 2,157 total. Sixteen short -H operand assertions with `tSc`/`tuSc`
pass because two Apple behaviors cancel: physical-link size order
(bravo, charlie, alpha, delta) happens to equal the required referent ctime
order. Their long-format counterparts still fail the metadata fields. The
exact fixture expectations remain unchanged; this observed short output does
not establish correct -H or selector semantics. The verifier records these
sixteen actual passes explicitly and keeps every failing assertion strict.
