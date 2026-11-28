# CSH-136: Repair shared CI blockers and verify stacked ticket integration

- Status: done
- Type: fix
- Kind: implementation
- Parent: None
- Depends on: None
- Branch: `fix/CSH-136-shared-ci`
- Issue: [#284](https://github.com/melliott18/cshell/issues/284)

## Goal

Repair shared macOS permission-oracle and Linux harness/CI failures blocking the open PR stack, preserving strict behavior and cleanup assertions. Integrate only validated ready changes and synchronize completed ticket records.

## Acceptance criteria

- [x] Diagnose shared failures from retained CI logs and add targeted regression coverage for demonstrated causes.
- [x] Validate corrected native and Linux CI paths without weakening assertions or masking failures.
- [x] Merge ready PRs in dependency order and record acceptance boundaries; leave unresolved work open.
- [x] Synchronize completed Markdown and GitHub ticket statuses.

## Validation

Focused harness tests, ticket tests and live identity checks; hosted native macOS/Linux and Docker CI on corrected source. Preserve prior failures separately from new results.

## Repair implementation

Darwin selects pinned GNU coreutils 9.7 `id` to preserve the strict process-group oracle; stock Apple account-membership output remains failing evidence. Docker separates unprivileged filesystem qualification from root-only credential probes. Service harness tests isolate package discovery from injected failures. The Docker job budgets all stages at 90 minutes without changing case limits.

Original job logs and subsequent validation are retained in [CSH-136 evidence](../evidence/csh-136/README.md).

The fresh integration run also exposed Linux sanitizer option discovery under
unequal credentials and the previously owned CSH-054 Darwin exit-operand batch
deadline. Linux ASan-only defaults preserve the intended fatal ASan/UBSan policy
when `/proc/self/environ` is unreadable; controlled and complete Docker
sanitizer jobs pass. Signal fixtures now give each exact operand/mode witness
its own existing five-second bound, preserving the 600-second suite wrapper.
The Darwin text observer also waits for the selected executable before sampling
across exec, retaining strict write, signal, output and cleanup checks. Completed
macOS runtime/profile components and the fresh complete sanitizer text/language
tail supply the recorded acceptance; the earlier budget-cancelled job remains
cancelled. See the [combined acceptance record](acceptance-review-2026-11-28.md)
for exact source identities, before/after evidence and the ten residual owners.

## Integrated result: 2026-11-28

[PR #287](https://github.com/melliott18/cshell/pull/287) merges all 20 original
implementation heads and shared repairs at `58207c1d4f0ba486ca1779abfc94f30ec5fd6a95`.
CSH-115–134 and CSH-136 are complete. The acceptance documentation synchronizes
the Markdown and GitHub issue bodies/statuses; CSH-054 and nine other residual
tickets remain open. Ticket tests and live identity checks pass.
