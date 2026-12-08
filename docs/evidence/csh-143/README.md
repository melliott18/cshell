# CSH-143: complete CSH-142 validation

This follow-up prioritizes the unfinished CSH-142 validation. It adds no new
filesystem cases or provider changes. The tested implementation is CSH-142
commit `6be4c99189b84f90fccbdf41db2dd0411c72ae51`; all source, provider, oracle,
deadline and allowance checks remain enforced by the CSH-142 verifier.

## Evidence separation

The original [CSH-142 evidence](../csh-142/README.md) remains intact, including
the Docker read-only-filesystem launch failure, native harness repair and
native clock-step failure with its separate successful replay. Docker was
stopped at the start of this follow-up. Starting the installed Docker Desktop
application restored access; no running daemon or application was restarted,
and no Docker reset, prune or data deletion was used.

The Linux completion reuses CSH-142's driver and pinned predecessor image,
with current read-only source mounts, UID/GID 10001 and separate 512 MiB tmpfs
mounts for fixtures and reports. Its new records live here. The original
native evidence is read from CSH-142 rather than copied or relabeled.

The verifier now accepts explicit per-platform evidence directories and an
output summary path. Its default CLI acceptance checks are unchanged. An explicit audit-only input
identifies the retained Linux profile failure; it never relabels that failure,
and the CSH-143 wrapper always exits 1 while this blocker remains.
Five regression checks cover failure-status enforcement and require successful alternate-directory verification,
rejection of a failed command in that directory, and rejection of missing
evidence rather than fallback to the historical passing record. Historical
summary bytes must remain unchanged.

## Linux boundary observation

The first Linux harness ran all 307 tests and failed one subtest:
`test_ls_link_limits_matrix_and_independent_oracle`, case
`ls/link-limits-operands-physical-l-F-1`. Its preservation check reported
`resolution chain boundary changed: 031`. The initial traceback does not
retain both stat outcomes or the initially measured boundary, so it cannot
establish whether setup or rechecking returned the unexpected ELOOP.
The cause remains unconfirmed; this is not classified as load or a proven
kernel defect. The later stress run below does reproduce the symptom.

An isolated unchanged replay passed. An initial diagnostic and the retained
`diagnose-boundary.py` each built 100 fresh chains, rechecked every depth five
times, and ran preservation verification without reproducing the change.
The larger 10,000-chain run then recorded 32 failure records in 30.533 seconds.
Its retained records capture successful setup probes followed by ELOOP at
shorter depths, sometimes followed immediately by successful deeper probes.
This reproduces the symptom without executing cshell or ls. CSH-143 owns
the investigation and qualification remains blocked. No oracle retries, deadlines,
expectations or allowances were added to the qualification cases.

The full unchanged harness replay uses the existing CSH-142 recovery script.
It runs in the same container alongside the remaining sequential profile and
stock audit commands. Its record includes the exact source and shell hashes.
The completion verifier requires the exact original failure above and a
separately passing complete 307-test replay. The replay passed in 325.135
seconds; the initial failed run took 328.447 seconds.

## Reproduction

From the repository root, with Docker Desktop running and the retained
`cshell-test:csh-119` image available:

```sh
sh docs/evidence/csh-143/linux.sh > build/csh143-validation/linux-launch.log 2>&1
python3 docs/evidence/csh-143/test_verify.py
make test-tickets
python3 tools/tickets.py check --live
python3 docs/evidence/csh-143/collect.py
python3 docs/evidence/csh-143/verify.py
```

Create `build/csh143-validation` before using the redirected launch command.
The underlying driver writes to `build/csh142-linux` and refuses to overwrite
completed commands. The collector accepts identical records and rejects
replacement with different bytes. Retain previous attempt directories before
starting a fresh run. Remove only the completed `cshell-csh143-validation`
container after preserving its state and cleanup evidence.

## Hosted checks and integration

[Filesystem qualification run 47952441924](https://github.com/melliott18/cshell/actions/runs/47952441924)
completed successfully on Ubuntu 24.04 and macOS 15 for the CSH-142 head.
[Tests run 47952442259](https://github.com/melliott18/cshell/actions/runs/47952442259)
also completed successfully. [Retained API metadata](hosted-status.json)
records these results separately from the local Linux evidence. This follow-up
does not infer artifact-level assertion counts or a new sanitizer run from
the workflow status.

[CSH-141 PR #300](https://github.com/melliott18/cshell/pull/300) remains open,
as does [CSH-142 PR #302](https://github.com/melliott18/cshell/pull/302).
CSH-143 does not merge either prerequisite. CSH-142 retains ownership of all
21 utility residuals and four U-040 conditions; this validation-only follow-up
does not claim that those contracts are implemented or transfer them to a
ticket that can close with validation alone.

## Validation results

| Check | Result |
| --- | --- |
| Linux link-limit target | 720 passed; measured boundary 40 |
| Linux dangling/cyclic predecessors | 720 passed each |
| Linux selected provider audit | 184 passed |
| Linux full selected profile | 21,722 passed; one boundary-recheck failure |
| Linux filesystem harness | Original: 306 passed, one failed; separate complete replay: 307 passed |
| Linux ownership harness | 13 passed |
| Linux strict stock full/provider audits | 1,154 / eight failures, identical predecessor failure identities |
| Standalone boundary stress | 32 failures across 10,000 chains; no shell or provider execution |
| Evidence-routing and failed-qualification regressions | Five passed |
| Ticket tests/live identity check | 24 passed; 143 reservations |

The profile failure is `ls/link-limits-directory-H-l-p-0` in stdin mode:
`resolution chain boundary changed: 029`. Setup measured success through 40
links and ELOOP at 41; the recheck returned ELOOP at 29. Its exact stdout,
stderr, status and preserved listing metadata pass. The failure remains a
failure. All reports require cleanup; all predecessor expectations and stock
failure identities are unchanged. Shell and selected ls hashes match CSH-141
on the corresponding platform, and source/provider provenance passes.

`python3 docs/evidence/csh-143/verify.py` checks both platforms and writes
[summary.json](summary.json), then deliberately exits **1** because Linux
qualification is blocked. This is an evidence-integrity audit, not a passing
qualification result. It accepts only the exact retained profile failure and
rejects additional or different failures. Historical native clock/harness
recoveries retain their original checks. No local sanitizer run is claimed.

The completed validation container exited 1, with no OOM or Docker error.
Its final state was retained before removing only that container; its private
tmpfs mounts were released. The predecessor image and unrelated containers
remain intact. Prerequisite integration and the reproduced boundary instability
still prevent CSH-142/143 acceptance. All 21 residual utility contracts and
four conditions remain open under CSH-142.
