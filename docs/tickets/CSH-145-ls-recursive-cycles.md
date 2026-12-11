# CSH-145: Qualify ls recursive directory cycles and continuation

- Status: done
- Type: test
- Kind: implementation
- Parent: None
- Depends on: CSH-144
- Branch: `test/CSH-145-ls-recursive-cycles`
- Issue: [#307](https://github.com/melliott18/cshell/issues/307)

## Integration — 2026-12-11

Integrated into `main` in [PR #308](https://github.com/melliott18/cshell/pull/308).
CSH-144 and the implementation prerequisites are integrated. The bounded
recursive-cycle qualification is accepted with its retained native and
unprivileged Linux evidence.

All 21 residual utility contracts and four U-040 conditions remain open under
[CSH-142](CSH-142-ls-link-limits.md). Closure accepts only this ticket’s bounded
scope; it does not claim complete POSIX qualification. Earlier implementation
and blocker statements below describe the retained pre-integration history.

## Goal

Continue filesystem qualification after CSH-144 with bounded recursive directory-cycle detection and continuation witnesses for ls.

## Scope

The [Issue 8 ls specification](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/ls.html) permits recovery or termination after an ancestor-cycle diagnostic. Continued traversal and exact diagnostic bytes qualify the selected GNU provider policy. Section order is unspecified; exact section membership and sorted entries remain mandatory.

Add private self/ancestor directory-link graphs, independently measured directory identities, physical/-H/-L and last-option handling, exact section contents, diagnostics and exit status, preservation and cleanup in direct execution and all shell input modes. Preserve historical CSH-142/143/144 evidence. Keep all unqualified utility contracts and U-040 conditions explicitly open; prerequisite integration remains separate.

## Acceptance criteria

- [x] Independent pre-exec identity probes establish cycles and distinct noncyclic aliases; recursive output terminates and continues to sibling directories and later operands.
- [x] Strict output, status, diagnostic, preservation and cleanup assertions cover the bounded matrix without retries or failure allowances.
- [x] Regression controls reject incomplete traversal, duplicate sections, wrong metadata/diagnostics and mutations, and verify failure/timeout cleanup.
- [x] Run native and unprivileged Linux focused, predecessor, harness and ownership checks; retain evidence and update clause/residual accounting.
- [x] Pass make test-tickets and python3 tools/tickets.py check --live before publishing.

## Validation

Run the new focused target, predecessor recursive/cyclic targets, filesystem harness, ownership and ticket checks. Retain commands, source/provider identities and reports under docs/evidence/csh-145. Distinguish bounded success from complete utility contracts and unresolved integration gates.

## Implementation notes/evidence

Added 120 cases / 480 assertions for bounded recursive directory cycles, hidden
selection, harmless aliases, link-following precedence, rendering and selected
GNU continuation. Six regression tests cover independent identities, strict
output/diagnostics, mutation rejection and failure/timeout cleanup. The focused
Make target, complete suite, section ledger and residual ledger include the new
cases. Runtime and provider implementations are unchanged.

Native macOS and unprivileged Ubuntu arm64 each pass 480 new assertions, 192
recursive and 720 cyclic predecessor assertions, 313 filesystem harness tests
and 13 ownership tests. Native stock retains 192 diagnostic-policy failures;
Linux stock passes 480 assertions. All 24 ticket tests, the live 145-reservation
identity check, 15 predecessor safeguards and six evidence negative controls pass.
The evidence verifier checks source/provider identity, exact case and stock-failure
sets, preservation and all 250 historical CSH-142/143/144 artifacts.

See [scope, reproduction, all attempts and cleanup](../evidence/csh-145/README.md).
The task VM was deleted after collection. Shared Docker's read-only storage was
not modified. No fresh full filesystem-profile qualification is claimed.
CSH-139 through CSH-144 integration remains open; all 21 utility residuals and
four U-040 conditions retain CSH-142 ownership. This ticket remains in review
until integrated.

## Integration validation — 2026-12-11

PRs #297, #298, #300, #302, #304, #306 and #308 were merged in dependency order
with merge commits. Each resulting tree matches its original PR head; no
implementation changes were introduced while integrating the stack. All 24
ticket tests and live identity checks passed across all seven branch snapshots
and the lifecycle update, with 145 shared reservations. The two historical
shared-branch warnings for CSH-044/045 remain unchanged.

The merge assessment preserves unsuccessful hosted attempts and uses passing
coverage on the same head commits:

- CSH-141: the PR-triggered Docker run failed an inherited process-cleanup
  assertion. The [push-triggered Docker job](https://github.com/melliott18/cshell/actions/runs/47716001722/job/146292266602)
  passed on `d7285cbed27d5feb0cf703751258497b6fcd852a`.
- CSH-144: the macOS repaired-text job completed its audit but timed out in
  the subsequent runtime FIFO case. The [full macOS job](https://github.com/melliott18/cshell/actions/runs/48350042644/job/148468022085)
  passed on `aee77b98a2ed634ac24b1be41958c1d9418c2646`, including that exact
  FIFO case and the complete runtime regression with selected providers.
- CSH-145: the dedicated macOS terminal job reached its 15-minute workflow
  limit. The [full macOS job](https://github.com/melliott18/cshell/actions/runs/48615738538/job/149399990496)
  passed on `b8cd376d70c95282689c854ed5d123673221784c`: terminal residuals
  (685 assertions), effects (90), profile (665), and the harness passed in
  normal and ASan/UBSan configurations.

The unsuccessful jobs were separately retried; those reruns and new post-merge
runs were still in progress at integration and are not claimed as passing here.
No required branch rule was bypassed, and no test, timeout or expectation was
changed. Hosted success remains bounded to the recorded configurations.
