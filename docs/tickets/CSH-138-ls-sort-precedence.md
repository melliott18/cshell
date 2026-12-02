# CSH-138: Qualify ls size and time sorting option precedence

- Status: done
- Type: test
- Kind: implementation
- Parent: None
- Depends on: CSH-137
- Branch: `test/CSH-138-ls-sort-precedence`
- Issue: [#292](https://github.com/melliott18/cshell/issues/292)

## Closure and residual handoff — 2026-12-02

Accepted for the documented bounded scope and integrated through
[PR #293](https://github.com/melliott18/cshell/pull/293) at `35fe3e3`.
[CSH-139](CSH-139-filesystem-environment-residuals.md) ([#294](https://github.com/melliott18/cshell/issues/294))
now owns all 21 remaining utility contracts and all four retained U-040
conditions, including work left by both CSH-137 and CSH-138. Every existing
per-utility environment, reason, assertion and strict stock failure is retained.
This explicit handoff supersedes earlier statements below assigning residuals
to CSH-137. Closure does not establish full filesystem qualification;
U-034/U-040 remain partial and vendor implementation ownership is unchanged.

## Goal

Qualify the next bounded portion of CSH-137's remaining ls sorting switches: last-option precedence between -S and -t on private symbolic links and regular referents. CSH-137 is integrated through PR #291 at 9539c95.

## Scope

Add 144 cases / 576 assertions crossing -S -t, -t -S, -S -t -S and -t -S -t; directory entries and reverse-authored operands; physical/-H/-L selection; short/named/numeric long listings; and reversal. Author conflicting size and modification-time orders and equal-key C-name ties. Require measured link/referent metadata, exact old UTC dates, 1024-byte directory totals, unchanged objects and cleanup. Use the retained POSIX Issue 8 ls OPTIONS mutually-exclusive-set rule and -S/-t/-r/-H/-L plus STDOUT.

Other sorting interactions (including -u/-c with -S), dangling/cyclic links, arbitrary graphs, timestamp resolutions/boundaries, non-C collation, terminal formatting and resource failures remain unqualified. All other CSH-137 residuals and their per-utility environments now belong to CSH-139; this ticket owns only this bounded matrix. Vendor implementation ownership is unchanged.

## Acceptance criteria

- [x] All 144 cases have clause-derived expected ordering independent of provider output, with size/time orders demonstrably distinct.
- [x] Execute direct and all three shell modes with exact output/status, zero selected allowances, provider provenance, preservation and cleanup.
- [x] Add harness regressions for incorrect precedence/fields/order, failed setup/exec and timeout cleanup; preserve every predecessor case and stock failure.
- [x] Retain native macOS and unprivileged Docker/Linux selected and stock evidence; document setup failures and unavailable stages honestly.
- [x] Update the section map, residual ledger, build/test entry points and documentation without broadening qualification or rewriting historical evidence.

## Validation

Run focused and predecessor ls targets, filesystem and ownership harnesses, the complete selected filesystem profile and separate stock full/provider audits on native macOS and unprivileged Docker/Linux. Retain commands, exact source/provider identities, outputs/status, effects and cleanup; compare all predecessor expectations and stock failure identities. Run make test-tickets and python3 tools/tickets.py check --live before publication. No new shell or vendor C change is planned.

## Implementation and validation — 2026-12-01

Implemented in the separate managed worktree on
`test/CSH-138-ls-sort-precedence`, based on integrated CSH-137 (`9539c95`).
The shared registry binds CSH-138 to issue #292; the allocation snapshot and
index are updated. Existing time-link and nanosecond-link rows are unchanged.

[Retained evidence](../evidence/csh-138/README.md) records all commands, exact
source/provider identities, statuses, output, preservation and cleanup.
All 57 selected targets pass on native macOS and unprivileged Docker/Linux.
Full filesystem profiles pass 17,187/17,259 assertions; the new focused matrix
passes all 576 on each platform. Filesystem and ownership harnesses pass
283/13 tests on both. The 24 ticket tests and offline/live identity checks pass.

The evidence verifier preserves every predecessor expectation and stock failure
identity. Stock full/provider audits retain 1,309/16 native and 578/eight Linux
failures, with exactly 96 new Apple -H sorting failures and no selected allowances.
All cases require cleanup; no validation retry was introduced. No C source or
provider-source change, sanitizer result, or hosted CI result is claimed.

This ticket is integrated through PR #293. Other contracts and their
per-utility environment/reason now belong to CSH-139; U-034/U-040 remain partial.
