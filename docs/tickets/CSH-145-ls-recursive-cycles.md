# CSH-145: Qualify ls recursive directory cycles and continuation

- Status: review
- Type: test
- Kind: implementation
- Parent: None
- Depends on: CSH-144
- Branch: `test/CSH-145-ls-recursive-cycles`
- Issue: [#307](https://github.com/melliott18/cshell/issues/307)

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
