# CSH-054: Complete residual jobs and signal contracts

- Status: done
- Type: fix
- Kind: implementation
- Parent: None
- Depends on: CSH-034, CSH-035
- Branch: fix/CSH-054-signal-contracts
- Issue: [#90](https://github.com/melliott18/cshell/issues/90)

## Closure — 2026-12-15

The [three-run investigation](../evidence/csh-054/resume/README.md) records
each original checkout, failure and reopening condition. On each historical
tree, controlling the order of Ctrl-C and foreground continuation reproduced
the observed output growth without changing the final status. The integrated
shell passed both schedules and the ordinary PTY and terminal fault tests.
The original differing bytes were truncated, so attribution remains uncertain.
This closes the transcript follow-up by individual disposition. CSH-136
previously completed the independent exit-operand work.

## Historical reopening for hosted exit-operand timeouts

The [CSH-057 final hosted audit](../evidence/csh-057-final-verification/README.md)
retains 17 ASan/UBSan `signal contracts: exit operands` batch timeouts in
macOS push job `110543631273` at `48af5bc`. The 0–15 batch fails in string/file
modes; batches 16–95 fail in all three modes. Each exceeds its unchanged
five-second case bound. The signal suite reports 344 passed and 17 failed,
and `make test-traps` fails. The complete same-tree PR workflow passes, but
that pass does not explain or erase the push failures. Earlier five-batch
failures remain in the [prior hosted record](../evidence/csh-057-terminal-crash-notification/hosted-verification/README.md).

This ticket is reopened to diagnose those exit-operand timeouts. They are
separate from the repaired CSH-057 retention and terminal cases, which pass
both final macOS runs. No shell defect, common root cause, or unsolvable
condition is inferred merely from these elapsed-time failures. Existing
case bounds and assertions remain enforced.

- [x] Diagnose the recurrent hosted exit-operand timeouts, retain failures and
  controlled evidence, and repair the demonstrated cause or document a scoped
  disposition before closing this follow-up.

The [CSH-082 hosted audit](../evidence/csh-082/hosted/README.md) retains another
occurrence at `bd15896`: push job `112444856222` times out after five seconds
in the 48–63 batch's string and file modes, with output through operand 61.
The sanitizer signal suite reports 359 passed and two failed; normal-build
cases and the identical-tree PR workflow pass. CSH-057 retention passes in both
builds and workflows. These observations remain owned here and do not establish
a common root cause or close this follow-up.

## Scoped exit-operand repair: 2026-11-28

CSH-136 retains the recurring hosted failures and replaces each sixteen-operand
batch with independently bounded operand/mode fixtures. All 768 exact witnesses
pass in ordinary and sanitizer builds on hosted macOS and Linux. Five-second
case and 600-second suite deadlines remain unchanged. The local delay model
demonstrates aggregation pressure without claiming the underlying hosted
scheduler/ASan cause. See the [acceptance record](acceptance-review-2026-11-28.md)
and [controlled evidence](../evidence/csh-136/signal-budget/README.md).
This completed the exit-operand follow-up. The transcript observations below
were investigated separately.

## Historical background-resume transcripts

Issue #90's [September 26 report](https://github.com/melliott18/cshell/issues/90#issuecomment-5847148114)
and [duplicate-run report](https://github.com/melliott18/cshell/issues/90#issuecomment-5847221145)
retain separate background-resume transcript mismatches in runs 36248784353
and 36249343939, plus the referenced earlier CSH-042 run 36220761709.
The first two report 7,216 expected versus 7,328 and 7,440 captured bytes.
The original failure diagnostic exposes only output prefixes; the complete
extra text is unavailable in that diagnostic.

Later CSH-057 and CSH-069 repairs/dispositions name different observations.
Those records alone could not establish a common cause. The December
investigation above addresses these exact runs separately. See the
[retained review and original excerpt](../evidence/csh-136/signal-budget/historical-transcript-review.md).

- [x] Diagnose or explicitly disposition the three historical transcript
  observations above with matching evidence, preserving their separate identities.

## Goal

Integrated in [PR #105](https://github.com/melliott18/cshell/pull/105).
Combined revision `a57d404` passed full local native tests (3,113 runtime
cases, terminal suites, host qualification, 71 harness self-tests) and hosted
Linux/Docker normal and sanitizer checks in run 36273124710. Hosted macOS
sanitizer checks were still running at integration. Scoped residual work and
capability limitations below remain open; integration is not a conformance claim.

Resolve the concrete defects and finish the narrower unverified obligations in
[CSH-050's clause map](../jobs-signals-evidence.md). This ticket owns residual
[EXEC-009, JOB-001–003, SIG-001–003](../posix-matrix.md), and
[U-008, U-015, U-026, U-032](../posix-utilities.md) evidence. CSH-050's new passing
witnesses do not close these requirement families or CSH-012.

## Confirmed defects

At CSH-050's source based on `b692aa5`, on macOS 14.8.7 arm64:

| Invocation | Required result and source | Observed |
| --- | --- | --- |
| `./cshell -ic 'kill -s TERM $$; echo alive'` with redirected stdin | Interactive sh ASYNCHRONOUS EVENTS requires ignoring untrapped TERM: stdout `alive\n`, status 0 | Empty stdout/stderr; process killed by TERM (`subprocess` return code -15) |
| `./cshell -c 'kill -s term $$'` | kill OPTIONS requires case-independent names: successful signal delivery terminates this noninteractive shell with TERM | Status 1, empty stdout, `cshell: kill: invalid signal\n` |

Both probes use the bounded session runner in `tests/execute.py`, five seconds,
`LC_ALL=C`, and no terminal. Reproduce using `bounded_run`, not a command that
could signal the invoking developer's shell. They were also reproduced in the
CSH-050 Linux image. They are failures, never expected-success regression
oracles. Add passing regressions when fixed, including inherited signal ignores,
trap overrides, child exec defaults and case-independent `-s 0`/signal names.

## Loaded macOS cleanup failure

A CSH-050 run of `make -j4 test test-pty test-harness`, concurrent with a
separate full sanitizer build/run and Docker build/run, failed P `Ctrl-Z jobs bg
fg Ctrl-C` in `pty_harness.cleanup_session`: `/bin/ps -axo pid=,stat=` timed out
at 0.99965 seconds. There was no transcript or foreground assertion failure.
This is a failed loaded run, not a recurrence proven to have CSH-044's prompt
write cause. CSH-054 owns reproducing and resolving this transport/load boundary
with the CSH-040 cleanup harness; isolated later passes do not erase it.
The concurrent sanitizer suite had the same cleanup timeout in `nested
background startup and restoration` (0.99924 seconds). A Docker harness run
also failed `test_snapshot_failure_reports_teardown_error_and_reaps_leader`
before process setup and `test_terminal_control_characters_deliver_interrupt_quit_and_eof`
waiting for `interrupt\n` after `signals ready\n`. CSH-054 owns reproducing
these with the CSH-033/040 transport fixtures; no shell defect is inferred
solely from these harness self-test failures.

## Remaining clause coverage

The exact passing cases and source anchors are in the linked clause map. The
following are unverified; do not infer that they are all implementation defects:

- EXEC-009/U-032: CHILD_MAX retention and permitted eviction, fg consumption of
  known IDs, selected trapped wait followed by a second wait.
- JOB-001: controlling-session-leader startup when a different group initially
  owns its terminal.
- JOB-002: background pipeline/compound group membership, permitted suspended
  compound membership, no replay of completed commands, SIGSTOP while the shell
  executes a builtin and subsequent CONT.
- JOB-003: notification timing while a foreground command runs, stop-signal
  variants, jobs output formats and completed/signal notification formatting.
- SIG-001/D-007: decide and test unmonitored TSTP/TTIN/TTOU actions; a caught
  no-op stop signal is not one of sh's permitted unmonitored actions. Test direct
  interactive QUIT/TSTP delivery and all inherited/overridden dispositions.
- SIG-002: replace delay-based wait scheduling with a deterministic blocked-wait
  handshake; test non-INT interruption, second wait and multiple-signal variants.
- SIG-003: reset caught actions across pipeline, background and general command
  substitution shapes; failed interactive exec restores traps.
- U-008: all 0–255 operands, applicable signal-derived operands, and omitted
  operand inside EXIT actions after intervening commands.
- U-015: exhaustive host condition listing/reinput including numeric host
  extensions, mixed invalid operands and output errors.
- U-026: isolated zero/negative group operands, all required symbolic names and
  `-l` conversions, multi-operand failures and permission errors. External host
  utility defects remain with CSH-052, including Debian procps status mapping.

## Acceptance criteria

- [x] Fix the TERM and lowercase kill defects with bounded failing-before and
  passing-after native and Docker assertions.
- [x] Resolve each clause above with exact cases or further explicitly owned
  tickets; retain UP/XSI and unspecified portions separately.
- [x] Diagnose the recorded cleanup/setup/signal harness failures under load,
  retaining bounded cleanup and exact terminal assertions.
- [x] Document the D-007 unmonitored stop policy and its process/terminal tests.
- [x] Update forward and reverse requirement links and platform evidence without
  promoting whole families based on partial tests.

## Validation

Integration note: hosted macOS sanitizer run 36259234620 exhausted the
180-second whole-suite wrapper while individual signal cases were passing.
The wrapper budget is now 600 seconds for the exhaustive suite; each case
retains its five-second deadline, exact assertions, and bounded cleanup.

Run `make test test-pty test-harness`, focused jobs/trap targets, Docker and
ASan/UBSan. Use the [evidence identity contract](../posix-evidence.md).
Capability skips must retain an owner and cannot stand in for passing behavior.

## Implementation and clause disposition

The implementation is on `fix/CSH-054-signal-contracts`; source/test commit
`943e987` fixes TERM, case-independent signal names (including host POLL), and
omitted exit status when ending a trap action. Interactive QUIT/TERM and the
D-007 unmonitored TSTP/TTIN/TTOU policy use SIG_IGN. Blocked fork preparation
preserves pending child signals and restores parent dispositions on success
and failure. The existing fault regression is extended to TERM/QUIT.

The [exact assertion/disposition map](../jobs-signals-evidence.md#csh-054)
resolves every item in this ticket's inventory through implemented assertions
or the explicitly scoped [CSH-057](CSH-057-job-lifecycle-boundaries.md) and
[CSH-058](CSH-058-signal-edge-evidence.md) follow-ups. Those tickets own the
remaining jobs lifecycle and signal edge conditions; this ticket does not
promote any complete requirement family to verified. UP/XSI and unspecified
portions remain separate. The native signal API and monitored/unmonitored PTY
cases establish the documented [D-007 policy](../traps-and-signals.md#interactive-dispositions-and-d-007).

## Validation record

[Retained logs, exact identities, commands, bounds and observations](../evidence/csh-054/README.md)
include failing-before native/Linux probes, concurrent native/Docker/ASan runs,
the controlled historical cleanup-budget regression, and all final results.
The initial sanitizer run's oversized enumeration timeouts remain failures;
final batching retains each value and timeout. CSH-057/058 do not waive those
historical observations or imply full conformance.
