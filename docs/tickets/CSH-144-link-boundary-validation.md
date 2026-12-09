# CSH-144: Resolve intermittent link-resolution validation failures

- Status: in-progress
- Type: test
- Kind: implementation
- Parent: None
- Depends on: CSH-143
- Branch: `test/CSH-144-link-boundary-validation`
- Issue: [#305](https://github.com/melliott18/cshell/issues/305)

## Goal

Resolve the remaining CSH-143 link-resolution boundary blocker with independently justified fixture or environment changes and strict replacement validation.

## Scope

Investigate the reproduced Linux boundary instability without cshell or ls. Repair demonstrated validation defects, preserve CSH-142/143 failed evidence, and retain unchanged provider expectations, cleanup requirements and residual ownership. CSH-142 continues to own all 21 utility residuals and four U-040 conditions. Prerequisite integration is a separate acceptance gate.

## Acceptance criteria

- [ ] Establish the cause or precise triggering mechanism with an independent reproducer and retained evidence.
- [ ] Implement a justified correction without oracle retries, failure allowances or weaker output/status/preservation assertions.
- [ ] Add regression coverage and complete native and unprivileged Linux focused, predecessor, full selected profile, harness, ownership and strict stock validation with source/provider provenance.
- [ ] Preserve historical failures and document remaining prerequisite integration gates.
- [ ] Pass make test-tickets and python3 tools/tickets.py check --live.

## Validation

Retain standalone boundary diagnostics, focused regressions, complete filesystem qualification reports and evidence-verifier results under docs/evidence/csh-144. Compare predecessor expectations, provider identities, stock failure identities and all residuals. Run ticket tests and the live identity check before publishing.

