# CSH-146: Add supplementary Homelab GitLab CI

- Status: in-progress
- Type: chore
- Kind: implementation
- Parent: None
- Depends on: CSH-082
- Branch: `chore/CSH-146-homelab-ci`
- Issue: [#310](https://github.com/melliott18/cshell/issues/310)

## Goal

Run cshell's development regression tests on a project-scoped Homelab GitLab runner independently of GitHub Actions, using the existing private mirror.

## Scope

Add upstream GitLab CI configuration, reuse application-owned test/report commands, retain failure logs and package successful builds. Git Mirror owns runner configuration; Homelab owns private infrastructure/access. Existing GitHub Actions and macOS coverage remain in place. No production deployment is included.

## Acceptance criteria

- [ ] Reviewed mirrored revisions execute on a project-scoped local runner with bounded concurrency and resource use.
- [ ] Existing regression, PTY and harness tests retain exit status, logs and JUnit reports on failures.
- [ ] Successful pipelines deliver a commit-identified Linux development artifact; failed tests prevent packaging.
- [ ] Document triggers, coverage, operational ownership and rollback; validate real execution and failure reporting.

## Validation

Ticket registry tests and live identity check; GitLab CI lint; existing report harness tests; real Homelab pipeline execution with retained source identity and reports. Check deliberate failure propagation separately. Do not equate this supplementary Linux gate with the complete hosted matrix or POSIX qualification.

## Preparation — December 11, 2026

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

No end-to-end CI completion or production deployment is claimed yet.

## Direct VM validation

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
