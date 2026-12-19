# CSH-148: Wait for parent-graph timeout provider cleanup

- Status: review
- Type: test
- Kind: implementation
- Parent: None
- Depends on: None
- Branch: `test/CSH-148-parent-graph-cleanup`
- Issue: [#315](https://github.com/melliott18/cshell/issues/315)

## Goal

Eliminate the intermittent Linux process-cleanup assertion seen in #312 while still failing if the timed-out provider does not disappear.

## Scope

Limit the change to the filesystem test harness. Preserve the provider timeout, process-group cleanup and restrictive-tree assertions.

## Acceptance criteria

- [x] Allow a bounded wait for the recorded provider PID to disappear in direct, string, file and stdin modes.
- [x] Fail if the PID remains observable at the deadline or probing it raises an unexpected error.
- [x] Exercise delayed cleanup and the failure path, and retain the real timeout test in all four modes.

## Validation

All eight focused tests passed on macOS and in the unprivileged Linux CI
container, including the real four-mode timeout fixture, delayed disappearance,
a persistently visible PID and a permission error.

```sh
python3 tests/test_host_filesystem.py -k parent_graph -k provider_reaping -k creation_timeout
make test-tickets
python3 tools/tickets.py check --live
```

Hosted checks are tracked on the implementation PR.

## Implementation notes/evidence

The native Linux push job for #312 saw the immediate assertion fail in string, file and stdin modes on separate attempts.

A controlled Linux child subreaper delayed collection by 100 ms after the first
successful PID probe, following the [CSH-105 experiment](../evidence/csh-105/check-delayed-reaper.py)
with the parent-graph test selected. Before the fix all three shell modes
failed the immediate check. The same experiment passed after the fix, including
providers observed as zombies and then collected with SIGKILL status.

The parent-graph and creation tests now share the creation test's two-second
monotonic bound. Only a missing PID passes. The one-second command deadline,
process-group termination, directory restoration and fixture checks are unchanged.
