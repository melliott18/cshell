# CSH-144: isolated link-boundary validation

CSH-143's intermittent boundary observation is reproducible independently of
cshell and ls. A controlled experiment establishes unrelated mount activity as
a sufficient trigger on Linux 6.8.0-147, not just Docker Desktop's Linux 6.4.16.
CSH-144 isolates the qualification kernel and brackets the unchanged CSH-142
suite with strict 10,000-chain stability checks. No provider, fixture, retry,
allowance, deadline or output/status/preservation expectation is changed.

## Diagnosis

The original CSH-143 reproducer again recorded 34 failures across 10,000 fresh
chains on the shared Docker kernel. Both strictatime and noatime tmpfs experiments
also failed. A smaller, provider-free diagnostic compared `..`, absolute and
same-directory terminal targets: 100,000 repetitions of eight depths in each of
three graphs (2.4 million stat calls) produced 23, 18 and 17 unexpected ELOOP
results respectively. All were at depths 21–40; depth 20 and the expected depth-41
failure remained correct. None of these failed attempts qualifies the host.

In a disposable Ubuntu VM, the same three-graph diagnostic initially passed all
2.4 million probes. Deliberately mounting and unmounting an unrelated private
tmpfs in a separate mount namespace produced 70,693 / 72,037 / 70,613 unexpected
ELOOP results. The probe ran as UID/GID 10001; only the isolated VM's mount-churn
supervisor required root. Its 428,490 mount cycles were cleaned up. The diagnostic
returns failure when it observes an inconsistent result; these failures are
retained as a negative experiment, never accepted as qualification.

The [Linux 6.4 path lookup documentation](https://kernel.org/doc/html/v6.4/filesystems/path-lookup.html)
describes the global mount sequence lock and fallback from RCU path walking.
Inspection of `fs/namei.c` and `fs/namespace.c` at Linux v6.4 shows that a changed
mount sequence can reject late path legitimization; `filename_lookup` then
restarts after ECHILD with the same `nameidata.total_link_count`. This explains
why a second traversal can exhaust a 40-link budget above depth 20. The controlled
experiment proves the mount-activity trigger; it is not a trace of the original
CSH-143 failing syscall or a claim that the Linux kernel has been repaired.

The raw source references are
[namei.c](https://kernel.googlesource.com/pub/scm/linux/kernel/git/torvalds/linux/+/refs/tags/v6.4/fs/namei.c)
and [namespace.c](https://kernel.googlesource.com/pub/scm/linux/kernel/git/torvalds/linux/+/refs/tags/v6.4/fs/namespace.c).
Changing a link's target spelling or its atime policy did not resolve this
kernel-wide interference. A separate mount namespace alone does not isolate it.

## Validation path

`linux.sh` pins the original CSH-142/143 provider image by its image ID. Run it
on a disposable VM's Docker engine after image loading and all other setup have
finished. Only source/document inputs are mounted read-only; fixtures and reports
use the same two 512 MiB tmpfs mounts and UID/GID 10001 as CSH-143. The writable
report directory must be owned by that numeric identity on a native Linux host.
The container uses no network. Do not run mount-churn diagnostics concurrently
with qualification, and do not restart or stop unrelated workloads to obtain a
passing result.

`validate.py` fails before qualification if the opening stability check fails,
then always runs the closing check even if qualification fails. It rejects
preexisting attempt files and never retries a failed command. `suite.py` preserves
every command and expected exit status from CSH-142; its only functional change
is an explicit output-directory option for independent native evidence.

The original CSH-142/143 artifacts are byte-preserved and checked against
`history-sha256.json`. Fresh evidence is written here by `collect.py`, which
refuses to replace differing records. `verify.py` invokes CSH-142's original
strict evidence verifier using these new directories, without failure allowances
or historical recovery substitutions. All 21 utility residual contracts and four
U-040 conditions remain owned by CSH-142. Prerequisite PR integration is a separate
gate; passing this bounded suite does not establish full POSIX qualification.

## Attempts retained during setup

The first native build omitted the already installed `build/prerequisites/gfind`
from its PATH and failed before dependent tests. Its log is retained separately.
A later native harness was interrupted by host ENOSPC during the provider-image
copy. Its logs, including the incomplete command record, are also retained.
Only this task's temporary export and disposable VM were removed to recover
capacity. The replacement transfer streams the image instead of storing duplicate
multi-gigabyte tar files on both hosts. The original Docker image and unrelated
VMs and containers are unchanged.

A three-graph check run concurrently with image loading recorded one failure;
that record remains `isolated-graphs-during-image-load.json` and is not a passing
closing control. A permission-denied diagnostic launch produced no stat evidence.

## Reproduction

Reserve sufficient disk capacity before provisioning. This task uses Multipass
Ubuntu 24.04 with four CPUs, 4 GiB RAM and a disposable disk. Install Docker only
inside that VM, stream the pinned image into its engine, and copy the repository
inputs. No host Docker daemon changes are required. Then, from the VM checkout:

```sh
sudo install -d -o 10001 -g 10001 build/csh144-linux
sudo sh docs/evidence/csh-144/linux.sh
sudo docker inspect cshell-csh144-validation > build/csh144-container-final.json
```

Copy `build/csh144-linux` back before removing the completed container and stopping
or deleting only the disposable task VM. Native checks use:

```sh
PATH="$PWD/build/prerequisites:$PATH" CSH144_OUTPUT=build/csh144-validation \
  python3 docs/evidence/csh-144/suite.py native
python3 docs/evidence/csh-144/test_validate.py
python3 docs/evidence/csh-144/test_verify.py
make test-tickets
python3 tools/tickets.py check --live
python3 docs/evidence/csh-144/collect.py
python3 docs/evidence/csh-144/verify.py
```

For the controlled negative experiment, copy `compare_graphs.py` and
`mount_churn.py` to a directory accessible to UID 10001 inside the disposable VM,
then run `sudo unshare -m python3 mount_churn.py`. Do this separately from the
qualification run. Run `compare_graphs.py 100000` as UID 10001 without churn for
the quiet controls. This diagnostic deliberately uses the observed Linux
40-link boundary; the actual qualification continues to measure its boundary
independently on each platform.
