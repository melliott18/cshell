# CSH-143: Complete CSH-142 Linux validation and retain acceptance blockers

- Status: done
- Type: test
- Kind: implementation
- Parent: None
- Depends on: CSH-142
- Branch: `test/CSH-143-validation-completion`
- Issue: [#303](https://github.com/melliott18/cshell/issues/303)

## Integration — 2026-12-11

Integrated into `main` in [PR #304](https://github.com/melliott18/cshell/pull/304).
The CSH-139 through CSH-142 implementation stack is integrated. CSH-144 resolves the bounded validation blocker with independent triggering evidence and fresh strict qualification. This completes the validation follow-up without closing the residual contracts owned by CSH-142.

All 21 residual utility contracts and four U-040 conditions remain open under
[CSH-142](CSH-142-ls-link-limits.md). Closure accepts only this ticket’s bounded
scope; it does not claim complete POSIX qualification. Earlier implementation
and blocker statements below describe the retained pre-integration history.

## Goal

Finish the outstanding CSH-142 validation before adding further filesystem coverage. Preserve all original failed attempts and residual contracts.

## Scope

Run the unchanged CSH-142 validation on unprivileged Linux, inspect hosted checks, and repair demonstrated validation defects if needed. Record exact source/provider provenance, native evidence, cleanup and prerequisite integration status. Do not relabel historical failures or claim complete POSIX qualification.

## Acceptance criteria

- [x] Execute and retain unprivileged Linux focused, predecessor, full selected filesystem, harness, ownership and strict stock audit evidence, including failures.
- [x] Resolve the reproduced link-resolution instability before Linux qualification acceptance (bounded qualification completed in CSH-144).
- [x] Verify source/provider provenance, unchanged predecessor expectations and failure identities, all residual environments/reasons, and cleanup.
- [x] Reconcile CSH-142 acceptance gates with actual prerequisite integration and validation outcomes; retain open implementation ownership and all historical evidence.
- [x] Run ticket tests and the live ticket identity check.

## Validation

Use docs/evidence/csh-142/validate.py and linux.sh with separately retained CSH-143 output; run the evidence verifier, make test-tickets and python3 tools/tickets.py check --live. Record all unsuccessful attempts and distinguish local Linux from hosted CI.


## Historical implementation and blocker

The unchanged CSH-142 implementation is validated on local unprivileged Linux.
All 720 new assertions, both 720-assertion predecessor targets, 184 provider
assertions and 13 ownership tests pass. The complete profile records 21,722
passes and one chain-depth-29 recheck failure. The original 307-test harness
has one depth-31 boundary failure; its full unchanged replay passes all 307.
A standalone diagnostic reproduces 32 failure records from inconsistent stat results across 10,000
chains without executing cshell or ls. The cause is unconfirmed and remains
owned here; no retry, allowance or relaxed assertion was added to qualification.

Source/provider provenance, preserved predecessor expectations and all 1,154 /
eight stock failure identities verify. The evidence auditor deliberately exits
1 and records qualification as blocked. Five evidence-routing/failed-qualification regressions and
24 ticket tests pass; live identity validation sees 143 reservations.

See [complete evidence, diagnostics and reproduction](../evidence/csh-143/README.md).
CSH-141 and CSH-142 remain unmerged. This ticket owns validation and the new
boundary observation; all 21 utility residual contracts/four retained conditions
remain with CSH-142. No full-contract successor transfer or closure is claimed.

## CSH-144 follow-up

[CSH-144](CSH-144-link-boundary-validation.md) establishes unrelated mount activity
as a sufficient trigger using an independent controlled reproducer. A disposable
kernel with scheduled maintenance stopped passes the unchanged strict suite and
both 10,000-chain stability checks: 21,723 selected assertions and the original
307-test harness pass without retries or allowances. The original failed records
above remain byte-preserved; they are not relabeled as passing. Fresh native
qualification also passes. See [CSH-144 evidence](../evidence/csh-144/README.md).

The validation blocker is resolved for the bounded qualification. This ticket
remains blocked on integration of the CSH-139 through CSH-142 implementation
stack, followed by CSH-143/144. Residual contract ownership remains CSH-142.
