# CSH-147: Qualify remaining filesystem environments after link and recursive-cycle coverage

- Status: ready
- Type: test
- Kind: implementation
- Parent: None
- Depends on: CSH-142, CSH-145
- Branch: Assigned when work starts
- Issue: [#313](https://github.com/melliott18/cshell/issues/313)

## Goal

Carry forward the 21 open filesystem utility contracts and four U-040
conditions from CSH-142 after the bounded CSH-145 recursive-cycle cases.
U-034 direct execution and U-040 common defaults remain partial. Preserve
vendor implementation ownership and all earlier strict results.

## Scope

Start with pwd -P under inaccessible ancestors and at total pathname limits.
Use a private tree, independent kernel probes and an unprivileged identity.
Establish the exact permitted outcomes before testing each boundary.
The complete obligations, including reasons, exclusions, previously tested
cases and required environments, are maintained per utility in
[the residual ledger](../../tests/host_filesystem_residuals.json)
and [the section map](../../tests/host_filesystem_contracts.json).

| Utility | Required environment or control |
| --- | --- |
| [`basename`](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/basename.html) | per-child limits and installed diagnostic locales |
| [`dirname`](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/dirname.html) | per-child resource controls and alternate locale definitions |
| [`cp`](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/cp.html) | disposable credentials, two private filesystems, ACL/quota/capacity and fault profiles |
| [`dd`](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/dd.html) | scoped short-read/EINTR/EIO controls and active-operation signal delivery |
| [`df`](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/df.html) | private bounded filesystem with independently measured allocation/quota and credentials |
| [`du`](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/du.html) | disposable cross-device/denied/shared-extent filesystems and bounded overflow controls |
| [`file`](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/file.html) | multi-database, further numeric/message, encoding/locale and resource environments |
| [`find`](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/find.html) | per-child descriptor limits, deeper trees, timestamps and non-UTF-8 matching oracles |
| [`ln`](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/ln.html) | Additional graph/default-policy, cross-device/credential/ACL/link-limit, race/fault and diagnostic-locale profiles |
| [`ls`](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/ls.html) | authored metadata/time/block graphs, owned PTYs, non-C collation and I/O limits |
| [`mkdir`](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/mkdir.html) | additional symbolic-mode/parent graphs, transient permission observation, private ACL/credential and bounded capacity/path-limit profiles |
| [`mkfifo`](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/mkfifo.html) | additional symbolic-mode/parent graphs, transient permission observation, private ACL/credential and bounded capacity/path-limit profiles |
| [`mv`](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/mv.html) | private source/destination filesystems, ACL/credential profiles and interruption controls |
| [`pathchk`](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/pathchk.html) | measured alternate filesystem limits, controlled credentials/ACLs and non-C repertoire oracles |
| [`pax`](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/pax.html) | independent pax/cpio/extended-header fixtures, credentials, encoding and multi-volume oracle |
| [`pwd`](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/pwd.html) | disposable denied ancestors, total path limits, logical-mode namespace oracles and libc/stdio fault controls |
| [`readlink`](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/readlink.html) | Additional byte/repertoire fixtures, real filesystem limits and libc-internal fault controls. |
| [`realpath`](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/realpath.html) | controlled namespace races/credentials, exact link/path limits and libc-internal faults |
| [`rm`](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/rm.html) | private mount/depth/credential profiles and automated recursive prompt/race controls |
| [`rmdir`](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/rmdir.html) | Private ACL/credential and mount environments, bounded total depth/path controls, race/fault and diagnostic-locale oracles. |
| [`touch`](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/touch.html) | private alternate credentials/ACLs, finer clock-resolution and clock-change oracles, timezone databases, timestamp ranges, additional namespace/fault and resource profiles |

The following conditions remain open.

- `U-040/pwd-access-path-limits` covers inaccessible ancestors and total pathname limits.
- `U-040/find-depth-locale-limits` covers depth, descriptor exhaustion and locale matching.
- `U-040/ls-size-collation` covers non-C collation, size limits and filesystem exhaustion.
- `U-040/rm-depth-mount-prompt` covers depth, mounts, recursive graphs and prompt locales.

## Acceptance criteria

- [ ] Verify the selected pwd boundaries with independent preconditions, exact channels, status, effects and cleanup in direct execution and all three shell input modes.
- [ ] Record native macOS and unprivileged Linux results, provider hashes, failed attempts and setup limitations. Keep stock failures separate from selected-provider results.
- [ ] Add negative controls for incorrect output and cleanup after setup errors, failures and timeouts. Preserve all predecessor assertions.
- [ ] Update the inventory and section map. Resolve each remaining contract and condition or transfer it explicitly to a reserved open successor with its reason and required environment intact.

## Validation

Run `make test-host-inventory`, the new focused cases, `make test-host-filesystem-cwd test-host-filesystem-cwd-logical test-host-filesystem-path-limits`,
the selected filesystem profile and strict stock audits on both platforms.
Use disposable fixtures for permission and capacity tests. Retain the
unmodified evidence, including failures, alongside the new results.
Run `make test-tickets` and `python3 tools/tickets.py check --live`.

## Implementation notes/evidence

This handoff adds no new behavioral qualification. CSH-142 and CSH-145
retain the evidence for the link limits and recursive cycles already tested.

## Handoff checks — 2026-12-15

Compared the three JSON ledgers with integrated revision `09796b0` after
accounting for the new owner, predecessor, title, path and handoff wording.
All 21 utility entries and four conditions retain their full assertions,
environments, reasons and open status. The inventory identified all 101
external contracts and 30 retained conditions, and all 13 ownership tests
passed. All 24 ticket tests passed and the live registry confirmed 147
reservations. The two historical branch warnings for CSH-044/045 remain.
