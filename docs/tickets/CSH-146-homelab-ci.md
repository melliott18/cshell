# CSH-146: Add supplementary Homelab GitLab CI

- Status: done
- Type: chore
- Kind: implementation
- Parent: None
- Depends on: CSH-082
- Branch: `chore/CSH-146-homelab-ci`
- Issue: [#310](https://github.com/melliott18/cshell/issues/310)

## Integration — December 11, 2026

[PR #311](https://github.com/melliott18/cshell/pull/311) merged into `main` at
`587d00b2b86ae32b4510ffda5f98197c33caf277` after all 26 PR-head checks passed.
[Git Mirror #3](https://github.com/melliott18/git-mirror/pull/3) and
[Homelab #55](https://github.com/melliott18/homelab/pull/55) also merged.

The first hourly transfer after integration ran at 16:00 Pacific. It advanced
`main` from `693569e` to `587d00b` and automatically created a single GitLab
push pipeline (#4). Runner 1 started `linux-regression` at 16:00:10 and the
pipeline succeeded at 16:12:17. All three JUnit suites passed (499.6 seconds):
3,950 runtime passes, 33 PTY passes and 113 harness tests with one platform skip.
The downloaded development package matches the merge SHA and the recomputed
binary SHA-256 `402640ee75cc879ebbcd00f2a0f909bef885afc1450f3a3551489945c6059976`.
Job containers were removed. Earlier preparation and review notes below are historical.

## Goal

Run cshell's development regression tests on a project-scoped Homelab GitLab runner independently of GitHub Actions, using the existing private mirror.

## Scope

Add upstream GitLab CI configuration, reuse application-owned test/report commands, retain failure logs and package successful builds. Git Mirror owns runner configuration; Homelab owns private infrastructure/access. Existing GitHub Actions and macOS coverage remain in place. No production deployment is included.

## Acceptance criteria

- [x] Reviewed mirrored revisions execute on a project-scoped local runner with bounded concurrency and resource use.
- [x] Existing regression, PTY and harness tests retain exit status, logs and JUnit reports on failures.
- [x] Successful pipelines deliver a commit-identified Linux development artifact; failed tests prevent packaging.
- [x] Document triggers, coverage, operational ownership and rollback; validate real execution and failure reporting.

## Validation

Ticket registry tests and live identity check; GitLab CI lint; existing report harness tests; real Homelab pipeline execution with retained source identity and reports. Check deliberate failure propagation separately. Do not equate this supplementary Linux gate with the complete hosted matrix or POSIX qualification.

## Preparation — December 11, 2026

The following records describe preparation before activation.

- Native GitLab YAML reuses the existing regression/JUnit wrapper; successful
  execution creates a source-identified Linux development archive.
- The administrator-built `ci` image adds Git to the existing Debian toolchain;
  jobs use a fresh checkout and receive no Docker socket.
- Seven report/package harness tests and 24 ticket-registry tests pass. Offline
  and live ticket identity checks pass with two existing historical warnings.
- Installed GitLab CE lint accepts the configuration with no errors/warnings.
- Toolchain image builds on the existing Linux test VM. The direct image-local
  regression run is in progress; actual GitLab execution awaits private
  Tailscale tag enrollment and runner activation.
- Git Mirror owns the bounded project-runner configuration and Homelab owns
  its network boundary. Existing GitHub Actions are retained.

At that preparation stage, end-to-end CI had not been verified. Production
deployment is outside this task.

## Direct VM validation before activation

The existing shell sources, with the added CI toolchain stage, pass the direct
network-isolated container run: `make test` (492.4 seconds), `make test-pty`
(0.9 seconds), and `make test-harness` (18.1 seconds). JUnit records three
aggregate cases and zero failures. The runtime tail reports 3,950 passes;
the harness reports 109 tests with one existing platform skip. Logs are retained
in private Homelab operational evidence; this does not establish GitLab checkout
or artifact upload. The image was built before the four new package tests were
added; those pass separately with the three existing report tests.

The reviewed source commit `7b087999fd916846498b0dc9dc0f474081df3082` is mirrored
and queued in GitLab. Project runner registration is paused, and its service
is disabled pending owner-controlled Tailscale tag enrollment. Job-network
private-denial and public-HTTPS probes, resource/unit configuration checks,
and credential-file permissions pass. Companion drafts: [git-mirror#3](https://github.com/melliott18/git-mirror/pull/3)
and private [homelab#55](https://github.com/melliott18/homelab/pull/55).

A second, bounded non-root container cloned the reviewed upstream branch into a
fresh directory, compiled it, passed ticket integrity and all seven report/package
harness checks, then produced the development archive. Extracted bytes match
`cshell`; its manifest matches the full reviewed source SHA and binary checksum
`402640ee75cc879ebbcd00f2a0f909bef885afc1450f3a3551489945c6059976`.
This validates packaging against a real clone, separately from pending GitLab
runner checkout and artifact transport.

## Activation and full GitLab validation

Private enrollment succeeded and the project-scoped runner is active. GitLab
pipeline 1 passed for `7b087999fd916846498b0dc9dc0f474081df3082`. Live container
inspection caught an unsupported runner `pids_limit` option; the configuration
now uses a verified hard `nproc=256` limit for the unprivileged build UID. This
counts same-UID tasks across the guest, not a container PID cgroup quota.

After a clean manager restart, pipeline 2 passed for
`b764b8bf30eeeaefdae2c6e51a94ccf86f547237`: `make test` 481.1 seconds,
`make test-pty` 0.8 seconds, and `make test-harness` 18.0 seconds. JUnit records
three aggregate cases, zero failures, and 499.9 seconds total. The runtime
reports 3,950 passes; the harness ran 113 tests with one existing Darwin-only
skip. GitLab received the logs, JUnit and source-identified development archive,
with seven-day expiration. Actual build-container inspection verified UID 10001,
2 CPUs, 2 GiB memory, hard nproc 256, no privileged mode and no Docker socket.

The runner is operational on reviewed mirrored branches. Automatic default-branch
runs await merging this PR and the next existing hourly mirror transfer. The
companion PRs retain runner/network configuration; no PR is merged by activation.

## Failure and artifact qualification

The separate operator-only pipeline 3 downloaded job 2's archive over
certificate-validated private HTTPS using its short-lived job token. It verified
three passing aggregate JUnit cases, the source SHA, and the packaged binary
checksum `402640ee75cc879ebbcd00f2a0f909bef885afc1450f3a3551489945c6059976`.
It then deliberately exited 23 through the existing report wrapper. GitLab marked
the job/pipeline failed, retained one failed JUnit case and its log, and did not
execute the following marker command. This expected red qualification result is
not an application regression. The successful and failed job containers were
cleaned up, and the runner remains active. Raw evidence and private URLs belong
to Homelab; the reusable probe belongs to Git Mirror.

All acceptance criteria were verified before integration. The integration record above confirms the automatic main-branch run.
