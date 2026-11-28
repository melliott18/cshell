# CSH-136 combined stack acceptance and integration

This report covers the 20 implementation increments CSH-115 through CSH-134
and the shared CI repairs in CSH-136: a completion scope of 21 tickets. Ten
other tickets retain unfinished obligations, including CSH-054's historical
transcript mismatches. The recorded qualification combines source-specific
completed results; failed and cancelled whole jobs retain their original
conclusions. Final combined acceptance includes the passing repaired hosted
tail result recorded below.

## Integration and source boundaries

Aggregate integration PR: [#287](https://github.com/melliott18/cshell/pull/287).
Original validation PR: [#286](https://github.com/melliott18/cshell/pull/286).
Final merge commit: `58207c1d4f0ba486ca1779abfc94f30ec5fd6a95`.
Qualification head: `b5ac1ce7f2a7797f05d3d01c92f4650c32e29814`.
Qualification tree: `3ffb5f7230ae915d9f215bfc4feff4dc8778c628`.
Integration head tree: `3ffb5f7230ae915d9f215bfc4feff4dc8778c628`; merge tree: `3ffb5f7230ae915d9f215bfc4feff4dc8778c628`.
All 20 original implementation heads listed below are ancestors of the
qualification head; their original commits are preserved.

The qualification revisions have these boundaries:

- `73c284a37f0d39c873c3aacb670a83f236a01ae5` combines the 20 implementation
  heads, CSH-129's ed response-capture repair, and CSH-136's Darwin provider,
  service-harness and Docker privilege fixes.
- `dbde84dfab274224e1762b5f1eb7fbccd878e784` adds Linux sanitizer provider
  defaults after the newly reached controlled-credential failure.
- `b5fecc928ee8fe89a5d14267d17c427ee6ed6b5c` splits the exit-operand fixture
  into independently bounded cases and adds coverage regression and focused CI.
- `7a93bb390d379047d80a4e0d1a1c23698a28f48d` changes only two workflow job
  budgets relative to `b5fecc9`. Its full macOS sanitizer run completes runtime,
  signal, terminal and filesystem qualification before the whole-job deadline
  interrupts the subsequent text suite.
- `92c339fa2267cf908d9626efcb67ba981b267d81` differs from `7a93bb3` only in
  three workflow files. Runtime, tests and providers are unchanged. It supplies
  larger whole-job budgets and a separate replay of the unfinished profile tail.
- `b5ac1ce7f2a7797f05d3d01c92f4650c32e29814` repairs the Darwin text
  observer after that tail reveals three failures while sampling across exec.
  It changes the observer, its caller, regression tests and the tail workflow.
  Runtime and provider source, case expectations and deadlines are unchanged.

## Source-specific validation matrix

| Source | Qualification | Recorded result and scope |
| --- | --- | --- |
| `73c284a` | Local native selected host profile and language checks | PASS: 16,179 filesystem, 1,162 general host, 1,089 language and 980 permission assertions; 268 filesystem and 13 ownership harness checks. Strict public/direct ed SIGINT assertions and fixture cleanup pass. Retained reports identify source and providers. |
| `73c284a` | [Tests run 46170463319](https://github.com/melliott18/cshell/actions/runs/46170463319), ordinary macOS stages | PASS: ordinary runtime, terminal, complete selected host profile, selected-PATH runtime/PTY and harness stages. The job later fails its separate sanitizer stage. |
| `73c284a` | Same run, native Ubuntu GCC job 141057473255 | PASS: ordinary and complete ASan/UBSan runtime and host-profile stages. |
| `73c284a` | Same run, macOS/Ubuntu language jobs, isolated services and application container | PASS: both ordinary and sanitizer language configurations; Darwin formatter allocation recovery; isolated service effects and cleanup; application-owned restricted-container checks. |
| `73c284a` | Same run, Docker ordinary stages | PASS: build/runtime, PTY, complete selected profile, harness, controlled identities/private devices, timeout ownership and unequal invocation identities. Controlled sanitizer qualification fails; the final unprivileged sanitizer stage is not reached. |
| `73c284a` | Retained hosted selected-filesystem reports | PASS: 16,179 macOS and 16,251 Linux assertions. Provider audits and source/provider manifests are retained separately from stock-provider failures. |
| `dbde84d` | [Docker sanitizer run 46176357225](https://github.com/melliott18/cshell/actions/runs/46176357225), controlled job 141075861324 | PASS: 2,281 utility and 1,072 permission assertions. Exact unequal identities, stdout/status, sanitizer-diagnostic rejection and cleanup remain enforced. |
| `dbde84d` | Same run, full unprivileged job 141075861122 | PASS: 3,950 runtime, 16,251 filesystem, 1,162 general host, 988 permission and 1,089 language assertions; 268 filesystem harness checks. Container exits zero and owned-container removal succeeds. |
| `b5fecc9` | [Native run 46178679824](https://github.com/melliott18/cshell/actions/runs/46178679824), Linux job 141083091756 | PASS: 1,174 ordinary and 1,174 sanitizer signal cases, including all 768 operand/mode witnesses. |
| `b5fecc9` | Same run, macOS job 141083092114 | Ordinary signals PASS: 1,081 cases and coverage regression. The subsequent full sanitizer attempt is CANCELLED and superseded by the larger-budget run below. |
| `7a93bb3` | [Native run 46179334307, macOS job 141085103613](https://github.com/melliott18/cshell/actions/runs/46179334307/job/141085103613) | Completed sanitizer components PASS: 3,950 runtime; 1,081 signals, including all 768 operand/mode witnesses; 30 jobs-PTY and 33 runtime-PTY; 980 permission; 1,162 selected-host with zero gaps; 16,179 filesystem; 485 catalog; 794 formatted-output; and 268 filesystem harness checks. The whole job is CANCELLED at its 120-minute deadline during text, after 332 passing text records; languages have not started. No actual test or sanitizer failure is recorded. |
| `3d7096c` | [Independent full-profile replay 46186796598](https://github.com/melliott18/cshell/actions/runs/46186796598) | CANCELLED as superseded after the original full run completes all 16,179 filesystem assertions. This workflow-only revision has the same runtime/test/provider source as `7a93bb3`; the cancelled backup supplies no complete-profile pass. |
| `92c339f` | [Profile tail run 46190186052](https://github.com/melliott18/cshell/actions/runs/46190186052) | FAIL: 863 text assertions pass, three exec-mode blocked-write observations fail because the sampler report is absent, and two capacity cases remain unavailable. Language qualification is not reached. All three failed fixtures are reaped and removed. |
| `b5ac1ce` | Local Darwin sanitizer observer before/after and full text replay | Targeted repair: the original observer passes three direct cases and fails three exec cases; the repaired observer passes all six with cleanup. The same retained ASan binary then passes 866 text assertions with zero failures and two unchanged unavailable capacity cases. This local evidence is separate from hosted qualification. |
| `b5ac1ce` | [Repaired profile tail run 46191536300](https://github.com/melliott18/cshell/actions/runs/46191536300) | PASS: 866 text assertions, zero failures and two existing unavailable ENOSPC cases; all 1,089 sanitizer language assertions pass. All 21 text and 13 language harness tests pass. All six direct/exec blocked-write witnesses retain exact SIGTERM, empty streams, selected image and cleanup. All 483 tracked source hashes match this head; two generated provider headers are recorded separately. Text and language source/binary identities match, with all 866 text and 1,089 language fixtures removed. |

Rows marked PASS have zero assertion failures. Failed attempts, capability
gaps and skips retain their separate classifications. The `7a93bb3` artifacts
also contain passing allocation, service-codec and terminal reports; the
source audit verifies all 483 tracked files in their 485-file manifests, with
two generated provider headers recorded separately. Expected missing-provider
messages inside passing harness rejection tests are not product test failures.

### Source equivalence and the unfinished tail

Between `73c284a` and `dbde84d`, the sole provider-source change is
`tools/host-profile/test.c`: default option hooks guarded by Linux and
address-sanitizer instrumentation. Retained preprocessing confirms identical
ordinary Linux output and identical ordinary/sanitized Darwin output. Fresh
complete Linux sanitizer qualification covers the changed branch. Earlier
ordinary and Darwin records retain their stated scope under this verified
source boundary, without treating distinct commits as identical source records.

The tail workflow builds `cshell`, `host-profile` and
`build/tests/host_ed_faults` using the same ASan/UBSan flags and environment,
then runs the exact selected-path text command, language harness tests and
language command from the full-profile recipe. At `b5ac1ce` it also runs the
text harness regression suite before qualification. These cases use installed
locales and have no generated catalog-path dependency. Ordinary text and
repaired-provider audits do not substitute for this sanitizer text coverage.

The earlier macOS language sanitizer artifact independently contains 1,089
unique passing cases, all with verified fixture cleanup, plus 13 passing
harness tests. Its actual PR checkout tree is identical to `73c284a`. All 482
tracked source hashes match that revision; only the unrelated signal fixture
and Linux-guarded provider source differ at `7a93bb3`, and both generated
provider-header hashes match. The additional `b5ac1ce` repair is confined to
the text observer and its tests; it does not change language inputs. The repaired
tail replay is recorded separately above; language equivalence does not
substitute for successful sanitizer text qualification.

## Darwin blocked-write observer repair

The first complete hosted tail fails only the exec-mode `cat`, `head` and
`cmp` write-termination observations. Local before/after records retain the
same sanitizer binary. The original observer reproduces three exec failures;
additional transition records show `/usr/bin/sample` attaching while the owned
PID still names cshell, then observing that PID as the selected utility after
exec. Locally the returned report describes cshell with an empty call graph;
the hosted failures have no report file. These are preserved as distinct
observations of the observer's attachment boundary.

The repair waits until `proc_pidpath` identifies the selected executable by
file identity before attaching the sampler, and checks that identity again
after sampling. This rendezvous consumes the existing five-second case budget.
The sampler still must attest the owned PID and repeated write frames in the
call graph while the private pipe remains full. The exact SIGTERM result,
empty diagnostics, child reaping and fixture removal are unchanged. Image
identity alone cannot satisfy the blocked-write assertion.

Regression tests reject an incorrect PID, read-only or single-write samples,
missing call graphs, zero-status sampling without a report, exited providers
and image waits that exceed the existing deadline. Targeted local cases pass
six of six; the full local sanitizer text replay passes 866 assertions with
the same two unavailable ENOSPC cases. Its source hashes match the committed
observer, caller and regression tests. Hosted acceptance of this changed
observer is supplied by the passing complete tail result above. The Linux wchan
observation branch and the already completed runtime/filesystem assertions
are unaffected.

## Implementation review and acceptance

All 20 implementation PRs were reviewed in dependency context, including the
independent CSH-129 ed capture repair. No actionable defect was found in the
reviewed increments. Review covered all 38 retained native/Linux selected
filesystem reports for CSH-115 through CSH-134, excluding the separate CSH-129
track: unique case identities, passing assertions and cleanup, predecessor
preservation, and unchanged expected values apart from documented fixture
identities. Final historical totals are 16,179 native and 16,251 Linux cases.

The unchanged CSH-134 verifier passes against original revision
`e22f8c832c68952c9edd59ccaedfac7b5f88b292`, including both 483-file source
manifests, predecessor expectations and stock failure identities. The retained
source SHA-256 values are
`3eb9d02dedb7a5484f1f73f9b8abc77e23ea2f3523dc01e4cd8a733db334850f` (native) and
`7c83fb4c9575fcdd0516a4f275f58afb4fe44b37ef8bcfc185cf4144822dbcbe` (Linux).
This historical verification uses the original revision, not the integration
revision whose source hashes necessarily differ.

CSH-119/PR #253 and CSH-121/PR #257 had combined-profile acceptance gates after
historical permission, observer and ed failures. Their supporting evidence is
the complete ordinary combined profiles and the source-attributed sanitizer
components above and the passing repaired hosted text/language tail. CSH-120/PR #255 and CSH-125/PR #265 were dependency-held
drafts with passing scoped evidence. Their implementation heads are preserved
with their predecessors. Earlier failing runs remain failed observations.

## Exit-operand repair and controlled model

The signal fixture retains `(exit n); printf "%s\n" "$?"`, every operand
0–255 in string/file/stdin modes, exact stdout, empty stderr, outer status zero,
five-second case bounds and the 600-second suite wrapper. Aggregation alone
changes: 48 sixteen-operand fixtures become 768 independent operand/mode
fixtures. Total cases increase from 361 to 1,081 on Darwin and from 454 to
1,174 on Linux. Hosted ordinary and sanitizer results cover every operand/mode
pair exactly once.

On the same local Darwin ASan binary, the original 48 batches pass in
60.85 seconds (maximum case 1.541 seconds); the 768 independent cases pass in
138.32 seconds (maximum case 0.501 seconds). This does not reproduce the hosted
slowdown. Extra shell starts increase total work while reducing the work within
each unchanged case deadline.

The [controlled workload model](../evidence/csh-136/signal-budget/README.md)
adds 350 milliseconds per printf: all three original batches time out while
all 48 independent operand/mode cases pass, with a 0.629-second maximum. This
demonstrates deadline aggregation only. It does not establish the actual hosted
ASan, operating-system or scheduling cause. Historical hosted failures, local
before/after observations, the model and final hosted qualification remain
separate evidence records.

## Preserved implementation PRs and ticket scope

The 20 implementation increments below and CSH-136 comprise the 21-ticket
completion scope. Their finite accepted contracts do not include the
successor's residual obligations or complete POSIX utility-family conformance.

| Ticket | Issue | Preserved implementation PR | Original head |
| --- | --- | --- | --- |
| CSH-115 | [#242](https://github.com/melliott18/cshell/issues/242) | [#245](https://github.com/melliott18/cshell/pull/245) | `ed627f758297f068850aa9f2892172485813aa91` |
| CSH-116 | [#244](https://github.com/melliott18/cshell/issues/244) | [#247](https://github.com/melliott18/cshell/pull/247) | `0b5d6d830f7e811f9e7857a28c01e720c10f4cc9` |
| CSH-117 | [#246](https://github.com/melliott18/cshell/issues/246) | [#249](https://github.com/melliott18/cshell/pull/249) | `de194ba28c0535d0205ddabdbbc7c29f1bf1d2f3` |
| CSH-118 | [#248](https://github.com/melliott18/cshell/issues/248) | [#251](https://github.com/melliott18/cshell/pull/251) | `083c98228c010710ccd512bb85ddaf31664be19f` |
| CSH-119 | [#250](https://github.com/melliott18/cshell/issues/250) | [#253](https://github.com/melliott18/cshell/pull/253) | `b9eb862fba1afa6d45a9a7675171a1943eeb962e` |
| CSH-120 | [#252](https://github.com/melliott18/cshell/issues/252) | [#255](https://github.com/melliott18/cshell/pull/255) | `b095df647f246f8844cbae41df185f53be63e258` |
| CSH-121 | [#254](https://github.com/melliott18/cshell/issues/254) | [#257](https://github.com/melliott18/cshell/pull/257) | `a960541ed3885020bb184c67b5bee7dda46a876f` |
| CSH-122 | [#256](https://github.com/melliott18/cshell/issues/256) | [#259](https://github.com/melliott18/cshell/pull/259) | `4749b8185a302d2c867a2f641c19f7c87574522d` |
| CSH-123 | [#258](https://github.com/melliott18/cshell/issues/258) | [#261](https://github.com/melliott18/cshell/pull/261) | `7d94d87fd4bec77cada7aae97d1fc96daaade925` |
| CSH-124 | [#260](https://github.com/melliott18/cshell/issues/260) | [#263](https://github.com/melliott18/cshell/pull/263) | `0d0fd9c22d64148a990cce86e364d2c681f37dad` |
| CSH-125 | [#262](https://github.com/melliott18/cshell/issues/262) | [#265](https://github.com/melliott18/cshell/pull/265) | `330c8c32e1aff794479442225f22c583782ad497` |
| CSH-126 | [#264](https://github.com/melliott18/cshell/issues/264) | [#267](https://github.com/melliott18/cshell/pull/267) | `9e611d4a342490bb2b545bbb5259d11d9242b6c9` |
| CSH-127 | [#266](https://github.com/melliott18/cshell/issues/266) | [#270](https://github.com/melliott18/cshell/pull/270) | `44cedbe419ae300aa55c956f13f1261a8ac0cc34` |
| CSH-128 | [#268](https://github.com/melliott18/cshell/issues/268) | [#272](https://github.com/melliott18/cshell/pull/272) | `11a53fcc507dd9bda7cd9beb7b3c6c5b4d6e2a25` |
| CSH-129 | [#269](https://github.com/melliott18/cshell/issues/269) | [#273](https://github.com/melliott18/cshell/pull/273) | `82664b8dc21b1d4da5f61f07a14c64fed8a421f6` |
| CSH-130 | [#271](https://github.com/melliott18/cshell/issues/271) | [#275](https://github.com/melliott18/cshell/pull/275) | `9eac8d43dfb9ba1d6b2b93e93d198a66114290de` |
| CSH-131 | [#274](https://github.com/melliott18/cshell/issues/274) | [#277](https://github.com/melliott18/cshell/pull/277) | `6a7169a19869cc30e70a4af1aab905e276b505a4` |
| CSH-132 | [#276](https://github.com/melliott18/cshell/issues/276) | [#279](https://github.com/melliott18/cshell/pull/279) | `5fcae6867fc0bb6e4c5c3fe44037bcbd8d23fb4a` |
| CSH-133 | [#278](https://github.com/melliott18/cshell/issues/278) | [#281](https://github.com/melliott18/cshell/pull/281) | `58a2b547c2f414e5fb34fa9d7f44146730bf636b` |
| CSH-134 | [#280](https://github.com/melliott18/cshell/issues/280) | [#283](https://github.com/melliott18/cshell/pull/283) | `e22f8c832c68952c9edd59ccaedfac7b5f88b292` |

## Retained failures and cancelled attempts

- Original Darwin `id/groups` mismatches remain in the PR #245/#273 logs.
  Pinned GNU coreutils 9.7 `id` supplies process credentials while preserving
  the strict kernel process-group oracle.
- Root-invoked ordinary filesystem qualification retains 543 failures and
  83 errors. Ordinary qualification runs unprivileged; root is restricted to
  explicitly controlled credential and private-device cases.
- The original host-service discovery timeout remains retained. Unit fault
  tests isolate provider discovery to exercise the intended injected failure;
  the separate hosted isolated-service qualification passes.
- The first local combined permission-harness attempt retains one control
  failure and one timeout error. The later complete native profile passes the
  same harness and public cases.
- The first hosted Docker controlled sanitizer attempt retains 2,257 passes
  and 24 failures. Reproductions show the intended options present in the
  environment while `/proc/self/environ` returns EACCES after unequal-ID exec.
  Provider defaults preserve the existing no-leak/fatal-ASan/fatal-UBSan policy
  when discovery is unavailable. Exact credentials and expectations remain;
  deliberate ASan and UBSan faults still fail. Linux LeakSanitizer qualification
  is not claimed.
- macOS sanitizer job 141057473259 retains 348 passes and 13 five-second
  exit-operand batch failures. Each failure has a correct prefix through 13–15
  of 16 operands and output within 0.377 seconds of its deadline, without an
  associated sanitizer diagnostic. The granularity repair changes no assertion
  or bound and does not assign an unproven shell or operating-system cause.
- Tail run 46190186052 retains 863 passes, three exec sampling failures and
  two unavailable capacity cases. Its missing-report failures are not relabeled
  as passes after the observer repair, and the unreached language commands
  contribute no result from that run.
- macOS job 141085103613 completes the core and filesystem assertions but is
  cancelled during text at the 120-minute whole-job limit. Its 332 passing text
  records are partial coverage; they do not establish a complete text pass.
  The backup and earlier smaller-budget attempt remain cancelled as recorded
  in the validation matrix. Other cancelled duplicate workflows and the local
  Docker duplicate also retain their dispositions.

At the final workflow revision, dedicated full/profile jobs have 180-minute
budgets, the ordinary-plus-sanitizer native macOS job has 240 minutes, and the
isolated tail has 90 minutes. These accommodate measured aggregate workload;
all individual case and suite deadlines remain unchanged. Cancellation and
indirect-merge badges supply no qualification evidence.

## CSH-054 retained transcript obligation

CSH-054 remains open after the passing exit-operand repair. Separate September
26 issue comments identify background-resume transcript mismatches in
[runs 36248784353](https://github.com/melliott18/cshell/issues/90#issuecomment-5847148114)
and [36249343939](https://github.com/melliott18/cshell/issues/90#issuecomment-5847221145),
plus the earlier cited CSH-042 run 36220761709. The first two report 7,216
expected bytes versus 7,328 and 7,440 captured bytes. Original job 108422789637
has no status mismatch. Its diagnostic retains only a 1,024-byte prefix and
length, so the complete extra output and its cause are unavailable.

CSH-057's deterministic foreground-continuation repair addresses a later,
separately identified status-1/mismatch observation in run 36313720185.
CSH-069 H07 dispositions job 108450341412 from another run; its own record
explicitly distinguishes similar symptoms across revisions. Neither records
an explicit repair or disposition of the older issue #90 observations. Those
remain owned by CSH-054; the passing exit-operand subset does not discharge them.
The [retained review](../evidence/csh-136/signal-budget/historical-transcript-review.md)
links the exact comments, runs and scoped later dispositions.

## Remaining-ticket review

Ten tickets remain open. The unchecked counts describe the acceptance lists
at review; CSH-054 additionally retains an obligation identified in issue
comments. Existing finite coverage remains accepted within each ticket's
latest ledger, while the concrete remainder below stays unqualified.

| Ticket / issue | Status at review; unchecked | Concrete unfinished scope and effect of this integration | Evidence anchors |
| --- | --- | --- | --- |
| CSH-054 / [#90](https://github.com/melliott18/cshell/issues/90) | ready; historical comment obligation remains | Open for the September 26 hosted background-resume transcript mismatches: runs 36248784353 and 36249343939, plus the cited earlier 36220761709. Correct exit-operand results do not establish a causal repair or explicit disposition of these older mismatches. Later CSH-057 and CSH-069 records identify different observations and cannot silently absorb these. | [Exact comment/run and disposition review](../evidence/csh-136/signal-budget/historical-transcript-review.md); [Retained original job excerpt](../evidence/csh-136/signal-budget/historical-transcript-excerpt.txt) |
| CSH-071 / [#143](https://github.com/melliott18/cshell/issues/143) | in-progress; 4 | Privileged Darwin ACL/credential qualification, changed fakeowner socket/stat and non-owner chmod behavior, additional credential/filesystem mappings, authentication/login fixtures and complete-page coverage remain. The original named-group stall also lacks a captured natural recurrence. The new id provider and Linux sanitizer-policy repair qualify the existing subset only. | [Acceptance](CSH-071-host-permissions-identities.md); [Current conditions](../host-permissions-identities.md); [Stall boundary](CSH-071-host-permissions-identities.md) |
| CSH-073 / [#145](https://github.com/melliott18/cshell/issues/145) | review; 1 | Complete applicable pages/common defaults for 25 text utilities remain unqualified: examples include non-C comm/join/sort collation, diff directory/loop and context-format coverage, od remaining types, and per-utility I/O/resource faults. The five original capability prerequisites now have witnesses. Passing selected-profile replays do not finish the remaining ledger. | [Acceptance](CSH-073-host-text-streams.md); [Latest boundary](CSH-073-host-text-streams.md); [Per-utility remainder](../../tests/host_text_contracts.json) |
| CSH-074 / [#146](https://github.com/melliott18/cshell/issues/146) | review; 1 | Complete pages/common defaults for eight language/editor utilities remain: further grammar/options/resources, patch prompts, inherited signals and locale/default partitions. CSH-129 repairs ed response capture and the 1,089 passing language assertions establish that selected subset; neither supplies the full language/editor contracts. | [Acceptance](CSH-074-host-languages-editors.md); [Latest continuation](CSH-074-host-languages-editors.md); [Section ledger](../../tests/host_language_contracts.json) |
| CSH-075 / [#147](https://github.com/melliott18/cshell/issues/147) | ready; 5 | Dedicated qualification has not started. Fourteen process/execution utility contracts still need independent oracles, including true/false loader/resource faults, owned kill credential/process limits, env ARG_MAX exec-entry distinctions, sleep duration/overflow and independent host-sh semantics. Existing broad CI passes exercise earlier subsets, not this ticket’s six retained conditions. | [Conditions](CSH-075-host-execution-processes.md); [Acceptance](CSH-075-host-execution-processes.md); [Unstarted track](CSH-075-host-execution-processes.md) |
| CSH-076 / [#148](https://github.com/melliott18/cshell/issues/148) | in-progress; 1 | Complete seven-utility locale/catalog coverage remains: catalog search/plural/format/error/resources, iconv charmaps and encodings, full locale categories/quoting, and localedef categories beyond LC_NUMERIC, installation and fault atomicity. Fresh catalog/sanitizer passes validate existing cases without completing these omitted partitions. | [Acceptance](CSH-076-host-locale-catalogs.md); [Implementation boundary](CSH-076-host-locale-catalogs.md); [Unqualified map](../../tests/host_catalog_scope.json) |
| CSH-078 / [#150](https://github.com/melliott18/cshell/issues/150) | in-progress; 1 | Scheduler calendar/cron matching needs a controllable daemon clock or disposable VM; full mail/codec/queue/error/signal partitions remain. Native macOS service claims need isolated services/identities, and actual print/copy/banner/device-failure claims need a dedicated printer. The service-harness discovery fix and passing disposable Linux service job do not provide those environments. | [Acceptance](CSH-078-host-service-utilities.md); [Required environments](../host-service-profile.md) |
| CSH-079 / [#157](https://github.com/melliott18/cshell/issues/157) | blocked; 1 | Historical Darwin 23.6 near-ARG_MAX/low-stack exec and cleanup investigation still needs a disposable resettable Mac; none was supplied. Other locale/format/signal and allocation partitions also remain bounded. Selected GNU formatter allocation recovery is repaired and passing; the original stock-libc crash remains historical evidence. | [Unchecked investigation](CSH-079-formatted-output-residuals.md); [Selected repair and current blocker](CSH-079-formatted-output-residuals.md); [Current scope](CSH-079-formatted-output-residuals.md) |
| CSH-081 / [#159](https://github.com/melliott18/cshell/issues/159) | in-progress; 2 | Physical serial baud/parity/flow-control effects remain unsupplied; PTYs cannot establish them. Positive Darwin registered sessions, observable terminal/emulator effects, and further credential/locale/signal/resource/error partitions also remain. Existing 1,440 terminal/data and 140 Linux registered-session witnesses, including fresh replays, remain finite subsets. | [Acceptance](CSH-081-host-terminal-residual-contracts.md); [Latest per-utility boundaries](../host-terminal-contracts.md); [Required environments](../host-terminal-contracts.md) |
| CSH-135 / [#282](https://github.com/melliott18/cshell/issues/282) | backlog; 4 | Successor to the reviewed filesystem stack, with no new implementation. Four retained conditions remain: pwd inaccessible ancestors/total PATH_MAX, find depth/descriptor/locale limits, ls non-C collation/size or filesystem exhaustion, and rm mount/depth/arbitrary prompt graphs. Additional utility-specific graphs, races, credentials/ACLs, clock and resource boundaries remain; CSH-134 expressly transfers them here. | [Open dispositions](CSH-135-filesystem-environment-residuals.md); [Four retained conditions](CSH-135-filesystem-environment-residuals.md); [Acceptance](CSH-135-filesystem-environment-residuals.md) |

The ten residual owners retain the missing environments, observations and
assertions listed above. Completion of this integration does not broaden their
contracts or convert unavailable partitions into passing results.
