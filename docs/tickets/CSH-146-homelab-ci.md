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
