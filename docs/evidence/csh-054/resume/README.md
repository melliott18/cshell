# CSH-054 background resume investigation, 2026-12-15

The [three outstanding observations](../../../tickets/CSH-054-signal-contract-gaps.md)
have a reproducible explanation on their respective source trees. A terminal
interrupt can end the foreground job after the shell prints its command but
before the shell asks the group to continue. When that request fails, the
old code can print an error and report the completed job a second time.
The existing [CSH-057 repair](../../csh-057-pty-fix/README.md) handles this
ordering. The original logs lack the differing bytes, so the precise cause
of each hosted occurrence remains unconfirmed.

## Individual decisions

Each row refers to a separate September 26 macOS 15 job. Its ordinary test
passed and its ASan/UBSan test failed on output alone. The original comparator
printed **1,000 bytes** from each side. We measured the decoded prefixes in
[the downloaded excerpts](hosted.json), correcting the earlier estimate of
1,024. The file also records SHA-256 hashes of the full downloaded job logs.

| Run and job | Source | Expected → captured | Disposition for this observation |
| --- | --- | --- | --- |
| [36220761709 / 108345457709](https://github.com/melliott18/cshell/actions/runs/36220761709/job/108345457709) | push `3a850d4` | 7,216 → 7,328 | Verified the earlier CSH-042 report against its own log. One interrupted continuation on this tree reproduces the extra 112 bytes with the same prefix and no status failure. |
| [36248784353 / 108422789637](https://github.com/melliott18/cshell/actions/runs/36248784353/job/108422789637) | push `1cb4964` | 7,216 → 7,328 | Independently reproduced the single-cycle signature on this checkout. The invocation suite is separate from the failing job-control case. |
| [36249343939 / 108424325911](https://github.com/melliott18/cshell/actions/runs/36249343939/job/108424325911) | PR checkout `ccbd1b0` | 7,216 → 7,440 | Two interrupted continuations reproduce the extra 224 bytes. The checkout and head `e94af3f` share tree `43a976bc74f2b6e5c2ca4053129b9ebf32356240`. The replay uses that head. The passing duplicate run does not resolve this observation. |

For each row, accept the controlled reproduction and current regression as
the disposition of this specific report. Retain all three as historical
failures with uncertain original attribution. The decision relies on the
observed output lengths, equal prefixes, absence of a status mismatch, matching
source and the controlled change in behavior. It does not extend the separate
[H07 disposition](../../../defect-dispositions.md#h07) or presume the older
runs failed on the final cycle. A final-cycle error can change the shell's
exit status, unlike the earlier-cycle reproductions here.

## Controlled comparison

From the repository root on macOS with the recorded Git history available:

```sh
python3 docs/evidence/csh-054/resume/replay.py
make -j4 test-jobs-pty
```

[The replay](replay.py) builds private archives with Apple clang, ASan and
UBSan. Each temporary checkout has the same absolute path length as the
runner so that command labels occupy the same number of bytes. The diagnostic
inserts a wait between display and continuation on cycle 16, then in a fresh
process on cycles 16 and 24. The original PTY fixture sends Ctrl-C.
`waitid(WEXITED | WNOWAIT)` confirms actual SIGINT death without consuming the
status. The original continuation code then runs. Neither the kernel result
nor the shell's output is injected. The observer captures the differences
without modifying the strict verdict. The driver rejects unexpected failures,
byte counts, prefix differences, extra lines or statuses.

On macOS 14.8.7 arm64, Apple clang 15 and Python 3.12.2, all three historical
trees failed both schedules as predicted. Each affected cycle added
`cshell: fg: cannot foreground job` and a numbered `Done(130)` notification.
Subsequent cycles completed and the final status was 130. The integrated
`09796b0` tree passed both schedules with exactly 7,280 bytes and status 130.
The modern fixture includes a space before the marker on each of 64
stopped/running lines. Each tree used its own exact expected transcript.
See [the eight strict results](replay.log). The unmodified current build
also passed all 30 job PTY cases and the terminal fault fixture, including
the regression that preserves failures for a live stopped child.

The current shell checks owned child state after a failed continuation and
preserves the error for a live job. Keep the public 32-cycle regression and
the synchronized fault cases. Reopen [#90](https://github.com/melliott18/cshell/issues/90)
if the current implementation produces extra output, loses a status or fails
terminal restoration, or if recovered original output contradicts a row.
Retain the exact checkout, helper path, first differing cycle, full bounded
output, status and foreground checks for any recurrence.
