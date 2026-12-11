# CSH-144: Resolve intermittent link-resolution validation failures

- Status: done
- Type: test
- Kind: implementation
- Parent: None
- Depends on: CSH-143
- Branch: `test/CSH-144-link-boundary-validation`
- Issue: [#305](https://github.com/melliott18/cshell/issues/305)

## Integration — 2026-12-11

Integrated into `main` in [PR #306](https://github.com/melliott18/cshell/pull/306).
CSH-143 and the implementation prerequisites are integrated. The independent
trigger diagnosis, isolated validation procedure and strict native/Linux
qualification satisfy this bounded validation ticket.

All 21 residual utility contracts and four U-040 conditions remain open under
[CSH-142](CSH-142-ls-link-limits.md). Closure accepts only this ticket’s bounded
scope; it does not claim complete POSIX qualification. Earlier implementation
and blocker statements below describe the retained pre-integration history.

## Goal

Resolve the remaining CSH-143 link-resolution boundary blocker with independently justified fixture or environment changes and strict replacement validation.

## Scope

Investigate the reproduced Linux boundary instability without cshell or ls. Repair demonstrated validation defects, preserve CSH-142/143 failed evidence, and retain unchanged provider expectations, cleanup requirements and residual ownership. CSH-142 continues to own all 21 utility residuals and four U-040 conditions. Prerequisite integration is a separate acceptance gate.

## Acceptance criteria

- [x] Establish the cause or precise triggering mechanism with an independent reproducer and retained evidence.
- [x] Implement a justified correction without oracle retries, failure allowances or weaker output/status/preservation assertions.
- [x] Add regression coverage and complete native and unprivileged Linux focused, predecessor, full selected profile, harness, ownership and strict stock validation with source/provider provenance.
- [x] Preserve historical failures and document remaining prerequisite integration gates.
- [x] Pass make test-tickets and python3 tools/tickets.py check --live.

## Validation

Retain standalone boundary diagnostics, focused regressions, complete filesystem qualification reports and evidence-verifier results under docs/evidence/csh-144. Compare predecessor expectations, provider identities, stock failure identities and all residuals. Run ticket tests and the live identity check before publishing.


## Implementation progress

The controlled independent experiment establishes unrelated mount activity as a
sufficient trigger for intermittent ELOOP on finite chains. A separate kernel
and strict opening/closing stability probes provide a validation environment
correction; no kernel patch or provider/oracle expectation change is applied.
See [diagnosis, reproduction and retained attempts](../evidence/csh-144/README.md).

Fresh native and isolated Linux qualification passes the original strict evidence
verifier: 21,651 / 21,723 selected assertions, 168 / 184 provider assertions,
720 assertions in each of the focused and two predecessor targets, 307 harness
tests and 13 ownership tests on each platform. Linux passes both 10,000-chain
stability checks. Expected stock failure identities remain 3,453 / 16 on native
and 1,154 / eight on Linux. Historical evidence and source/provider identities
verify without allowances or recovery substitutions.

Fifteen driver/evidence safeguards pass on both platforms. Ticket tests and the
live check pass with 144 reservations. Draft
[PR #306](https://github.com/melliott18/cshell/pull/306) is stacked on CSH-143.
The implementation is ready for review; integration of CSH-139 through CSH-144
remains open. All residual contracts remain with CSH-142.
