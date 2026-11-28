# CSH-136 shared CI repair and integration evidence

Original failures remain retained, including complete GitHub job output:

- `pr245-native.log.gz`: run 42504985060, job 128805568939, four `id/groups` failures. The invoking process has 16 supplementary groups while Apple id reports 17 directory memberships.
- `pr273-native.log.gz`: run 45049112240, job 137290080585, the same group-contract mismatch.
- `pr273-docker.log.gz`: run 45049112240, job 137290080637, the full filesystem harness is incorrectly invoked as root during controlled identity qualification (543 failures and 83 errors).
- `pr273-services.log.gz`: run 45049112240, job 137290080672, host package discovery times out before the intended simulated interruption.

The fixes preserve strict expected output, credential and cleanup checks. New validation and integration acceptance will be recorded separately from these historical failures.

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
all 768 unique mode/operand witnesses and strict expectations. Fresh ordinary
signal and complete macOS sanitizer validation is required before acceptance.
