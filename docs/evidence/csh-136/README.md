# CSH-136 shared CI repair and integration evidence

Original failures remain retained, including complete GitHub job output:

- `pr245-native.log.gz`: run 42504985060, job 128805568939, four `id/groups` failures. The invoking process has 16 supplementary groups while Apple id reports 17 directory memberships.
- `pr273-native.log.gz`: run 45049112240, job 137290080585, the same group-contract mismatch.
- `pr273-docker.log.gz`: run 45049112240, job 137290080637, the full filesystem harness is incorrectly invoked as root during controlled identity qualification (543 failures and 83 errors).
- `pr273-services.log.gz`: run 45049112240, job 137290080672, host package discovery times out before the intended simulated interruption.

The fixes preserve strict expected output, credential and cleanup checks. New validation and integration acceptance are recorded separately from these historical failures.

## Fresh combined native validation

Combined source `73c284a37f0d39c873c3aacb670a83f236a01ae5` includes the complete filesystem stack, CSH-129 ed capture fix and CSH-136 CI repairs. `combined-source.json` identifies changed source/build inputs, and each JSON report retains the full source identity. The native provider manifest records selected executable and source hashes.

`PATH="$PWD/build/prerequisites:$PATH" make test-host-profile test-host-languages` exits 0: 16,179 filesystem assertions, 1,162 general host assertions, 1,089 language assertions, 980 permission assertions, all zero failures; 268 filesystem and 13 ownership harness tests pass. The language regression suite and all three public/direct SIGINT witnesses also pass. Cleanup is checked in the retained records. Existing unavailable text-capacity partitions remain explicitly unavailable.

The initial local permission-harness attempt retained one control failure and one timeout error. These are preserved in `native-permissions-tests.log.gz`; the later complete native profile passes the same permission harness and all public permission cases. No historical failure is relabeled passing.

The unchanged CSH-134 evidence verifier was independently rerun at original revision `e22f8c832c68952c9edd59ccaedfac7b5f88b292` and passed both platform manifests, predecessor expectations and stock failure identities. Running it against changed integration inputs is not a valid historical source-identity check.

## Hosted Linux sanitizer completion

[Run 46176357225](https://github.com/melliott18/cshell/actions/runs/46176357225)
passes both Docker sanitizer jobs at `dbde84dfab274224e1762b5f1eb7fbccd878e784`.
The controlled stage records 2,281 utility and 1,072 permission assertions,
all passing. The full unprivileged stage records 3,950 runtime cases,
16,251 filesystem assertions, 1,162 general host assertions, 988 permission
assertions and 1,089 language assertions, all passing; all 268 filesystem
harness tests also pass. The existing two unavailable text partitions remain
explicitly unavailable. Container exit status is zero and owned-container
removal succeeds. Complete logs and JSON reports are retained as
`hosted-docker-*-sanitizer.log.gz`, `hosted-full-*.json.gz` and
`hosted-*-controlled-sanitizer.json.gz`.

These results repair the retained Linux controlled-credential sanitizer failure;
the original failure remains in `hosted-docker-controlled-sanitizer-failure.log.gz`.

## Recurrent Darwin exit-operand batch deadline

The complete macOS job 141057473259 in run 46170463319 passes its ordinary
runtime, terminal, host-profile and harness stages, including the repaired
process-group oracle. Its sanitizer signal suite retains 348 passing cases and
13 exit-operand batch timeouts in
`hosted-macos-sanitizer-batch-failure.log.gz`. Every timed-out batch has a correct
prefix through 13–15 of its 16 operands and recent output within 0.377 seconds
of the five-second deadline; there is no associated sanitizer diagnostic.
This is the failure family already owned by CSH-054, not evidence of a shell
exit-status defect.

Each of the 256 exit operands is now an independent fixture in string, file and
stdin modes. The scripts still assert the exact observed child status, empty
stderr and successful outer status. The normal five-second case deadline and
600-second suite wrapper remain unchanged. A generator regression requires
all 768 unique mode/operand witnesses and strict expectations. The
[controlled budget evidence](signal-budget/README.md) keeps local passing
before/after measurements separate from the injected-delay model.

## Completed macOS sanitizer components

[Run 46179334307](https://github.com/melliott18/cshell/actions/runs/46179334307)
at `7a93bb390d379047d80a4e0d1a1c23698a28f48d` completes 3,950 runtime cases,
1,081 signal cases, 30 jobs PTY and 33 runtime PTY cases, 980 permission
assertions, 1,162 selected-host assertions, 16,179 filesystem assertions,
485 catalog assertions, 794 formatted-output assertions and 268 filesystem
harness checks, all passing. Every operand 0–255 passes exactly once in each
of the three input modes, in both ordinary and sanitizer builds. The sanitizer
signal suite takes 256.8 seconds within its unchanged 600-second wrapper.

The job reaches its original 120-minute budget during the subsequent text
suite, after 332 passing text records; language qualification has not started.
The whole job is cancelled, not passing. There are no actual test or sanitizer
failures. `hosted-macos-sanitizer-budget.log.gz` retains the complete log;
`hosted-macos-sanitizer-*.json.gz` retain the completed reports and provider
manifest. `hosted-macos-sanitizer-summary.json` records the independent audit:
all 483 tracked source hashes match the exact revision, and the other two
recorded inputs are generated provider headers.

The independent full-profile backup, run 46186796598, is cancelled as
superseded once the completed filesystem result is available. The unfinished
text/language tail is first replayed in
[run 46190186052](https://github.com/melliott18/cshell/actions/runs/46190186052)
at `92c339fa2267cf908d9626efcb67ba981b267d81`, whose runtime, tests and providers
are unchanged from `7a93bb3`. That replay fails three exec write-observer
cases: 863 text passes, three failures and two existing unavailable cases;
languages are not reached. Its complete log, text report and provider manifest
remain retained under `hosted-macos-tail-before*`.

The [observer repair and controlled reproduction](text-observer/README.md)
identify a sampler attachment race across `cshell`'s exec. A bounded selected
executable rendezvous fixes the observation without changing the required
blocked-write proof, five-second deadline, exact signal/output or cleanup.
The same local ASan binary now passes all 866 text assertions and all six
write-termination cases. Focused Linux harness and direct/exec boundaries pass.

Final qualification head `b5ac1ce7f2a7797f05d3d01c92f4650c32e29814` adds only
the text observer repair, its call-site argument, regression tests and workflow
invocation to `92c339f`. Runtime and selected provider sources remain unchanged.
The fresh hosted tail is [run 46191536300](https://github.com/melliott18/cshell/actions/runs/46191536300).
PASS: 866 text assertions, zero failures and two existing unavailable ENOSPC cases; all 1,089 sanitizer language assertions pass. All 21 text and 13 language harness tests pass. All six direct/exec blocked-write witnesses retain exact SIGTERM, empty streams, selected image and cleanup. All 483 tracked source hashes match this head; two generated provider headers are recorded separately. Text and language source/binary identities match, with all 866 text and 1,089 language fixtures removed.
Complete log, text/language reports, provider manifest and independent audit
are retained under `hosted-macos-tail-after*`.

Dedicated full/profile jobs now have 180 minutes, and the combined
ordinary/sanitizer native job has 240 minutes. Individual case and suite
deadlines remain unchanged.

The [separate historical transcript review](signal-budget/historical-transcript-review.md)
keeps CSH-054 open for older background-resume mismatches without a matching
repair or disposition. The exit-operand repair does not close those reports.
