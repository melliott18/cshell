# CSH-145: recursive directory cycles and continuation

CSH-145 continues the filesystem residual work after CSH-144 with 120 `ls` cases
and 480 assertions across direct execution, command strings, script files and
stdin. It adds an independently measured, bounded recursive graph; it does not
complete any utility contract. All 21 utility residuals and four U-040 conditions
remain open under CSH-142, and integration of CSH-139 through CSH-144 remains a
separate gate.

## Oracle and scope

The private graph has a directory self-link, a child's link back to its parent,
a hidden self-link, two harmless aliases to one sibling directory, a separate
directory operand and a guard outside the operands. Successful pre-exec `stat`
probes establish referent device/inode/type identities; `lstat` independently
measures the links and all displayed entries. These are ancestor traversal
cycles, not the unresolvable symlink chains that produce ELOOP in CSH-141/142.
The two harmless aliases must both be traversed, preventing a global visited-set
implementation from passing by suppressing all repeated directory identities.

The matrix crosses physical, `-H`, `-L`, `-H -L` and `-L -H`; default, `-A` and
`-a` visibility; forward and reverse C name order; and plain, inode, `-F` and `-p`
rendering. Authored section membership and measured metadata define the oracle
without consulting provider output. Every expected section appears exactly once,
with exact ordered entries. Multiple operands require headings; recursive section
order is unspecified and unconstrained. Dot and dot-dot are listed with `-a` but
never traversed. Metadata, file bytes, link texts, directory entries and cleanup
must be preserved. Existing five-second and 65,536-byte per-case limits remain.

The [Issue 8 ls specification](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/ls.html)
requires detection and a diagnostic for an ancestor cycle, and permits recovery
or termination. Complete continuation, omission of cycle sections, and the exact
GNU diagnostic wording here are **selected-provider policies**, not mandated
POSIX byte strings. No runtime or provider implementation changed. The selected
provider remains the repository's pinned GNU coreutils 9.7 build with its existing
CSH-139 time-selector patch.

The six new harness tests independently check the matrix and identities, reject
missing/extra sections and wrong metadata, reject missing/duplicate/unrelated
cycle diagnostics, reject channel/status/fixture mutations, and exercise partial
setup, probe, exec and timeout cleanup in all four modes. They are included in
`make test-host-inventory` and the existing filesystem CI workflow.

## Validation

| Check | Native macOS arm64 | Ubuntu arm64 VM |
| --- | ---: | ---: |
| CSH-145 selected recursive cycles | 480 PASS / 0 FAIL | 480 PASS / 0 FAIL |
| CSH-120 recursive predecessor | 192 PASS / 0 FAIL | 192 PASS / 0 FAIL |
| CSH-141 cyclic-link predecessor | 720 PASS / 0 FAIL | 720 PASS / 0 FAIL |
| Complete filesystem harness | 313 PASS | 313 PASS |
| Ownership regressions | 13 PASS | 13 PASS |
| Strict stock recursive-cycle audit | 288 PASS / 192 FAIL | 480 PASS / 0 FAIL |

All 24 ticket tests and the live 145-reservation identity check pass, retaining
the two existing historical shared-branch warnings. CSH-144's eight driver and
seven evidence safeguards pass natively, as do six new evidence-verifier negative
controls. The retained-record verifier passes for both platforms and all 250
historical artifacts. Native shell and selected ls hashes match CSH-144; Linux
was rebuilt with its recorded Ubuntu toolchain and has separately recorded hashes.


Results and exact provenance are retained in compressed JSON and logs beside
this file. `verify.py` checks complete case/mode identities, strict results,
metadata preservation, the cycle output/diagnostic oracle, current source hashes,
provider consistency, exact stock failure identities and historical evidence.

The native stock audit retains 192 diagnostic-policy failures and 288 passes.
All failures are `stderr mismatch`: Apple's diagnostics use different path and
wording policies, and report the hidden cycle even in the default selection.
These failures are not allowances and do not establish 192 independent POSIX
violations. The selected GNU provider supplies the declared strict policy.

This ticket runs the new focused matrix, the CSH-120 recursive and CSH-141 cyclic
predecessors, the complete filesystem harness, ownership checks, ticket checks,
and CSH-144's validation safeguards. It does not claim a fresh full selected or
full stock filesystem profile run; those broader CSH-144 records remain preserved
historical evidence. Arbitrary recursive graphs, traversal permissions and races,
other errors, locales, terminal layouts and resource limits remain unqualified.

## Reproduction

Build the repository providers using the prerequisites in `README.md` and the
Dockerfile. On this native host `build/prerequisites` supplies the existing GNU
find prerequisite. Reproduce the bounded suite with a fresh output directory:

```sh
PATH="$PWD/build/prerequisites:$PATH" make -j4 cshell host-profile build/tests/host_utility_helper
PATH="$PWD/build/prerequisites:$PATH" python3 docs/evidence/csh-145/run.py native build/csh145-new-native
make test-tickets
python3 tools/tickets.py check --live
python3 docs/evidence/csh-144/test_validate.py
python3 docs/evidence/csh-144/test_verify.py
python3 docs/evidence/csh-145/verify.py
python3 docs/evidence/csh-145/test_verify.py
```

`run.py` refuses an existing output directory and retains every command's status
and log. It runs the ownership/harness target, three selected matrices and the
strict stock matrix, returning nonzero for unexpected command outcomes. The
retained-record verifier additionally checks exact assertion and failure sets.

Linux validation uses a dedicated Multipass Ubuntu 24.04 VM named `cshell-csh145`,
four CPUs, 3 GiB RAM and an 8 GiB disk. Only this task VM is created or deleted.
Copy source/build/test inputs plus the accounting documents listed in
`.dockerignore`; the historical evidence archives need not be copied. Install
the Dockerfile's filesystem build prerequisites and locale definitions inside
the VM, build `cshell host-profile build/tests/host_utility_helper`, then run
`python3 run.py linux build/csh145-validation` as the ordinary `ubuntu` user
(UID/GID 1000). Native and Linux source/provider hashes, package versions,
filesystem identities and limits are embedded in each report. No host provider
installation or shared daemon restart is part of this change.

The shared Docker daemon rejected the initial capability container with a
read-only overlay filesystem. `linux-capability.log.gz` preserves that setup
failure; the disposable native Linux VM supplies the replacement validation.
A redundant native harness invocation was stopped; its incomplete
`native-harness.log.gz` remains separate from the complete
`native-ownership-tickets.log.gz` run. No failed qualification was retried or
substituted. The first native focused development run also passed.

`history-sha256.json` covers tracked CSH-142/143/144 evidence inherited from
commit `aee77b9`. The original failed attempts and the completed CSH-144
qualification remain byte-preserved.

After successful collection and verification the task VM was deleted with its
disk. `final-vm-list.json.gz` confirms the two preexisting VMs remain stopped;
`linux-vm-cleanup.log.gz` retains successful deletion output. No unrelated VM or
shared Docker daemon was restarted.
