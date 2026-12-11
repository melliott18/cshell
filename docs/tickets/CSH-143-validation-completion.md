# CSH-143: Complete CSH-142 Linux validation and retain acceptance blockers

- Status: blocked
- Type: test
- Kind: implementation
- Parent: None
- Depends on: CSH-142
- Branch: `test/CSH-143-validation-completion`
- Issue: [#303](https://github.com/melliott18/cshell/issues/303)

## Goal

Finish the outstanding CSH-142 validation before adding further filesystem coverage. Preserve all original failed attempts and residual contracts.

## Scope

Run the unchanged CSH-142 validation on unprivileged Linux, inspect hosted checks, and repair demonstrated validation defects if needed. Record exact source/provider provenance, native evidence, cleanup and prerequisite integration status. Do not relabel historical failures or claim complete POSIX qualification.

## Acceptance criteria

- [x] Execute and retain unprivileged Linux focused, predecessor, full selected filesystem, harness, ownership and strict stock audit evidence, including failures.
- [ ] Resolve the reproduced link-resolution instability before Linux qualification acceptance.
- [x] Verify source/provider provenance, unchanged predecessor expectations and failure identities, all residual environments/reasons, and cleanup.
- [x] Reconcile CSH-142 acceptance gates with actual prerequisite integration and validation outcomes; retain open implementation ownership and all historical evidence.
- [x] Run ticket tests and the live ticket identity check.

## Validation

Use docs/evidence/csh-142/validate.py and linux.sh with separately retained CSH-143 output; run the evidence verifier, make test-tickets and python3 tools/tickets.py check --live. Record all unsuccessful attempts and distinguish local Linux from hosted CI.


## Implementation and blocker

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
