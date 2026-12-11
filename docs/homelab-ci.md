# Supplementary Homelab CI

[CSH-146](tickets/CSH-146-homelab-ci.md) adds native GitLab CI for the private
Homelab mirror. GitLab schedules jobs and retains results independently of
GitHub Actions. GitHub remains the source of truth; its existing hosted Linux,
macOS, sanitizer and extended qualification workflows remain unchanged.

## Pipeline

[`.gitlab-ci.yml`](../.gitlab-ci.yml) runs one Linux job tagged `cshell-homelab`:

1. Build with `make -j2` and check ticket integrity with `make test-tickets`.
2. Run `make test`, `make test-pty`, and `make test-harness` through the existing
   [report wrapper](../tests/container_report.py), stopping on the first failure.
3. Only after success, package the executable and source/binary identity using
   [the package helper](../tools/ci/package.py).

The regression gate is the existing [container test contract](containers.md#pipeline-test-contract).
JUnit contains one aggregate case per completed Make target; exact assertions,
skips and provider gaps remain in each target's log. This is supplementary Linux
coverage, not the entire hosted qualification matrix or a POSIX conformance claim.
GitLab preserves process failure even when a partial JUnit report exists. Build
or ticket failures appear in the GitLab job log before JUnit generation.

Artifacts include `test-results/` on success or failure, and `dist/` after a
successful gate. The development archive contains `cshell` and `manifest.json`
with the full source SHA, architecture and binary SHA-256. It needs a compatible
Linux/glibc system and host utilities; it is not a portable static release or a
runtime container. This initial delivery stage does not deploy to another host.

## Triggers and trust

Default-branch mirror pushes run automatically once this file is integrated and
GitLab CI is enabled. The mirror currently transfers at the top of each hour,
so this is not an immediate GitHub webhook. GitHub Actions outages do not stop
GitLab jobs for already-mirrored commits; acquiring new source still needs GitHub.
Maintainers may use GitLab **Build > Pipelines > New pipeline** on a reviewed
mirrored branch, or the authenticated pipeline API. Other push branches, tags,
merge-request events and schedules do not trigger this configuration.

Use only reviewed, owner-controlled source. The persistent runner is scoped to
the private mirror and does not accept public fork PRs. Protected-runner status
alone does not establish review because the mirror protects every branch.
GitLab results are separate: this does not post GitHub PR checks, validate GitHub
synthetic merge commits, or change GitHub merge requirements.

## Runner contract

The administrator builds `Dockerfile --target ci` as `cshell-ci:bookworm-v1` on
the Linux runner. It supplies the same Debian dependencies/locales as the
application test image plus Git. Jobs use fresh GitLab checkouts, not the image's
baked-in `/work` source. Restrict this locally provisioned image to the one
project; it is intentionally not pulled from a registry. Rebuild it after
reviewed dependency/Dockerfile changes and record its source/image identity.

Start with one concurrent job, 2 CPUs, 2 GiB memory, a hard 256-task limit for
the unprivileged build UID, a 90-minute
job limit and an 80-minute script limit to leave artifact-upload time. The build
container runs as UID/GID 10001 and receives no Docker socket or maintenance
credentials. The process limit uses `nproc` and counts other same-UID guest
processes too; avoid simultaneous manual tests under UID 10001. It is not a
container cgroup PID quota. The runner manager has its own root-owned registration secret.
Logs/artifacts expire after seven days; the operator must also disable GitLab's
keep-latest-artifacts exception and monitor disk use. Retention is not a disk
quota or independent backup.

[Git Mirror](https://github.com/melliott18/git-mirror) owns runner/service
configuration; private Homelab records own VM identity, enrollment and firewall
rules. CI needs certificate-validated private HTTPS to GitLab. Credentials and
private host addresses do not belong in this repository.

## Validation and operation

Use the GitLab CI lint tool against this YAML before enabling the runner. Verify
the executed SHA, successful tests, artifact contents and failed-test propagation
on a real job before declaring the path operational. Local commands:

```sh
PYTHONPATH=tests python3 -m unittest test_container_report_harness test_ci_package_harness
make test-tickets
python3 tools/tickets.py check --live
```

The runner can be paused in GitLab and its dedicated service stopped after
cancelling/draining jobs. Keep mirror transfers and the existing GitHub workflows
running. Do not delete shared Docker resources or change mirror branch history.

Current rollout: the private project runner is active. Two real GitLab pipelines
have passed, including a full rerun after correcting and verifying the hard
process limit. The manager restarted cleanly and picked up subsequent work.
The successful rerun tested `b764b8bf30eeeaefdae2c6e51a94ccf86f547237`, with
3,950 runtime passes and 113 harness tests (one existing platform skip).
Source integration is still in [draft PR #311](https://github.com/melliott18/cshell/pull/311);
automatic default-branch runs begin after that PR is merged and mirrored.
A separate probe downloaded and verified the successful artifacts over private
HTTPS, then confirmed failed-test propagation, retained failed JUnit/logs and
stop-on-failure behavior. Job containers were cleaned up. Consult the owning
ticket for exact qualification evidence.
