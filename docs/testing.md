# Testing cshell

## Portability audit probes

`make test-portability` runs [`tests/portability.py`](../tests/portability.py)
against the public `cshell` executable. `make test` includes it, so the native,
Docker, and sanitizer CI jobs run the same probes from a clean checkout. It uses
the shared bounded runner for exact streams/status, per-case directories, process
group cleanup, wall/CPU/file/output limits, and all three invocation modes where
applicable.

The probes assert C versus installed UTF-8 locale pathname matching, locale
precedence (including after an LC_CTYPE assignment), UTF-8 IFS splitting, generated
arithmetic and quote nesting through depth 32, and a 256 KiB input line in file
and stdin modes. A sparse file larger than 2 GiB tests pathname expansion and a
one-byte append past that offset; the append case raises only the runner's file
size limit. Its disk use remains sparse. An unavailable UTF-8 locale is reported
as a scoped skip; C-locale, generated, and sparse-file cases still run. The
[CSH-037 record](tickets/CSH-037-portability-audit.md) identifies the tested
platforms and remaining requirements. [CSH-042](tickets/CSH-042-locale-semantics.md)
adds [`tests/locale_cases.py`](../tests/locale_cases.py): runtime locale changes,
parameter/case classes, whole-character `read` splitting, lexical UTF-8 stability,
host-qualified collation and libc diagnostics, and explicit invalid-name policy.
See [locale behavior](locales.md) for exact oracle boundaries and capability
skips. Docker/native Linux CI install en_US/fr_FR UTF-8 locales; Docker retains
French libc catalogs. CSH-053 adds `tests/multibyte_cases.py` and `build/tests/character_fixture`,
checking raw source/output bytes and split lexer feeds under startup/current
locale changes. Linux CI and Docker provision GB18030; macOS also exercises
installed Shift-JIS, Big5 and GBK. Unavailable encodings and unsupported raw
filenames are explicit capability skips. See the
[raw-byte witness contract](locales.md#raw-byte-lexical-witnesses-csh-053).

## Redirection offset probes

`make test-redirection-offset` builds
[`tests/redirection_offset_helper.c`](../tests/redirection_offset_helper.c) with
the shell's compiler/ABI and runs
[`tests/redirection_offsets.py`](../tests/redirection_offsets.py). It is included
in `make test`, including the existing native, Docker and ASan/UBSan CI paths.
The [offset policy](execution.md#redirection-offset-maximum) distinguishes the
open-description maximum from filesystem and process restrictions.

The 36 cases cover twelve behaviors in command-string, script-file and stdin
modes, asserting exact stdout, stderr, status, first/last file bytes, final size
and bounded allocated storage. Sparse files use a logical boundary of
2,147,487,744 bytes (2 GiB + 4096) and at most 1 MiB of allocated data per file;
setup writes just two sentinel bytes. No probe reads the entire file, fills its
hole, or writes at the filesystem's absolute ceiling. The shared runner retains
five-second deadlines, 64 KiB captured-output bounds, process-group cleanup,
64-descriptor and zero-core limits. Only `RLIMIT_FSIZE` is set to the larger,
exact boundary. A pre-existing lower resource limit fails the probe explicitly.

The helper checks the last legal positioned write, `EFBIG`/partial-write
behavior with ignored `SIGXFSZ`, default-signal status, large reads, `<>` and
duplicated shared offsets. Parent-builtin failure checks descriptor restoration.
A separate direct-syscall control establishes native append enforcement before
checking the shell's exact outcome. Native macOS/APFS and Linux can differ here;
neither outcome is accepted merely because the shell produced it.

A bounded binary search using only `lseek()` locates the file's largest accepted
seek, then verifies rejection of `SEEK_CUR + 1`, unchanged current offset, size
and allocated blocks. The info probe prints `off_t` width/maximum,
`_PC_FILESIZEBITS`, seek maximum and next-seek errno, filesystem identity/block
size, platform/libc/Python versions, and selected resource limits. File-size-bit
metadata and a successful seek do not prove an absolute writable file size.
See the [validation record](tickets/CSH-043-redirection-offset.md#validation-record)
for actual runs and remaining evidence scope.

## Runtime integration

`make test-runtime` checks `cshell` across `-c`, script-file, and
stdin modes using shared fixtures. `make test-runtime-pty` checks interactive
exit errors, child statuses, EOF, primary/continuation prompts, and here-documents
on a controlling terminal. The build uses only replacement modules and needs
no Flex. See [Runtime behavior](candidate-runtime.md) for the exact subset,
status/exit policy, and deferred interactive features.

The source cases in `tests/runtime_cases.py` generate
`build/tests/runtime.json` and `build/tests/runtime-pty.json`. They use the same
`tests/smoke.py` runner, per-case directories, process/session cleanup, timeout,
and output limits as other suites. Every case asserts exact output and status;
relevant cases also check file effects or their absence. No runtime case
strips prompts. The compiled `execute_helper` provides exact output, completion,
and signal behavior without relying on additional shell features.

```sh
make test-runtime test-runtime-pty
make docker-test DOCKER_IMAGE=cshell-test:csh-039
make docker-test-pty DOCKER_IMAGE=cshell-test:csh-039
# Select a generated case with the existing runner:
python3 tests/smoke.py ./cshell --suite build/tests/runtime.json --case 'unknown command (stdin)'
```

The pipe cases join `make test`; the terminal cases join `make test-pty`.
Consequently both run through existing native and Docker CI entry points.
Native and Docker sanitizer CI include both runtime suites. For focused sanitizer work,
use a separate checkout or clean build:

```sh
make clean
MallocNanoZone=0 ASAN_OPTIONS=halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 make test-runtime test-runtime-pty CC=clang CFLAGS='-std=c99 -Wall -Wextra -Wpedantic -Wshadow -Werror -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer' LDFLAGS='-fsanitize=address,undefined'
```

`MallocNanoZone=0` prevents the macOS allocator from writing a compatibility
notice into the PTY output before the sanitizer-instrumented shell starts.

## Coverage and suite selection

CSH-016 adds independent replacement-input API fixtures alongside the behavioral
suites. `make test-input` builds only `src/input.c`, `src/invocation.c`, and their
fixtures; it needs no legacy header, scanner, executor, or Flex. These fixtures
do not execute shell commands. They cover source bytes and positions, owned
invocation operands, explicit EOF, diagnostics/status data, descriptor ownership
and read boundaries, and terminal/prompt selection. The Python runner uses
five-second subprocess timeouts, including for its pseudo-terminal cases.

The fault fixture compiles separate module objects with test-only allocator and
read wrappers. It fails each allocation in turn across all constructors,
invocation modes, and line-buffer growth; it checks retained-allocation counts
and descriptor cleanup after every run. It injects read errors before, within,
and after physical lines, checks that partial lines never escape, and verifies
EINTR retries. Production objects contain no fault-injection hooks.

CSH-004 adds independent lexer fixtures through `make test-lexer`. They compile
only `src/lexer.c` and the lexer/input type headers, with no scanner, input
implementation, or executor. [`tests/lexer.py`](../tests/lexer.py) checks token
kinds, physical source spans, quote/escape fragments, and identical results from
whole-input, physical-line, and one-byte feeds. The C fixture checks owned-token
lifetimes, incomplete contexts, grammar-selected command-substitution endings,
and raw here-document collection. Its tiny command recognizer is a test adapter,
not the CSH-005 parser. `tests/lexer_faults.c` injects each lexer allocation failure
and verifies sticky errors, cleared outputs, and zero live allocations after
cleanup. The Python driver bounds subprocess time and captured output.

CSH-005 adds parser/AST fixtures through `make test-parser`, linking only the
replacement input, lexer, quote, AST, and parser modules. Structural checks cover
precedence, groups, assignments, descriptor adjacency, ordered redirections,
command substitutions, and here-document collection. Error checks distinguish
invalid syntax, incomplete final input, and clean EOF. Separate wrapped objects
inject allocation failures across the entire parsing stack. The parser does
not execute any fixture command. CSH-027 extends these checks to `if`/`elif`,
`for`, `while`, `until`, `case` (including `;&`), and function definitions,
including reserved-word contexts, nested here-documents and substitutions,
source spans, attached redirections, and incomplete/malformed productions.

CSH-030 adds `make test-alias`, linking alias storage/handlers and the replacement
parser stack. Bounded module fixtures exercise builtin output/status, quoting,
recursive substitution, token eligibility, complete-command read boundaries,
nested substitutions, and here-documents. Storage allocation failures check
atomicity; `make test-parser` also sweeps failures through alias injection and
parser cleanup. These fixtures do not execute alias-expanded shell scripts;
CSH-031 owns dispatcher integration.

For focused sanitizer validation:

```sh
make clean
make test-lexer test-parser test-alias CC=clang CFLAGS='-std=c99 -Wall -Wextra -Wpedantic -Wshadow -Werror -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer' LDFLAGS='-fsanitize=address,undefined'
```

CSH-022 adds independent shell-state fixtures. `make test-state` builds the
state module, input/invocation modules, and its C fixtures, without Flex or the
executor. The normal fixture covers environment import, unset versus empty
values, attributes, parameter replacement, snapshot lifetimes, copying, and
checkpoint restoration.
The fault fixture compiles a separate state object with test-only allocator
wrappers and checks failed allocations for leaks and unchanged state. Both
executables use module suites through the existing bounded smoke runner.

CSH-019 adds replacement simple-command execution and redirection checks through
`make test-execute`. Its fixtures link the replacement parser, AST, state, and
execution modules without legacy objects or Flex. They exercise AST execution
and the prepared-command API; successful module checks do not
extend the public executable's supported syntax. See
[Simple-command execution](execution.md) for the supported subset and ownership
contracts.

`tests/smoke.py` is a bounded fixture runner for a selected executable. The
default `build/tests/runtime.json` suite checks the public `cshell` across
command strings, script files, and stdin with exact stdout, stderr, status, and
filesystem assertions. `build/tests/runtime-pty.json` checks prompts, EOF, exit
errors, and continuation on a controlling terminal. Both suites are generated
from `tests/runtime_cases.py` using the current platform's helper and errno text.

CSH-033 supplies the controlling pseudo-terminal (PTY) transport. Harness
self-tests use helper programs for signals, stop/continue, foreground transfers,
and cleanup; these are separate from the CSH-034 shell job-control suites.

Each suite declares one of three kinds:

| Kind | Purpose |
| --- | --- |
| `replacement` | Strict behavior expected from the shell executable. |
| `module` | Behavior of a separately selected module test executable. |
| `self` | Runner self-fixtures, including deliberate failures. |

Suite kind does not choose or build an executable. Select the intended executable
and matching suite together. All output comparisons are exact; prototype suites
and prompt stripping are no longer accepted.

## Native tests

Install the build dependencies from the [README](../README.md) and Python 3.9 or
newer:

```sh
make test
make test-pty
make test-harness
```

`make test` builds `TEST_TARGET`, runs the input, lexer, parser, state,
value-expansion, and execution API checks,
and runs the selected behavioral suite.
`make test-pty` builds `PTY_TEST_TARGET` and runs its independently selected
terminal suite. It does not run the input, lexer, parser, state,
value-expansion, or execution API tests. Keeping separate selection variables
means choosing
a module for `make test` does not silently run that module against shell
terminal expectations.
`make test-harness` runs Python unit tests against helper executables and
self-fixtures. Some helpers intentionally produce wrong output, nonzero statuses,
filesystem mismatches, hangs, descendants in multiple terminal process groups,
or excessive output; the unit tests
pass only when the runner detects and handles those conditions correctly.
Self-fixtures are separate from passing shell behavior expectations.

To see a deliberate failure directly, run:

```sh
python3 tests/smoke.py tests/helpers/candidate.py --suite tests/fixtures/self/failing.json --case 'mismatched stdout'
```

This command must exit nonzero and show the differing stdout values. It is an
expected runner demonstration, not a failing shell regression.

The same runner is used by native tests, Docker, and CI. Test selection is explicit:

| Make variable | Default | Meaning |
| --- | --- | --- |
| `TEST_TARGET` | `cshell` | Behavioral candidate target to build; set empty for an already built executable. Input, lexer, parser, state, value-expansion, and execution API fixtures still build and run. |
| `TEST_BINARY` | `./cshell` | Candidate executable. |
| `TEST_SUITE` | `build/tests/runtime.json` | JSON fixture suite. |
| `TEST_TIMEOUT` | `5` | Maximum wall-clock seconds per case. |
| `TEST_OUTPUT_LIMIT` | `65536` | Maximum combined stdout/stderr or PTY output bytes per case. |
| `TEST_CASE` | Empty | Run only the named case. |
| `PTY_TEST_TARGET` | `cshell` | Target built by `test-pty`; set empty for an already built executable. |
| `PTY_TEST_BINARY` | `./cshell` | Candidate selected by `test-pty`. |
| `PTY_TEST_SUITE` | `build/tests/runtime-pty.json` | Suite selected by `test-pty`. |
| `PTY_TEST_CASE` | Empty | Run only the named case in the PTY suite. |
| `PYTHON` | `python3` | Host Python command. |

For a separately built replacement or module, use its own suite:

```sh
make test TEST_TARGET= TEST_BINARY=/absolute/path/to/candidate TEST_SUITE=tests/fixtures/candidate.json
make test-pty PTY_TEST_TARGET= PTY_TEST_BINARY=/absolute/path/to/candidate PTY_TEST_SUITE=tests/fixtures/candidate-pty.json
```

For a module with a Make target, set `TEST_TARGET` to that target instead. These
candidate paths and fixture filenames are examples to replace with real ones.
Generated candidate and module executables belong under `build/` with their own
Make targets. Keep `tests/` for source fixtures and helper scripts, not generated
native executables. Docker excludes `build/` and the host `cshell` executable, then
rebuilds the selected target from source for Linux.

After `make test-runtime test-runtime-pty` generates the suites, direct invocation
gives the same controls:

```sh
python3 tests/smoke.py ./cshell --suite build/tests/runtime.json --timeout 5 --output-limit 65536
python3 tests/smoke.py ./cshell --suite build/tests/runtime.json --case 'exit initially (stdin)'
python3 tests/smoke.py ./cshell --suite build/tests/runtime-pty.json
```

Cases report `PASS`, `FAIL`, or `SKIP`. Failures include the case name and relevant
differences, status, timeout, or output-limit details. Invalid suites and unknown
case names also return a nonzero status. A suite with all selected cases skipped
fails with `no cases ran on this platform`. PTY allocation or controlling-terminal
capabilities that are genuinely unavailable produce a scoped `SKIP` with the
reason; assertion failures, timeouts, unexpected setup errors, and cleanup
failures remain failures. Make and Docker preserve failures.

## Input API and sanitizer checks

For the replacement input layer alone, including sanitizer validation:

```sh
make clean
make test-input
make clean
make test-input CC=clang CFLAGS='-std=c99 -Wall -Wextra -Wpedantic -Wshadow -Werror -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer' LDFLAGS='-fsanitize=address,undefined'
```

The full production runtime can also be checked with `make test test-pty` using
these sanitizer flags. Allocation counters work on both macOS and Linux;
Linux ASan also checks leaks. See the [input contract](input-and-invocation.md)
and [ticket evidence](tickets/CSH-016-input-and-invocation.md).

## Parser/AST API and sanitizer checks

```sh
make clean
make test-parser
make clean
make test-parser CC=clang CFLAGS='-std=c99 -Wall -Wextra -Wpedantic -Wshadow -Werror -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer' LDFLAGS='-fsanitize=address,undefined'
```

The parser fixtures preserve ownership assertions under `-DNDEBUG`. Allocation
counters cover failed construction, partially built trees, queued here-documents,
nested command substitutions, compound branches/pattern vectors, and function
bodies. Direct AST checks also cover overflow ownership and iterative destruction
of deep compound trees. See [Parser and AST](parser-and-ast.md), the
[initial parser evidence](tickets/CSH-005-parser-and-ast.md), and
[compound syntax evidence](tickets/CSH-027-compound-syntax.md).

For the focused Linux suite:

```sh
make docker-build TEST_TARGET=test-parser DOCKER_IMAGE=cshell-test:csh-005
docker run --rm --init cshell-test:csh-005 make test-parser
```

## Shell-state API and sanitizer checks

For the replacement state module and controlled allocation failures:

```sh
make clean
make test-state
make clean
make test-state CC=clang CFLAGS='-std=c99 -Wall -Wextra -Wpedantic -Wshadow -Werror -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer' LDFLAGS='-fsanitize=address,undefined'
```

The normal executable is built from `tests/state_fixture.c`; the
allocation-fault executable is built from `tests/state_faults.c`. The fault
wrappers are used only for the separate test object. The target verifies storage
independently of command execution, including readonly failures and restoring
saved state after later mutations. Allocation counters complement ASan/UBSan;
Linux ASan also checks leaks. See the [state contract](shell-state.md) and
[ticket evidence](tickets/CSH-022-shell-state-storage.md).

To build and run only the focused target in Docker:

```sh
make docker-build TEST_TARGET=test-state
docker run --rm --init cshell-test:local make test-state
```

The image build runs the selected target using the Linux toolchain, and the
second command runs it again in the built image. When setting a custom
`DOCKER_IMAGE` on the build command, use the same image name for `docker run`.

## Authoring fixtures

A suite is a UTF-8 JSON object with `version: 1`, a descriptive `name`, a `kind`,
and a nonempty `cases` array. Unique, nonempty case names identify cases for
diagnostics and `--case` selection. Unknown fields are rejected to catch typos.
Every case requires `name` and `expect`. A pipe case has an optional
`transport: "pipe"` (the default), requires `stdin`, and expects exact `stdout`,
`stderr`, and integer `status`. PTY cases use the terminal contract below instead.
The default comparison is strict, including
whitespace and trailing newlines. Strings are compared as UTF-8 bytes.

This example is a strict replacement-shell fixture. It can be saved under
`tests/fixtures/example.json` and exercised with `/bin/sh` to check the fixture
itself; check the runtime subset before selecting it as a cshell expectation:

```json
{
  "version": 1,
  "name": "file-copy-example",
  "kind": "replacement",
  "cases": [
    {
      "name": "copy and report",
      "stdin": "cat seed.txt > result.txt\nmkdir output\nprintf 'fixture-ok\\n'\nexit 0\n",
      "setup": {"seed.txt": "seed contents\n"},
      "expect": {
        "stdout": "fixture-ok\n",
        "stderr": "",
        "status": 0,
        "files": {
          "result.txt": {"type": "file", "content": "seed contents\n"},
          "output": {"type": "directory"},
          "unwanted.txt": {"type": "absent"}
        }
      }
    }
  ]
}
```

```sh
make test TEST_TARGET= TEST_BINARY=/bin/sh TEST_SUITE=tests/fixtures/example.json
```

Optional case fields:

| Field | Meaning |
| --- | --- |
| `transport` | `pipe` (default) or `pty`; selects the case's input and output contract. |
| `args` | Array of arguments passed directly after the executable; no host shell expansion. |
| `env` | String-to-string overrides for the isolated environment; `HOME` and `TMPDIR` are reserved. |
| `setup` | Relative path-to-text mapping of files created before execution. |
| `expect.files` | Relative paths asserted as a file with exact `content`, a directory, or absent. |
| `platforms` | Allowed platform names, `linux` and/or `darwin`; requires a nonempty `skip_reason`. |
| `skip_reason` | Explanation shown when the current platform is excluded. |
| `timeout` | Per-case wall-clock limit, capped by the command-line limit. |
| `output_limit` | Per-case combined stdout/stderr or PTY byte limit, capped by the command-line limit. |

Use relative paths within the case directory for setup and filesystem assertions;
absolute paths, `..` traversal, and the reserved `.home` and `.tmp` trees are
invalid. Filesystem assertions do not follow symlinks. A symlink does not satisfy
a regular-file or directory assertion, and a
dangling symlink does not count as absent. Only declared paths are asserted; add
an `absent` expectation when unwanted output matters. File-content comparisons
are bounded, including when an output file is unexpectedly large.

Restrict platforms only for behavior that actually differs or is unavailable,
and explain why. For example, `"platforms": ["linux"], "skip_reason": "Requires a
Linux-specific helper"` runs on Linux and reports a reasoned skip on macOS. Do not
use platform skips to hide ordinary failures. Unexpected prompts fail exact
output comparison.

### Terminal fixtures

A PTY case requires `transport: "pty"` and a `steps` array instead of
`stdin`. The candidate starts as the leader of a new session with the PTY slave
as its controlling terminal and all three standard descriptors attached to it.
The terminal starts at 24 rows by 80 columns, with canonical input and terminal
signal processing enabled (`ICANON`, `ISIG`), echo disabled, and output
postprocessing disabled (`OPOST`). This prevents echoed input and newline
expansion from obscuring candidate output. A candidate can subsequently change
its terminal settings.

The terminal combines stdout and stderr into a single byte stream. Final
`expect` requires exact `output` and integer `status`, with optional `files`
using the same filesystem assertion contract as pipe cases. There is no prompt
stripping or output normalization for PTY cases.
An empty `steps` array simply captures output and waits for the candidate to exit.

The current startup fixture is:

```json
{
  "name": "terminal exit status",
  "transport": "pty",
  "steps": [
    {"expect": "$ "},
    {"foreground": "leader"},
    {"send": "exit 23\n"}
  ],
  "expect": {"output": "$ ", "status": 23}
}
```

Each step contains exactly one action:

| Action | Meaning |
| --- | --- |
| `{"expect": "text"}` | Wait for literal UTF-8 text after the previous match, then advance the match cursor past it. This is not a regular expression and does not discard captured output. |
| `{"send": "text\n"}` | Write UTF-8 bytes to the terminal master; canonical input normally requires a newline before the candidate can read a line. |
| `{"control": "C"}` | Send Ctrl-C. `{"control": "Z"}`, `{"control": "D"}`, and `{"control": "\\"}` send Ctrl-Z, Ctrl-D, and Ctrl-\ respectively. Terminal settings determine their effect. |
| `{"signal": "CONT"}` | Signal the terminal's current foreground process group. Supported names are `CONT`, `INT`, `TERM`, `HUP`, `KILL`, and `TSTP`, without a `SIG` prefix. |
| `{"foreground": "leader"}` | Assert that the candidate leader's process group is foreground, using the terminal's `tcgetpgrp` value. `other` asserts that a different group owns the foreground. |

Use an output wait as a handshake before sending the next action or checking
foreground ownership. All steps and process completion share one case timeout;
an `expect` does not restart it. Final output comparison still includes bytes
before, between, and after step matches, so unexpected output cannot be hidden by
a successful intermediate wait. An output limit applies throughout interaction.
Keep Ctrl-C/Ctrl-Z and foreground/background shell expectations in the tickets
that implement those shell features; current runtime fixtures cover prompts,
EOF, exit errors, and command status behavior.

## Isolation and limits

Every case runs in a fresh temporary working directory with fresh `HOME` and
`TMPDIR` directories. The environment begins with the platform's default `PATH`
and `LC_ALL=C`, `LANG=C`; the invoking user's environment is not inherited.
Explicit fixture `env` values are then applied, except `HOME` and `TMPDIR` cannot
be overridden. Suite files are limited to 2 MiB. This input bound is independent
of child output and file-size limits; its exact boundary is tested.

The runner streams both output channels and stops the case when their combined
byte limit is exceeded; PTY cases apply the same bound to their combined terminal
stream. The default wall-clock limit is five seconds and the
default output limit is 65,536 bytes. Per-case values may lower these limits but
cannot raise the selected command-line ceilings. Each candidate starts in a new
process group. Pipe cleanup kills that group after success or failure, including
descendants left behind by a candidate that exits early. PTY cleanup covers all
process groups still in the candidate's session, including stopped foreground
jobs, background groups, and descendants left after the leader exits. Terminal
descriptors are closed on success and failure. Final pipe cleanup and PTY
cleanup allow five seconds for group/session enumeration and killing, then a
separate one second to reap the
leader, even after snapshot failure. These budgets are separate from the case
timeout; failure to enumerate, kill or reap fails the case. PTY cleanup also
verifies that no live session members remain. CSH-054 adds controlled slow and
failed snapshot regressions, and uses a wakeup pipe in the Python terminal
signal helper so a buffered read cannot delay its signal observation.

The filesystem creation and parent-graph timeout tests also check that the
provider PID disappears. When the provider is a child of the shell, the system
may still be reaping it after the shell exits. These tests allow up to two
seconds for that separate check. A PID that remains visible, even as a zombie,
fails the test. See [CSH-148](tickets/CSH-148-parent-graph-cleanup.md).

PTY session discovery uses `/proc` on Linux and bounded `libproc` metadata
plus process-session queries on macOS. The Darwin helper enumerates PIDs with
`proc_listpids`, checks session ownership before reading short BSD status, and
revalidates membership. It does not spawn a system-wide `/bin/ps` subprocess.
Full PID buffers are retried within the deadline and 1 MiB bound; malformed or
denied metadata remains a failure. Only disappeared processes and zombies are
excluded. Both transports share the group-kill check: macOS can return
`EPERM` when a group contains only zombies, so that error is accepted only after
a fresh, bounded session snapshot proves there are no live members of the target
group. The pipe post-exit check allows up to one second for this snapshot. Other
permission errors, a live group, or a failed snapshot remain failures, including
after an otherwise successful exit. The macOS snapshot facilities must therefore
also be available when pipe cleanup encounters `EPERM`. See
[CSH-040](tickets/CSH-040-macos-harness-cleanup.md) for the original regression
evidence and [CSH-072 cleanup follow-up](evidence/csh-072/cleanup/README.md) for
the libproc implementation and native live/zombie checks.

Permission-test records additionally retain the leader PID, spawn/elapsed/cleanup
times and whether it was reaped. On a case timeout they attempt a 0.5-second
`ps` snapshot of that leader's state, wait channel and executable; snapshot
errors are retained separately from the candidate's streams. The five-second
permission-case deadline remains unchanged. The [CSH-071 chgrp triage](
evidence/csh-071-chgrp-timeout/README.md) records an unreproduced original stall
and the independent fix preventing group cleanup from exhausting the reap budget.

The candidate also receives POSIX resource limits: CPU time is limited to at most
the effective timeout rounded up plus one second, each file is limited to the larger
of 1 MiB or the output limit, open file descriptors are limited to 64, and core
dumps are disabled. Any lower inherited limits remain in force. These limits
complement the wall-clock and streaming-output checks; there is no portable
process-count or address-space cap.

This harness is not a security sandbox. Executables can access files outside the
temporary directory. Pipe descendants that deliberately leave their process
group, and PTY descendants that create a new session with `setsid`, are outside
the supported cleanup contract. Use trusted test programs and fixture inputs.
Docker adds a reproducible Linux environment, but does not replace native
platform testing.

## Docker tests

Install Docker with a running Linux container engine. A local C compiler
or Python installation is not needed for the Docker path.

From the repository root:

```sh
make docker-test
make docker-test-pty
```

This builds the test image from the current source files and runs the input,
lexer, parser, state, and value-expansion API checks and selected behavioral
suite inside it. `TEST_TARGET`,
`TEST_BINARY`, `TEST_SUITE`, `TEST_TIMEOUT`,
`TEST_OUTPUT_LIMIT`, and `TEST_CASE` select the same tests as the native target.
The build target is compiled using the container's Linux toolchain. Candidate
executables and suites must exist inside the image; host absolute paths are not
mounted, and custom fixture suites must be under `tests/` to be copied in.
`docker-test-pty` separately builds `PTY_TEST_TARGET` and runs the terminal suite,
forwarding `PTY_TEST_BINARY`, `PTY_TEST_SUITE`, and `PTY_TEST_CASE` along with the
shared timeout and output limit.

The harness allocates its own controlling PTY inside the container: the
`docker run -t` option is unnecessary. Linux requires an accessible `/dev/ptmx` and a usable
`devpts` mount at `/dev/pts`, as provided by the normal Docker environment. If
container restrictions prevent PTY allocation or acquiring a controlling
terminal, the affected PTY cases report capability-specific skips. This does not
skip unrelated pipe, input, lexer, parser, state, or value-expansion API tests,
and an entirely skipped selected suite still fails. Investigate container device/mount restrictions
instead of adding platform skips for ordinary test failures.

The image uses Debian Bookworm, GCC, GNU Make, and Python 3. Source is copied
into the image, so a host executable or host object files cannot affect the Linux
build. Uncommitted source edits are included. Tests run as a non-root user, and
the container is removed on exit.

Docker uses the engine's default platform (typically Linux arm64 on Apple Silicon,
Linux amd64 on Intel/AMD). The initial image build needs network access to fetch
the base image and Debian packages. The image is a development/test environment
rather than a release package; its release tag is fixed, while security updates
can change the resolved image and packages.

Additional commands:

```sh
make docker-build  # Build the image without running tests
make docker-shell  # Open /bin/sh in the built image for investigation
make docker-test DOCKER_IMAGE=cshell-test:experiment
docker run --rm --init cshell-test:local make test-harness
docker run --rm --init cshell-test:local make test-pty
```

The default image name is `cshell-test:local`; `DOCKER` overrides the Docker
command. The helpers use a source snapshot in the image, without mounting the
working directory. Run `make docker-test` again after edits to rebuild affected
layers. Changes made inside `make docker-shell` disappear when the container
exits.

Equivalent default Docker commands, which do not require host Make:

```sh
docker build --target development --tag cshell-test:local .
docker run --rm --init cshell-test:local
docker run --rm --init cshell-test:local make test-pty
```

For a clean refresh of the toolchain, use `docker build --target development --pull --no-cache --tag
cshell-test:local .`, then run the image. If Docker cannot connect to the daemon,
start Docker Desktop or the configured engine and check `docker info`. Build and
test failures propagate through `make docker-test` as a nonzero exit status.

## Continuous integration

[`.github/workflows/tests.yml`](../.github/workflows/tests.yml) builds and runs the
module API and controlled failure checks, default runtime pipe and PTY suites,
and harness self-tests on Ubuntu 24.04 with GCC and macOS 15 with Clang. Both native
jobs also run the full module and runtime suites under ASan/UBSan, including
input ownership and pipeline failures. A separate Ubuntu job builds and runs the
Docker Linux path, harness self-tests, and full ASan/UBSan suites in the image.
Failing builds, fixtures, or self-tests fail their jobs.

Hosted CI results establish only the checks actually run for that revision.
Keep native macOS validation alongside Docker: Linux containers do not validate
Darwin-specific terminal, signal, or library behavior.

## Conformance fixture planning

Before adding a behavioral case, find its stable requirement ID in the
[requirements matrix](posix-matrix.md) or [utility and option map](posix-utilities.md).
Follow the [evidence conventions](posix-evidence.md) for specification-derived
expectations, environment capture, allowed alternatives and reference comparisons.
The [smoke evidence map](posix-evidence.md#existing-smoke-evidence) records the
observations from its pinned prototype baseline; planned fixture IDs are not
passing tests. That historical suite was removed by CSH-039. Current runtime
and module API checks have their own linked ticket evidence.
CSH-017 and CSH-033 own behavioral harness formats and adapters. Planned shell
fixtures must select a runtime that supports their invocation modes.

## Growing the suite

- [CSH-016](tickets/CSH-016-input-and-invocation.md) and
  [CSH-004](tickets/CSH-004-lexer-and-words.md) cover replacement input/EOF and
  allocation safety; [CSH-019](tickets/CSH-019-simple-command-redirections.md)
  and [CSH-020](tickets/CSH-020-pipeline-lifecycle.md) cover child/descriptor
  failures and high-volume pipelines. The superseded legacy repair tickets
  remain defect history, not required implementation work.
- [CSH-003](tickets/CSH-003-invocation-and-test-harness.md) tracks shell invocation
  and behavioral coverage; its children extend strict replacement expectations.
- [CSH-033](tickets/CSH-033-pty-test-harness.md) provides the PTY transport and
  helper-based terminal tests. [CSH-034](tickets/CSH-034-job-control.md)
  and [CSH-035](tickets/CSH-035-traps-and-signal-semantics.md) add shell job-control
  and signal expectations under [CSH-011](tickets/CSH-011-signals-and-job-control.md).
- [CSH-012](tickets/CSH-012-conformance-and-portability.md) audits coverage and
  supported environments, including compiler/libc versions.

CSH-018 supplied strict runtime fixtures.
[CSH-039](tickets/CSH-039-legacy-retirement.md) makes those fixtures the native
and Docker defaults against `cshell`, removes prototype allowances and the
temporary runtime driver, and validates clean builds without legacy objects.

Add a fixture when a behavior is implemented and record which executable and
suite supplied the evidence. Do not turn a passing harness self-test or a
module check into a language-conformance claim.

## Execution API and sanitizer checks

`make test-execute` builds a replacement execution driver and focused API
fixtures. The driver parses complete commands, invokes the AST execution API, and
honors `exit_requested`; it is test infrastructure rather than the replacement
shell runtime. The checks cover command lookup and failure statuses, ordered
redirections, here-document delivery, parent builtin effects and descriptor
restoration, assignment environments, unsupported constructs, and owned-child waiting.
`tests/assignment_fixture.c` exercises resolved regular/special-builtin and function
handlers, nested temporary prefixes, unrelated state retention, copied states,
readonly errors in interactive/noninteractive contexts, and persistent versus
temporary assignment behavior on failure. These are dispatch contracts; the full
CSH-028 supplies function invocation; additional builtin implementations remain
separate work.

```sh
make test-execute
make clean
ASAN_OPTIONS=halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 make test-execute CC=clang CFLAGS='-std=c99 -Wall -Wextra -Wpedantic -Wshadow -Werror -DNDEBUG -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer' LDFLAGS='-fsanitize=address,undefined'
make docker-build TEST_TARGET=test-execute DOCKER_IMAGE=cshell-test:csh-019
docker run --rm --init cshell-test:csh-019 make test-execute
```

`make test` includes these checks on native and Docker paths. The test driver
links no legacy objects and needs no Flex. Parent API checks verify restoration
of descriptor flags and initially closed descriptors, including failure after
an earlier redirection succeeded. Prepared here-document checks cover embedded
NUL bytes. An unrelated child verifies that execution waits only for its own
child. The Python runner also checks large and multiple ordered here-documents,
exported environment snapshots, executable-format fallback, and rejection before
side effects.

`tests/execute_faults.c` compiles separate execution/redirection/state objects with
test-only wrappers. Assignment sweeps fail each allocation during selective saves,
batch application, and external environment preparation, checking atomic rollback
and cleanup. State fault fixtures also verify allocation-free selective restoration. It sweeps adapter, parent-dispatch, and external-launch allocation failures,
injects open, duplication, saved-descriptor, temporary-file, and fork failures,
and verifies interrupted waits retry the owned positive PID. Native CI includes
the focused execution target in its AddressSanitizer/UndefinedBehaviorSanitizer
matrix. Fixture assertions remain enabled with `-DNDEBUG`. See
[Simple-command execution](execution.md) for the bounded syntax and prepared-input
contracts.

## Pipeline API and sanitizer checks

`make test-pipeline` uses `build/tests/execute_fixture` with `tests/pipeline.py`,
plus `build/tests/pipeline_fixture` for ownership/status assertions and
`build/tests/execute_faults --pipeline` for deterministic failures. All candidates
link replacement modules only. The runner enforces process-group cleanup,
10-second behavior deadlines, 25-second API/fault deadlines, bounded output,
and a 64-descriptor resource limit. These checks join `make test`, Docker, and
native sanitizer CI without switching the default shell executable.

Coverage includes a 48-stage pipeline, an 8 MiB stream through four stages,
early consumer exit, missing/unexecutable commands, executable-format fallback,
ordered redirection overriding pipes, here-documents, closed stdin/stdout/stderr,
private-fd closure in every stage, default status/negation, and `cd`/`exit`
isolation. Unsupported later stages must reject the whole construct before
creating a file or launching a child.

The API fixture checks repeated execution, raw signal/exit statuses, categories,
last-status updates, and an unrelated exited child left for its owner. Fault
wrappers sweep preparation allocations and every pipe/fork/fcntl setup boundary,
including failure after long-lived stages launch. Each owned PID is verified
reaped and descriptor/allocation counts return to baseline. Child connection,
redirection open/duplication/save, here-document, and allocation failures are
injected at every stage; wait interruption and errors exercise retry/cancellation.

```sh
make test-execute test-pipeline
make clean
ASAN_OPTIONS=halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 make test-execute test-pipeline CC=clang CFLAGS='-std=c99 -Wall -Wextra -Wpedantic -Wshadow -Werror -DNDEBUG -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer' LDFLAGS='-fsanitize=address,undefined'
make docker-test DOCKER_IMAGE=cshell-test:csh-020
```

The external descriptor-observer helper remains uninstrumented for the same
macOS sanitizer-startup reason as the simple-command checks. Executor, state,
parser, API fixtures, and fault objects remain instrumented. See
[Pipeline lifecycle](execution.md#pipeline-lifecycle-and-stage-results) for the
synchronous ownership contract and the boundaries reserved for options/job control.

## Public-runtime expansion evidence

`make test-expansion` runs the 354 CSH-047 cases in `-c`, file and stdin modes.
They are also part of `make test`, including native and Docker CI and the
existing ASan/UBSan jobs. `tests/expansion_cases.py` contains exact scripts,
fields, statuses, diagnostics and filesystem assertions; the
[clause/condition map](expansion-evidence.md) distinguishes required cases from
project policies and API-only coverage. `make test-expand test-substitution
test-portability` supplies the related API, lifecycle and locale witnesses.
The generator derives login homes and signed-long width from the executing
host; generate suites where the binary runs, as with the Docker build.

## Value-expansion API and sanitizer checks

`make test-expand` builds independent expansion, arithmetic, and quote-decoder
fixtures and runs the value suites plus `make test-fields`. These check structured fields and
span provenance, state effects, lazy operands, explicit deferred substitutions,
integer boundaries, and allocation failures. `test-fields` adds counted, byte-exact
argument inspection, controlled temporary filename trees, context restrictions,
selected reference-shell comparisons, and allocation/I/O/interruption sweeps.
These fixtures do not claim command-capture or runtime integration behavior.

```sh
make test-expand
make clean
ASAN_OPTIONS=halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 make test-expand CC=clang CFLAGS='-std=c99 -Wall -Wextra -Wpedantic -Wshadow -Werror -DNDEBUG -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer' LDFLAGS='-fsanitize=address,undefined'
make docker-test DOCKER_IMAGE=cshell-test:csh-025
```

`make test` includes these suites on native and Docker paths. Native CI also
runs expansion/state sanitizer checks. Fault-only objects instrument expansion
and quote allocations together, arithmetic/state allocations together, and
field/pathname allocations and directory I/O together;
production objects contain no allocator hooks. All fixture checks stay active
with `-DNDEBUG`. The shared decoder's standalone target is
`build/tests/quote_fixture`, allowing parser reuse without linking the expansion
engine. See [Value expansion](value-expansions.md) for supported contexts,
locale/unspecified choices, ownership, and remaining integration requirements.

`make test-fields` builds `build/tests/fields_fixture` and
`build/tests/fields_faults` independently of the runtime entry point. `tests/fields.py`
creates temporary directory trees with whitespace, wildcard characters, dotfiles,
and symlinks, fixes the C locale for filename assertions, and inspects counts and
bytes. Selected UTF-8 API cases run when a UTF-8 locale is available. The fault
fixture fails each instrumented allocation and filesystem operation and
interrupts at successive callback points, including while a directory is open.
It checks cleared output, unchanged borrowed input/state, and zero outstanding
tracked allocations/streams. The same sanitizer command above includes these
checks; use `test-fields` alone for a focused run.

## State builtin checks

`make test-builtins` runs `tests/builtin_fixture.c` (state/status tables and prepared
special assignments) and `tests/builtins.py` (24 replacement execution cases).
It is included in `make test` and `make docker-test`. For sanitizer validation,
clean first and run `make test-builtins test-execute test-state` with the Clang
AddressSanitizer/UndefinedBehaviorSanitizer flags documented above.

## List, group, and background execution checks

`make test-context` runs `tests/contexts.py` against the public `cshell`,
`context_fixture` for owned PID/state/descriptor assertions,
`context_schedule` for a forced child-completes-before-launch-poll ordering, and
`execute_faults --context` for deterministic allocation, pipe, fork and wait
failures. It is included in `make test`, Docker tests and native sanitizer CI.

The behavioral suite covers list precedence/statuses, short-circuiting, state
and cwd isolation, nested redirection lifetimes, group pipeline stages carrying
8 MiB, background stdin overrides, and private descriptor exclusions. FIFO
rendezvous keep the shell alive until background output has been observed.
The API fixture uses pipe gates rather than timing assumptions to prove
asynchronous return, compares the helper's actual PID with the published
background identifier (including pipeline final stages), checks unrelated-child
ownership, and verifies reaping without changing shell status. Fault injection
checks EINTR retry, retained ownership after failed reaping, and partial-launch
cleanup for foreground and background group pipelines. The CSH-069 schedule
fixture checks legitimate early collection; a separate pipe-gated zombie checks
reaping at the next execution boundary without consuming an unrelated child's
status. Both API variants keep the existing 20-second bound. Unexpected waitid
failures print PID/errno; no sleep or timeout increase masks the original race.
[Before/after evidence and historical limits](evidence/csh-069/README.md) distinguish
the demonstrated fixture defect from the original H11 job's unrecorded errno.

```sh
make test-context
make clean
ASAN_OPTIONS=halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 make test-context CC=clang CFLAGS='-std=c99 -Wall -Wextra -Wpedantic -Wshadow -Werror -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer' LDFLAGS='-fsanitize=address,undefined'
make docker-test
```

These checks target the public executable after the CSH-039 cutover. They
establish list and process-context behavior. The CSH-026 suites below add
expansion integration, and CSH-034 adds job-control coverage. Full POSIX
verification remains separate work.

## Job-control checks

`make test-jobs` exercises runtime job ownership, retained statuses, idle
SIGCHLD reaping, interrupted waits, rapid pipeline exits, and controlled launch
failures. It also runs job builtins through command strings, files, and stdin.
The jobs API fixture gives each phase and each of its 150 rapid-exit pipelines
a five-second progress watchdog, with a 60-second outer runner bound. Timeout
diagnostics name the active phase. A deliberately stalled pipeline checks the
watchdog and descendant cleanup. This separates cumulative sanitizer/fork cost
from a stalled operation without reducing the iteration count.
`make test-jobs-pty` drives actual cshell jobs using the CSH-033 transport:
foreground signals, stopped pipelines, bg/fg, background terminal reads,
selectors, monitor changes, descriptor collisions, and saved terminal settings.
One case repeats 32 complete stop/bg/fg/Ctrl-C cycles with exact prompt and
foreground-group assertions under the existing five-second case bound.
A second PTY fixture injects process-group, terminal-transfer, mode-restoration,
and wait errors and checks the recovered shell group and resource ownership.

Both targets are included in the default native, Docker, and sanitizer paths.
The job helper has no sanitizer instrumentation so its terminal/descriptor
observations measure the launched process rather than sanitizer startup.
See [Job control](job-control.md) and [Traps and signals](traps-and-signals.md)
for the combined behavior. Harness timeouts bound all interactive scenarios; no job-control
claim follows from a helper-only test.

`make test-prompt` compiles only the main module with fault hooks that interrupt
and shorten prompt writes. Its exact primary/continuation transcript proves
that prompt output retries EINTR and partial writes before waiting for input.
It runs through `make test`, including the default Docker and sanitizer paths.
See [CSH-044](tickets/CSH-044-intermittent-bg-prompt.md) and
[CSH-045](tickets/CSH-045-jobs-fixture-timeout.md) for the failing observations
and fixes.

## Trap and signal checks

`tests/trap_cases.py` contributes cross-mode cases to `make test-runtime` and
`make test`. They cover EXIT and signal actions, listing/reinput, ignored and
reset dispositions, invalid conditions, function/eval/subshell/substitution
environments, foreground deferral, and interrupted wait status. The runtime
PTY suite adds idle and continuation Ctrl-C recovery, trapped INT, and hangup.
`make test-pty` and `make docker-test-pty` include these cases alongside the
existing job and terminal ownership checks. The strict runner terminates the
case's process session after a failure or timeout.

## Integrated substitutions and here-documents

CSH-026 adds `tests/substitution_cases.py` to the generated runtime suites.
`make test-runtime test-runtime-pty` checks exact output, diagnostics, status and
files across command strings, script files, stdin and terminal recovery. Cases
include nested dollar/backquote substitutions, captures up to 1 MiB (larger than
pipe capacity), an expanded 512 KiB here-document, trailing-newline removal,
IFS/globbing, scalar assignments/redirections, declaration operands, shared
parameter-pattern encoding, state/cwd isolation and failure timing.

`make test-substitution` runs `tests/substitution_fixture.c` and the execution
fault binary through a bounded Python runner in temporary directories. It checks
unrelated child ownership, repeated captures, all initially closed standard-fd
combinations, word rollback, API-supplied nounset/noglob/interactive options,
parent descriptor counts, and injected allocation/pipe/fcntl/fork/read/wait
failures. Capture failures drain or close output and reap the owned child.
The option flags exercise state APIs; CSH-032 adds runtime `set -u`/`set -f`
and other option parsing/effects through `make test-options`.

Both suites are in `make test`, so the normal native, Docker and sanitizer CI
paths cover them. For a focused sanitizer run:

```sh
make clean
ASAN_OPTIONS=halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 make -j2 \
  test-substitution test-runtime test-runtime-pty test-expand test-pipeline \
  CFLAGS='-std=c99 -Wall -Wextra -Wpedantic -Wshadow -Werror -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer' \
  LDFLAGS='-fsanitize=address,undefined'
```

The runtime harness's file-size limit is at least 1 MiB; generated here-document
fixtures stay below it because the redirection implementation uses an unlinked
temporary file. The 1 MiB substitution cases inspect the captured length instead
of passing the entire value as an external argument or printing it to the
bounded output file.

## Control-flow and function execution

`make test-control` runs control-flow fixtures in command-string, script-file,
and stdin modes, plus allocation-failure sweeps through function calls, retained
definitions, loops, case, and nested redirects. It is included in `make test`,
Docker tests, and sanitizer CI. See [Control flow and functions](control-flow.md)
for observable behavior and ownership checks.

## Evaluation and utility builtin checks

`make test-evaluation` selects CSH-031 cross-mode and interactive invocation
fixtures. `make test` includes them in the full runtime suite. `make test-control`
also sweeps allocation failures in nested eval/dot, read, getopts and hash, with
parameter, descriptor and allocation restoration assertions. The terminal suite
adds read continuation prompts, eval error recovery and `command` foreground
interruption. See [Evaluation builtins](evaluation-builtins.md) for supported
behavior, explicit host dependencies and profile boundaries.

## Shell options

`make test-options` checks invocation and runtime option behavior with explicit
stdout/stderr/status/filesystem expectations in all three input modes.
`make test-runtime-pty` adds interactive EOF, monitor defaults and overrides,
nounset recovery and noexec. These suites are included in `make test` and
`make test-pty`, including Docker and sanitizer runs. See
[Shell options](shell-options.md) for the requirement mapping and permitted
choices; fixture sources are `tests/option_cases.py` and `tests/runtime_cases.py`.

## Invocation and syntax evidence

`make test-syntax` runs the CSH-046 cross-mode syntax/alias cases plus
`tests/invocation.py` against public `cshell`. `make test-invocation` selects
only the process-level invocation probes. Both join `make test`: syntax cases
are included in the generated runtime suite, and invocation probes run as a
dependency. The [clause/condition map](invocation-syntax-evidence.md) names exact
assertions, policies, module-only evidence and remaining limitations.

Invocation probes cover custom argv[0], standalone dash, non-executable paths,
PATH-only negative lookup, binary data after a parsed prefix, terminal detection
and O_NONBLOCK during utility reads and after completion in all input modes.
They preserve resource/time/output limits and session cleanup. The two unequal
identity cases require Linux root; ordinary native/container runs print scoped
skips. Run them explicitly with `docker run --rm --init --user 0 IMAGE python3
tests/invocation.py ./cshell`. This changes credentials only in test children;
no setuid executable is installed. The Docker CI job runs this separate root
probe after the unprivileged suite. Root results do not replace unprivileged
permission/error testing.

## CSH-050 jobs and signal evidence

The [clause map](jobs-signals-evidence.md) identifies exact runtime, PTY and API
assertions and residual requirements. `make test-jobs` also invokes `/bin/kill`;
the Docker image installs Debian `procps` explicitly. Native hosts must supply
that external executable. Its signal-number listing and TERM delivery are
tested separately from the builtin. Debian procps 4.0.2 fails the separate
`/bin/kill -l 143` audit probe; [CSH-052](tickets/CSH-052-host-utility-evidence.md)
owns that host gap. It is not counted as a passing status-mapping assertion.

## Shell state and builtin clause evidence

`make test-state-builtins` runs CSH-048's 372 exact cross-mode cases, 102 runtime
edge/fault checks on the recorded non-root hosts, plus 36 predicate observations for times, limits, listing order and hash invariants.
The exact cases also run in the default runtime suite; predicate observations
and edge checks are prerequisites of `make test`. `make test-state-edges` selects
startup allocation sweeps, syscall faults, permissions, long paths and non-C
collation. Its public-entry fault binary is separately linked; no production
fault hooks are installed. Each injected run verifies its selected path was
reached. Permission checks report scoped skips on root hosts. Two additional
PTY cases check literal PS2 and raw-read suppression. See the [clause map](state-builtin-evidence.md)
for reused tests, source conditions, policies, native/Docker identities and
remaining evidence gaps. Resource limits are changed only in disposable
processes. The helper reports host `getrlimit` state and burns bounded CPU for
child accounting; it does not invoke a reference shell. `times` predicates
check format and monotonicity rather than machine-dependent exact CPU totals.

## Execution clause evidence

`make test-execution-evidence` runs the 248 CSH-049 cases generated by
`tests/execution_cases.py` through the shared bounded runner. They also run in
the default runtime suite (`make test`), Docker and existing sanitizer CI.
The [clause map](execution-evidence.md) distinguishes required assertions from
implementation choices and links existing API, control, PTY, locale and offset
evidence. `make test-execute test-pipeline test-context test-control
 test-redirection-offset test-portability` retains the focused module paths.

`tests/fixtures/execution-known-gaps.json` is a separate strict reproducer for
[CSH-055](tickets/CSH-055-execution-contract-gaps.md); it currently **fails**. Run
`python3 tests/smoke.py ./cshell --suite tests/fixtures/execution-known-gaps.json`
to observe it. It is not part of the passing default suite and its required
expected output must not be changed to match the defect.

## Base option evidence grid

`make test-options` runs the existing option witnesses plus the CSH-051
[entry/state/environment grid](shell-option-evidence.md). The same cases run
in `make test`; interactive choices run in `make test-pty`. Generated runtime
JSON uses compact serialization. Integrating CSH-047/048/049/051 exceeded the
former 1 MiB suite limit with long worktree helper paths, so the input bound is
now 2 MiB; child resource limits and assertions are unchanged. The Python source
fixtures and archived suite snapshots retain all exact names and assertions.

## Host utility integration evidence

`make test-host-utilities` (included in `make test`) runs the CSH-052 host and
intrinsic lookup suite in command-string, file and stdin modes, plus a controlling
PTY stty roundtrip. It writes `build/tests/host-utilities-results.json`, including
resolved executable hashes/package identities, scripts, exact byte expectations,
status predicates, filesystem effects and observed results. See the
[clause map](host-utility-evidence.md) for the 21 explicitly scoped host names
and the distinction between shell dispatch and external utility semantics.

Known host defects appear as `GAP`, not passes. Unknown signatures fail. To make
all unmet requirements fatal, run:

```sh
python3 tests/host_utilities.py ./cshell build/tests/host_utility_helper --strict-gaps
```

The known Debian ed absence, kill and printf defects, and macOS test timestamp
defects remain [CSH-056](tickets/CSH-056-host-contract-gaps.md) limitations.
The suite requires C locale; it does not skip or claim non-C locale conditions.
Its only PTY case uses the shared runner's controlled terminal and bounded
cleanup. An unavailable PTY fails setup rather than pretending that stty passed.
Normal evidence and sanitizer results are retained in [CSH-052 artifacts](evidence/csh-052/README.md).
Sanitizer builds automatically pass `--sanitizer` from the Makefile's LDFLAGS;
that option places halt-on-error settings in each actual child environment,
and disables LeakSanitizer on Linux. It is ASan/UBSan evidence, not Linux leak
scanning evidence. The observer helper is deliberately unsanitized so startup
does not change the descriptors or resource state it measures.

## Qualified host utilities (CSH-056)

`make test-host-utilities` retains stock-host observations.
`make test-host-profile` builds the opt-in [host profile](../tools/host-profile/README.md),
runs the same assertions with `--strict-gaps`, and adds residual condition cases.
It requires ed/BusyBox on Debian/Ubuntu and Homebrew coreutils on macOS.
The [condition map](host-contract-profile.md) lists exact assertions and
capability limitations, including optional stat-only block-device witnesses.

`CSH_TEST_PATH` explicitly replaces the otherwise isolated runner PATH. Use
`CSH_TEST_PATH="$PWD/build/host-profile/bin:$(getconf PATH)" make test-runtime test-pty`
after profile changes. Individual fixture environment overrides still take
precedence. The production shell receives no special profile logic.
The runner's `--path` selects and inventories the same PATH used in its child
shells; `--echo-policy` must match a documented Apple/GNU selection.

### CSH-050 combined jobs, signals and traps

`make test-jobs-signals` runs the jobs/API/fault/retention checks, trap and signal
suites, job notification/PTY checks, and runtime PTY cases. Run it serially for
evidence collection; `-j` permits concurrent suites and can add PTY/process
snapshot load. It uses the same bounded runners and assertions as the full
suite, with no retries or relaxed deadlines.

`make test-traps` now includes `test-trap-runtime`, which materializes
`build/tests/traps.json` directly from the existing runtime case definitions.
It selects the `traps: `, `exit `, `signal `, `subshell exit ` and `brace exit `
name prefixes, preserving every selected input and expectation in string,
file and stdin modes. This retains the original CSH-050 trap/EXIT assertions
in focused runs; previously they ran only through `test-runtime`/`test`.
The selected invalid exit operands remain policy witnesses, not portable
requirements. Terminal trap cases remain in `test-runtime-pty`.

The [current evidence record](evidence/csh-050/README.md) distinguishes integrated
follow-up coverage, fresh runs and unresolved dependencies. `test-harness` and
the stock/qualified external utility audits remain separate validation commands.

### CSH-050 partial job-signal failures

`make test-kill-job-state` runs 14 deterministic module cases and is included
in `test-jobs`, `test-jobs-signals`, and `test`. Two real children first stop
with SIGSTOP; `waitid(WSTOPPED | WNOWAIT)` and the job manager establish their
stopped state. Cases cross CONT/KILL with grouped/ungrouped delivery, an invalid
job operand before/after a valid job, and interposed EPERM for the group or one
pipeline stage. Only the EPERM response is simulated. Successful signals reach
owned children. No terminal or extra identity is required.

Each case asserts immediate per-stage stopped flags, aggregate nonzero status,
exact diagnostics, subsequent final-stage wait status and complete reaping.
The children wait on pipes; no delay establishes their state. A four-second
helper alarm and the ordinary five-second runner deadline bound each case.
The [acceptance review](evidence/csh-050-acceptance/README.md) retains the eight
failing-before observations separately from final validation.

### CSH-054 signal contracts

`make test-traps` also runs `tests/signal_contracts.py` in all three input modes
and explicit interactive command-string cases, plus `tests/wait_handshake.py`
against `build/tests/wait_handshake`. The latter links the normal runtime with
only jobs.c's sigsuspend call interposed; it checks the blocked mask, queues
selected signals, and invokes the real sigsuspend. It is test-only scheduling
evidence, not a production environment switch. [Exact assertions and remaining
owners](jobs-signals-evidence.md#csh-054) distinguish the two binaries.

## Residual execution contracts

`make test-execution-contracts` runs CSH-055's public-runtime inherited descriptor
and injected command-read error witnesses. It is included in `make test` and
`make test-execution-evidence`. The fault binary compiles only input.c with a
read wrapper; all other objects, including main, are the ordinary runtime.
The [contract map](execution-contracts.md) identifies exact assertions, source
alternatives, bounds, environments, and sanitizer handling for closed descriptors.

### CSH-057 job lifecycle boundaries

`make test-jobs` includes `test-job-retention`; `make test-jobs-pty` includes
`test-job-notifications`. Both are included in the full suites and existing CI.
The [exact requirement map](jobs-signals-evidence.md#csh-057) distinguishes
public PTY cases from the controlled API fixture in `tests/jobs_lifecycle.c`.
Only that fixture's jobs object substitutes `_SC_CHILD_MAX` (32 and unknown,
falling back to 256); the public runtime keeps the host limit. It uses real
sequential children and retains one running and one stopped record while
checking eviction. Each progress phase has a five-second alarm and retention
has a 120-second outer bound. The [budget repair](evidence/csh-057-retention-budget/README.md)
retains a hosted failure where short run/reap operations accumulated to 60
seconds. Flushed capacity/round/completion checkpoints
localize a timeout without changing those limits. Pipe timeouts report when
output last arrived; PTY timeouts report the last completed step and elapsed
time without advancement. Long output mismatches retain a bounded prefix and
tail so late runtime diagnostics remain visible. These observations do not
automatically classify a timeout as load. Notification scenarios have ten-second phase
alarms, a five-second foreground-child alarm, and a 30-second outer bound.

Notification correctness uses pipes, kernel stop status with WNOWAIT, and the
ESRCH reaping predicate, never elapsed delays. A launch barrier prevents fast
foreground test children from exiting before group assignment. Assertion
messages retain a separate diagnostic descriptor while stdout/stderr are
captured. The normal bounded session teardown still applies. Public compound
resume cases wait for a SIGCONT-handler readiness message before sending a
second stop signal. See the [run record](evidence/csh-057/README.md) for the
failed-before and loaded fixture-race observations and their fixes.

The [formal retention disposition](evidence/csh-057-retention-disposition/README.md)
retains one unknown-cause historical hosted timeout while allowing scoped
CSH-057 completion. It grants no test allowance: any new retention timeout,
unexpected termination, sanitizer, status, ownership or cleanup failure remains
a failure and reopens [CSH-057 / #99](tickets/CSH-057-job-lifecycle-boundaries.md).
Preserve its source and logs before rerunning; a successful retry does not erase it.
The [2026-09-29 recurrence investigation](evidence/csh-057-retention-recurrence/README.md)
retains a new macOS sanitizer timeout with 448 completed fill iterations and
last output received at 58.721 seconds. It distinguishes aggregate deadline
exhaustion from the still-unconfirmed reason for that elapsed time. CSH-057 is
reopened at that stage; neither deadline changed in that investigation. The
[new failure-time trace](evidence/csh-057-retention-budget/README.md) now supports
a 120-second aggregate budget while retaining five-second phase alarms.

`make test-job-retention` now runs the original fixture and exact oracle through
`tests/retention_diagnostics.py`. It retains each attempt under
`build/retention-diagnostics/retention-*`: binary/platform/CI identity, the
actual result, a bounded file-backed JSONL trace, and a watcher report with any
stack samples. `CSH_RETENTION_TRACE` enables the test-only C observer. Its
`CLOCK_MONOTONIC` records identify capacity, round, item and PID at fork,
run/reap, wait, foreground, overflow and cleanup boundaries. Only the lifecycle
fixture links the fork wrapper; production executor objects are unchanged.
Children emit one entry record and close the trace descriptor before proceeding.

Each trace record queries the actual SIGALRM mask, pending state, disposition
and remaining `ITIMER_REAL`. The observer preserves errno and never changes a
mask, disposition or alarm. These are observations at recorded boundaries;
an alarm state reported for a later stall is explicitly last-known state.
Trace writes are unbuffered and capped below the runner's existing file limit,
with truncation reported as a diagnostic failure. Timing includes observer cost.

An independent watcher samples the fixture root and at most one recorded child
whose session ownership is verified. It triggers after two seconds in an
individual operation, at 117 seconds of case time, or when the last observed
timer projects expiry within the 2.5-second sampling budget plus 0.2 seconds.
The two samplers run concurrently within that bounded budget; the
120-second case deadline and five-second phase alarms continue independently.
Sampling failures and unsupported sampling remain explicit evidence. No signal
handler is installed to collect alarm state, and sampling cannot turn a failed
case into a pass. `make test-retention-diagnostics` checks observer invariants;
its real stalled-child and inherited blocked-alarm controls retain their
expected failures. Harness regressions separately check sampler cleanup,
output bounds and ownership.

The [diagnostic capture review](evidence/csh-057-retention-diagnostics/README.md)
records this capability and its validation before the later budget repair.
The normal review retained 94 passing harness checks, 148 passing jobs
cases and 30 passing public jobs PTY cases, followed by a five-second timeout
in the unchanged terminal fault fixture. A separate full normal run stopped
in the CSH-058 QUIT probe. The later
[terminal investigation](evidence/csh-057-terminal-crash-notification/README.md)
reproduces an inherited Mach crash-receiver dependency and isolates the
fixture's deliberate SIGQUIT child from it. The exact historical receiver
remains unknown under CSH-057 / #99; the signal probe belongs to CSH-058 / #100.
Consult the original evidence for its sanitizer results and process observations;
neither historical failure is erased by a later pass.

The [foreground-resume follow-up](evidence/csh-057-pty-fix/README.md) extends the
existing terminal fault fixture with a synchronized exit-before-SIGCONT case,
portable EPERM/ESRCH branches and rejection for a stopped live child. Its
readiness pipe retries EINTR; WNOWAIT confirms exit/stop without consuming the
job manager's status. The existing five-second PTY limit and ten-second fault
alarm remain unchanged. The unchanged public 32-cycle case can be repeated
with `python3 docs/evidence/csh-057-pty-fix/repeat_pty.py`.

The [PTY teardown and timing follow-up](evidence/csh-057-pty-teardown/README.md)
reproduces Darwin exit waiting for unread terminal output after SIGKILL.
Cleanup now consumes and closes the master after owned-group teardown and
before the unchanged one-second leader reap. It preserves captured output and
all earlier failures. A pipe-synchronized queued-output regression retains an
extra slave reference to expose the old drain/reap dependency deterministically.

The 32-cycle repeated-resume fixture has a ten-second aggregate budget; its
419 steps, exact output, status 130 and foreground checks are unchanged. The
other 29 public jobs PTY cases explicitly retain five seconds. `test-jobs-pty`
passes a ten-second runner ceiling; custom smoke invocations still impose the
minimum of their CLI ceiling and each case budget. Whole-case timeouts remain
failures, including deliberate slow controls. The native CI job has a separate
60-minute aggregate limit because both previous 45-minute jobs were cancelled
while still passing cases; no other case deadline changes.

`make test-job-crash-notification` is included in `test-jobs` and hence `make
test`. On macOS it holds a controlled inherited task `EXC_CRASH` request,
verifies that SIGKILL cannot complete the already-started exit until the reply,
then checks that the test helper removes that dependency while preserving
SIGQUIT termination. All owned requests, Mach rights and children have bounded
cleanup. Other platforms explicitly report this Mac-specific control as
unavailable; their existing jobs/terminal fixtures still run. The helper is
called only in the fault fixture's deliberate SIGQUIT child. It clears no
production process's port and changes no POSIX disposition, mask, oracle or
timeout. Host/thread fallback and corpse reporting remain possible.

## Signal edge evidence (CSH-058)

`make test-signal-edges` is included in `make test-traps` and `make test`.
`tests/signal_edges.py` drives the C API/disposition helper and the public
executable with five-second case bounds. It covers the inherited disposition
matrix, reset and delivery in forked environments, host trap listing errors,
isolated group delivery, and selected/no-operand waits in all three input modes.
The permission helper interposes only jobs.c's kill syscall, forces EPERM on
synthetic operands, and then delivers USR1 to itself to assert continuation.
It does not probe arbitrary PIDs or require privileged identities.

The unmodified executable's wait marker is emitted by builtin `trap -p`, after
launching a child held on a FIFO. Linux observes `/proc/PID/wchan` sigsuspend;
macOS observes interruptible sleep after the builtin-only marker path. There
are no external commands or other blocking operations between that marker and
wait. Signal delivery must then produce the exact action/wait status, retained
second status 23, and consumed third status 127. Poll intervals are only pacing;
an elapsed delay never counts as a blocked-wait observation. Unsupported or
unobservable hosts fail the evidence check instead of silently passing.
See the [assertion map](jobs-signals-evidence.md#csh-058) and
[run record](evidence/csh-058/README.md) for scope and platform identities.

For this fork-heavy matrix, run address/undefined-behavior instrumentation with
`ASAN_OPTIONS=halt_on_error=1:detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1`.
The signal driver forwards these options (and MallocNanoZone) into its controlled
environment. This is ASan/UBSan evidence, not LeakSanitizer evidence; leak scanning
at every helper/shell exit can dominate the per-case deadline in Linux containers.
CI uses the same explicit setting and budgets 60 minutes for native jobs and
30 for Docker, retaining the five-second signal-case bounds. The launch helper
cancels its own watchdog before exec; it does not add a pending ALRM to cshell.


### CSH-059 host capability evidence

`make test-host-profile` includes `tests/host_capability_cases.py`: binary printf,
UTF-8, finite argument/format sizes, private files/trees and host failure cases.
`tests/host_capability_limits.py` records residual conditions with source,
environment, executable identity, reason and next owner. These limitations are
separate from failing assertions and exact stock-host `GAP` signatures; strict
profile gaps still fail the command.

The result JSON distinguishes parent system queries, actual soft/hard child
resource limits, fixture-filesystem queries and bounded successful operations.
See [the condition map](host-contract-profile.md) and
[CSH-059 reproduction/evidence](evidence/csh-059/README.md) for native, non-root
Docker/block-node and sanitizer commands. No block node is opened.

### CSH-060 controlled host environments

`make test-host-profile` now builds the test-only printf allocation helper and
runs `tests/host_environment_cases.py`. Native and Docker assertions cover
bounded format/failure, available German/GB18030 locale, oversized exec,
file-limit and prompt conditions; all existing binary regressions remain strict.

Linux root can explicitly select `HOST_PROFILE_FLAGS=--controlled-identities`
for disposable ACL, unequal-ID owner/group, cross-user chmod and stat-only
private-device fixtures. Run the normal suite as non-root with an explicit
block node separately. The combined unequal-ID ACL grant has a separate strict
`--unequal-acl` reproducer that fails on the recorded Debian 12 host; it is not
an allowance in the passing subset. Missing environments remain limitations.

Use `--echo-policy busybox-fancy` only with an explicitly selected configured
BusyBox echo executable. No output-based policy detection is performed.
[CSH-060 evidence](evidence/csh-060/README.md) records commands, results, exact
identities and the new ACL failure; [CSH-061](tickets/CSH-061-host-environment-residuals.md)
owns every remaining condition. Neither parent utility families nor CSH-012
are promoted by these results.


## Residual execution and redirection boundaries

`make test-execution-evidence` includes the 883-case runtime selection, the 51
CSH-055 descriptor/read probes, and `make test-redirection-edges` (204 controlled
public-main cases). All are also selected by `make test`, Docker and sanitizer CI.
The [residual map](execution-residuals.md) describes the semantic partitions,
exact assertions, input modes and distinction between real filesystem behavior
and injected syscall errors. The fault executable instruments only redirect.c;
production cshell has no added test hooks. No deadlines or expected results in
existing tests change.

### CSH-062 filesystem and multiple-identity host checks

The controlled host profile adds multiple named users and two supplementary
groups, with read/write/execute, inheritance, precedence and mask controls.
`--unequal-acl` keeps grants strict under unequal real/effective IDs.
`--fixture-root /fixtures` places private fixtures and filesystem queries on an
explicitly supplied disposable filesystem. Failed setup records are failures,
including the actual command/status/diagnostic, and do not erase the run record.

Use `docker build --target development --build-arg BASE_IMAGE=debian:trixie-slim` for the updated
vendor scope; the default base remains Debian 12. [CSH-062 evidence](evidence/csh-062/README.md)
contains complete native, overlay, ext4-volume, unsupported-tmpfs, BusyBox and
sanitizer commands/results. [CSH-063](tickets/CSH-063-host-platform-residual-qualification.md)
owns the individually retained residuals, including absent privileged Darwin.


### CSH-063 owner selection and creation-mode checks

The controlled profile adds 144 ACL cases (432 string/file/stdin assertions):
owner precedence, owning-group permissions, denial without falling back to other,
owner/other permissions outside the mask, and default ACL creation with modes
0700 and 0777. Each test/bracket predicate has an independent actual operation.
Numeric ACL contents and ownership are checked before utility invocation.

`--unequal-acl` also tests these cases under unequal real/effective IDs; neither
false grants nor rejected grants are allowances. Setup errors and timeouts keep
command/status/diagnostic and mount identity in failed records. Qualification
JSON embeds the current source-file hashes, independently of executable hashes.
The Docker image includes its Dockerfile for that source inventory.

[CSH-063 evidence](evidence/csh-063/README.md) records native, Debian 13 and newer
Debian sid profiles, runtime/PTY integration, strict vendor failures and unsupported
tmpfs/host-bind fixtures. [CSH-064](tickets/CSH-064-host-platform-external-prerequisites.md)
owns the individually retained residuals; no parent utility is promoted.

### Interactive parser recovery (CSH-065)

`tests/parser_recovery_cases.py` contributes exact string/file/forced-stdin
assertions to the default runtime and syntax suites, and a controlling-terminal
case to the default PTY suite. Run `make test-runtime test-parser test-pty`;
`make test` also includes the new public read-failure controls through
`test-execution-contracts`. [The invocation map](invocation-syntax-evidence.md#interactive-parser-recovery)
records covered boundaries and [the ticket](tickets/CSH-065-interactive-parser-recovery.md)
records platform and sanitizer validation.

## Nesting and native stack resources (CSH-066)

`make test-nesting` (included in `make test`) runs API cleanup/rollback checks
and 42 finite public-runtime witnesses, with commands, script files and stdin.
It compares the same 192-brace input under 256 KiB and 8 MiB native stack limits,
checks function/eval exhaustion and dot descriptor exhaustion, and exercises
a 12,000-level plan with a 256 KiB stack. The normal `test-invocation` checks
brace depths 127, 128 and 129 in all three input modes. Parser, expansion and
execution allocation-fault fixtures remain separate and include deep partial
ownership checks.

The nesting runner budgets 30 seconds, 64 KiB of output, and up to 1,024
descriptors per child (dot recursion retains an input descriptor per source).
Its explicit exhaustion case lowers the descriptor budget to 64. It kills and
reaps each process group after every test. The resource API fixture injects
`EINTR` after the first physical line of a 192-brace command, then checks cleanup.
These depth samples do not prove unlimited capacity. See the
[nesting resource contract](nesting-resources.md).

Run the same target with the documented ASan/UBSan flags. The stack helper uses
a native frame address, so ASan fake-stack addresses cannot bypass its bounds.
Linux stack queries use `pthread_getattr_np`; macOS uses the native pthread
stack address and size APIs. Building with Clang or GCC and `-pthread` is required.

## Shell locale/pathname qualification

`make test-locale-pathname` runs CSH-067's public three-mode witnesses and
separately labeled instrumented directory-read failures. It is included in
`make test-portability` and therefore normal and sanitizer CI. The JSON record
at `build/tests/locale-pathname-results.json` retains raw source/output hex,
credentials, locale names/definition hashes, filesystem mount and binary hashes.
`tests/smoke.py` accepts byte stdin for these internal (non-JSON) fixtures, with
the same output/deadline/process-group bounds as ordinary cases.

Linux CI and Docker provision the supplied `tests/locales/csh_067` definition
as `csh_067.UTF-8` and `ja_JP.EUC-JP`. On a Linux host with glibc locale sources:

```sh
sudo localedef -i tests/locales/csh_067 -f UTF-8 csh_067.UTF-8
sudo localedef -i ja_JP -f EUC-JP ja_JP.EUC-JP
make test-portability test-fields test-harness
```

Missing locales, catalogs, raw filename support or enforcing credentials remain
explicit skips owned by CSH-067. The instrumented runtime replaces only
`pathname.c` directory calls; it is not an actual failing-filesystem witness.
See the [finite qualification map](locale-pathname-qualification.md) and
[run records](evidence/csh-067/README.md).

## Complete host contract inventory

`make test-host-inventory` validates the current contract ownership overlay in
`tests/host_contracts.json` against the complete normative utility inventory and
retained CSH-064 condition IDs. It runs in `make test` and `make test-host-profile`.
It rejects missing/duplicate contracts, closed or missing owners, stale Markdown
rows and unassigned conditional prerequisite reports. Regression checks exercise
these failure cases and the runner's emitted ownership without invoking utilities.
This is an accounting check, not a conformance suite. See the
[current individual contracts](host-system-inventory.md#current-contract-ownership).

## CSH-072 filesystem providers

`make test-host-filesystem` runs isolated direct-exec and public-runtime cases.
`make test-host-filesystem-audit` additionally requires the new pathname contracts
and retains stock-provider failures. `make test-host-profile` includes the strict
audit using its repaired selected providers. See the [assertion and boundary
map](host-filesystem-evidence.md) and [retained evidence](evidence/csh-072/README.md).
Linux setup additionally requires `file` and `pax`; Docker and CI provision both.

## CSH-080 filesystem contracts

`make test-host-profile` includes CSH-080 ordinary filesystem witnesses and
`make test-host-filesystem-allocation`. The latter injects checked call-site
ENOMEM into a test-only build of the local pathname providers. Use
`python3 tests/host_filesystem.py ./cshell --remaining-only --path "$PWD/build/host-profile/bin:$(getconf PATH)" --record build/tests/remaining.json`
for the 60 new ordinary cases. Selected profiles allow no gaps.
`make test-host-filesystem-audit` uses stock providers and must preserve its
nonzero result; `make test-host-filesystem-provider-audit` verifies the selected
traversal/archive/kernel-I/O subset. For the corresponding strict stock subset,
run `tests/host_filesystem.py` with `--extended-only --provider-audit` and no PATH
override. These are distinct from test-only allocation controls and unavailable
privileged filesystem environments. See [evidence](evidence/csh-080/README.md).

### CSH-084 private filesystem residual environments

`make test-host-filesystem-residual` requires the selected host profile and an
unprivileged fixture identity. It runs private search-denial, authored magic,
opaque symlink-byte and stdout-fault cases in direct/string/file/stdin modes.
`make test-host-profile` includes them; `make test-host-inventory` runs their
setup/error/timeout regressions. Root or ineffective permission bits fail setup.
See [the exact scope and cleanup contract](host-filesystem-evidence.md#csh-084-residual-environments).

### Private filesystem graphs and subsecond timestamps (CSH-085)

`make test-host-filesystem-isolated` selects the 28 private graph, numeric magic
and timestamp cases also required by `make test-host-profile`. It records
`build/tests/host-filesystem-isolated.json`, including pre-exec allocation/inode
measurements or timestamp capability probes, exact results and cleanup. Run as
an unprivileged identity on native macOS and Linux. No mounts or elevated
provisioning are needed. Setup failures and timeouts fail the run; the test does
not fill any filesystem. `make test-host-inventory` includes malformed-output,
partial-setup, timestamp precision and timeout cleanup harness regressions.

## CSH-086 owned-terminal overwrite decisions

`make test-host-filesystem-interactive` runs 39 CSH-086 owned-PTY assertions
for cp/mv decisions and option precedence, also required by `test-host-profile`.
The profile now builds a pinned, locally repaired GNU cp offline from a vendored
archive; initial profile builds take longer. [CSH-086 evidence](evidence/csh-086/README.md)
records native/Linux commands, stock failures and terminal cleanup regressions.

## CSH-087 operand and recursive decisions

`make test-host-filesystem-decisions` runs 22 cases / 68 assertions, also included
in `make test-host-profile`. Twenty cases use owned PTYs with separately
captured stdout: cp/mv two-operand yes/no combinations and continuation past a
missing middle operand, cp recursive overwrites, rm descent/final-removal
choices, symlink non-traversal and last -f/-i precedence. Two same-device mv
directory replacement cases run in direct/string/file/stdin modes.

Every terminal response waits for its target and question mark. The complete
stderr transcript must match the authored order, and source/destination bytes
and removals must match independent effects. Single-child trees avoid assuming
filesystem enumeration order. `make test-host-inventory` includes transcript,
continuation-effect, partial-setup and mid-interaction timeout regressions.
See [CSH-087 evidence](evidence/csh-087/README.md); other environments remain
individually assigned to [CSH-088](tickets/CSH-088-filesystem-remaining-environments.md).

## CSH-088 measured filesystem metadata

Run `make test-host-filesystem-metadata` for 16 cases / 64 assertions using
private metadata and exact timestamp environments. The full selected host
profile and stock filesystem audit include these cases automatically.
`make test-host-inventory` also checks the oracles, timestamp readback failures,
partial setup and process/fixture cleanup after timeouts in all four modes.
See [CSH-088 evidence](evidence/csh-088/README.md) for commands and limits.

## CSH-089 declined children and nested recursive decisions

`make test-host-filesystem-recursive` adds ten cases / 30 U-034/U-040
assertions using direct provider exec and cshell command-string/script-file
modes on owned C-locale PTYs. Authored one-child chains cover declined regular
files and symlinks, declined nested descent, separate final parent decisions,
a nonempty-parent error after accepting removal of a still nonempty parent, and continuation
to a later operand. Exact transcripts, empty stdout, exit status, retained bytes,
link text and removed entries are checked independently. Five harness regressions
check bad transcripts/effects/status/channels, partial setup, timeout cleanup and provider-specific simple-prompt spelling.

The selected profile builds GNU rm 9.7 with a local source patch retaining the
mandatory final `-i` prompt after a declined nested descent (rm DESCRIPTION
2b-2e). Unpatched GNU skips the parent decision in that case. The patch changes
only the marked-ancestor shortcut under explicit `-i`; ordinary non-interactive
behavior remains unchanged. Original stock failures remain separate failures;
no output or status is translated and no selected allowance is added.

[CSH-089 evidence](evidence/csh-089/README.md) records native and Linux results.
[CSH-090](tickets/CSH-090-filesystem-environment-residuals.md) owns every remaining
utility environment and all four retained conditions. These cases do not
qualify arbitrary branching, depth/path exhaustion, mounts, races, non-C prompts,
ACLs, quotas, real filesystem exhaustion, libc-internal faults or whole utilities.

## CSH-090 total pathname byte boundaries

`make test-host-filesystem-path-limits` runs 32 assertions through direct exec and
all three cshell input modes. The full selected host profile also requires them.
Private `./` spellings separate total bytes from component lengths. Setup checks
`pathconf` and passes the original string to `stat` relative to a directory fd,
without pathlib normalization. Indeterminate or excessive limits (outside
256..8192), unexpected errno and incomplete setup are failures. The portable
256-byte bound includes the terminating NUL, independently of the host limit.
No tree-depth, quota, capacity or allocator qualification is claimed. Harness
regressions require bounded setup/error/timeout cleanup.

### Physical cwd namespace witnesses (CSH-091)

`make test-host-filesystem-cwd` qualifies external `pwd -P` and `pwd -L -P`
after private leaf/parent renames and removals, using direct exec and all three
cshell input modes. A child-only helper checks cwd inode identity and getcwd
resolution/ENOENT before exec; setup and exec failures cannot satisfy utility
error assertions. Exact stdout, diagnostics, status, effects and cleanup are
required. Six harness regressions cover corrupted markers/output/effects,
partial setup, wrong probes, exec failures and bounded timeout cleanup.
No mounts, host volume exhaustion, PWD edits or provider patches are involved.
Permission, total path limits, logical-mode namespace changes and libc/stdio
failures remain open under CSH-092.

## Creation mask and final mode evidence (CSH-092)

Run `make test-host-filesystem-creation` as an unprivileged identity. The 26
cases / 104 assertions use private directory/FIFO probes to establish child masks
027, 077 and 777, then exec the actual mkdir/mkfifo provider. All four input modes
check final modes, types, channels, statuses and effects. Restrictive directories
are restored top-down after assertions and on failure/timeout before cleanup.
`make test-host-inventory` also checks helper, marker and cleanup regressions.
See [the evidence record](evidence/csh-092/README.md) for limits and provenance.

### Pathname utility output errors (CSH-093)

Run `make test-host-filesystem-output` for 32 macOS / 56 Linux assertions.
The child helper independently proves EBADF, EPIPE or Linux virtual-device
ENOSPC before exec. This is not disk exhaustion or libc fault injection.
PWD is unset; external pwd is tested in direct/string/file/stdin modes.
The full host profile includes these cases and fails on setup or cleanup errors.
See [evidence](evidence/csh-093/README.md) for scope and retained gaps.

### Logical pwd fallback after namespace changes (CSH-094)

`make test-host-filesystem-cwd-logical` runs 12 cases / 48 assertions with
no options, `-L`, and `-P -L`, after leaf/parent rename/removal. The child-only
helper observes inherited PWD without assigning or unsetting it. Direct exec
inherits no PWD; cshell modes inherit the fixture root established at startup.
The helper requires that root to be distinct from the cwd inode, proves unchanged
cwd identity, old-path ENOENT and exact getcwd/ENOENT, then execs the inventoried
external pwd. It records PWD before and after mutation. Missing/corrupt probes,
setup/exec failure, wrong channels/status/effects and timeouts fail independently.
The complete selected profile and CI require these cases with zero allowances.
See [CSH-094 evidence](evidence/csh-094/README.md); valid logical symlink paths,
permission/path/resource boundaries and arbitrary races remain open.

### Authored numeric magic boundaries (CSH-095)

`make test-host-filesystem-magic` runs 46 cases / 184 assertions, also mandatory
in `make test-host-profile`. Native signed byte/short samples exercise minima,
maxima, comparisons across zero, negative-value masks/bit tests, hexadecimal and
octal constants, exact/truncated fields, and first-match continuation order.
Python packs native C values; ctypes independently checks widths. The record
retains byte order, widths, exact bytes, literal message oracles and unchanged
input effects. Failed setup, exec, channels/status/effects and bounded timeout
cleanup have harness regressions. No provider/source/build flags change.
See [CSH-095 evidence](evidence/csh-095/README.md) for native/Linux results and
retained stock failures. Other types/ranges, multiple-database precedence and
all four original U-040 conditions remain open under CSH-096.

### Calendar timestamp qualification (CSH-096)

`make test-host-filesystem-calendar` runs 40 cases / 160 strict assertions against
the inventoried external touch provider directly and via cshell string/file/stdin.
The full selected profile includes these cases. Integer UTC calendar arithmetic
supplies exact expectations; target and unequal fractional baseline timestamps
must survive independent utime/stat probes before exec. The cases require empty
channels, status zero, exact selected and preserved timestamps, and unchanged
file content. Setup failure is a failure, never a skip.

This covers authored representable dates, not complete timestamp ranges,
unsupported-range errors, current clocks, DST or privileged filesystem behavior.
See [CSH-096 evidence](evidence/csh-096/README.md) and
[CSH-106 residual ownership](tickets/CSH-106-filesystem-environment-residuals.md).

### Reference timestamps and alias graphs (CSH-097)

`make test-host-filesystem-reference` runs 28 cases / 112 assertions through
direct exec and cshell string/file/stdin dispatch. The full selected profile
includes every case. Independent timestamp probes and stat/lstat measurements
prove the private graph before execution. All metadata is captured before
content reads can alter a hard-linked inode’s atime. Exact field selection,
unchanged reference files and links, and no-create continuation are required.
Four harness regressions cover corrupt effects/channels, setup failures and
failed-exec/timeout cleanup in all modes. Arbitrary graphs, live clocks,
unsupported timestamps, races and permission/ACL errors remain open.

See [CSH-097 evidence](evidence/csh-097/README.md) and
[CSH-106 residual ownership](tickets/CSH-106-filesystem-environment-residuals.md).

### Date forms and fixed timezones (CSH-098)

`make test-host-filesystem-datetime` runs 64 cases / 256 assertions for touch
fractional seconds, date separators, fixed POSIX TZ offsets and explicit UTC.
All are also mandatory in the full selected host profile. Python authors UTC
fields and integer fractions independently of provider parsing; setup probes
exact target timestamps then restores distinct fractional baselines. No DST
or timezone database is needed. Harness regressions reject changed fields,
content, identity/mode, channels/status, failed/rounded setup and failed-exec
or timeout cleanup. Native and Linux commands and records are retained in
[CSH-098 evidence](evidence/csh-098/README.md). Remaining ownership is [CSH-106](tickets/CSH-106-filesystem-environment-residuals.md).

### Explicit daylight-saving rules (CSH-099)

`make test-host-filesystem-timezone` runs 104 cases / 416 assertions through
direct exec and cshell string/file/stdin modes. Independently authored UTC
fields cover seasonal offsets, unique local times around northern/southern
M-rule transitions, both -d/-t forms and Z overriding daylight time.
The shared exact-inode timestamp setup rejects rounding and failed setup before
exec; channels, status, selected/unselected timestamps, content and identity
are mandatory. Setup, mutation, failed-exec and timeout cleanup regressions
run in `test-host-inventory`. No timezone database or mktime supplies an oracle.
See [CSH-099 evidence](evidence/csh-099/README.md) and [CSH-107 remaining ownership](tickets/CSH-107-filesystem-environment-residuals.md).

## CSH-100 Julian and numbered day rules

`make test-host-filesystem-day-rules` runs 128 cases through direct exec and all
three cshell modes (512 assertions). The full selected filesystem profile also
includes these cases. The shared exact timestamp probe must succeed before exec;
setup failures, provider failures and cleanup are recorded separately.

## Explicit transition clocks and sub-hour daylight offsets (CSH-101)

`make test-host-filesystem-transition-times` runs 96 cases / 384 assertions with
zero selected-profile allowances. It covers nondefault M/J/n transition clocks,
offsets with minutes and seconds, and signed/next-day transitions using unique
local times. Each -d/-t input runs all four timestamp selections and invocation
modes. Independent UTC fields supply integer Epoch timestamps; exact inode
probes must succeed before execution. Harness regressions reject incorrect
fields, contents, identity, channels and status, failed/rounded setup, and
failed-exec/timeout cleanup. No privileged environment or injected fault is used.
See [evidence](evidence/csh-101/README.md) and
[remaining ownership](tickets/CSH-107-filesystem-environment-residuals.md).

## String-magic byte and offset boundaries (CSH-102)

`make test-host-filesystem-magic-strings` runs 91 cases / 364 assertions through
direct exec and cshell string/file/stdin modes. Authored escape spellings and
literal sample bytes are independent. An always-matching top-level rule makes
nonmatching continuation output exact without relying on default classification.
Pre-exec readback arms each fixture; status, both channels and immutable input
contents are checked. Harness regressions reject wrong output/status, modified
inputs and failed setup, and exercise failed-exec/timeout cleanup in every mode.
See [CSH-102 evidence](evidence/csh-102/README.md) and
[remaining ownership](tickets/CSH-107-filesystem-environment-residuals.md).

## CSH-103 magic-message qualification

CSH-103 supplies 108 file magic-message cases / 432 assertions for native signed byte/short and string printf-style descriptions at top level and in continuations. Literal expected bytes cover signs, width, precision, zero padding, decimal/octal/hexadecimal output, alternate forms, characters and literal percent signs. Exact channels/status, pre-exec readback and unchanged sample/database contents supply the oracle. The pinned file 5.46 provider repairs one-byte magic dispatch, bounded format validation and textual rule order; original stock failures remain separately retained. Other types/widths, unsigned ranges, multiple databases, arbitrary formats/encodings/locales and utility resource failures remain unqualified.

Run `make test-host-filesystem-magic-messages` for the focused assertions.
All 21 residual utility contracts and four original U-040 conditions remain open in
[CSH-106](tickets/CSH-106-filesystem-environment-residuals.md).
See [CSH-103 evidence](evidence/csh-103/README.md) for provider provenance, strict results and stock failures.

`make test-host-filesystem-magic-types` selects the 360 CSH-104 portable numeric
magic cases in direct exec and all three cshell modes (1440 assertions). The
full selected profile also requires them. Native ABI widths, signed/unsigned
boundaries, masks, comparisons and truncated-field rejection have independent
oracles. Stock failures and selected provider repairs are retained separately.

### Default numeric magic and aliases (CSH-105)

`make test-host-filesystem-magic-defaults` requires the opt-in provider and runs all 280 authored cases through direct execution and cshell string/file/stdin modes (1120 assertions on the qualified LP64 hosts). Defaults d/u use the selected native int width; byte/short/long use their POSIX C-type aliases. Every truncated length and both top-level/continuation placement are checked. `python3 tests/host_file_type_checks.py build/host-file` separately protects the vendor compiled-database encoding. See [evidence](evidence/csh-105/README.md) for native/Linux and focused sanitizer validation.

## CSH-106 readlink byte qualification

Run `make test-host-filesystem-link-bytes` for the required opaque link byte suite.
CSH-106 supplies 1088 readlink cases / 4352 assertions: each non-NUL byte, authored valid and invalid UTF-8 sequences, embedded newlines and shell metacharacters, and mixed targets of 255/256/257/511/512/513/1023 bytes, in C and an installed UTF-8 locale, with and without -n. Authored output bytes are independent of the provider; pre-exec lstat/readlink probes establish stored bytes, and post-exec probes require unchanged inode, mode, size and contents. Exact channels/status and cleanup are mandatory.

Arbitrary byte sequences and locale repertoires, libc-internal allocation failures, true filesystem limits, namespace races and other error environments remain unqualified. No provider code changed.

## CSH-107 omitted-who creation modes

Run `make test-host-filesystem-omitted-who` for the 288 required assertions.
CSH-107 supplies 72 mkdir/mkfifo cases / 288 assertions for symbolic creation modes with omitted who under independently proved child-only masks 027, 077 and 777. Authored literal modes cover masked addition/removal, copy addition/removal/assignment, conditional execute, empty assignment and multiple actions, alongside explicit-who controls. Exact channels/status, final type/mode and cleanup are required. The selected pinned GNU coreutils 9.7 creation utilities replace Apple providers that retain masked group bits during copy assignment.

Further symbolic-mode and parent graphs, special-bit modes, transient permissions, ACL inheritance, other identities, path/depth limits and capacity exhaustion remain unqualified; FIFO transfer is outside creation. Apple stock failures are retained separately; no allowances are introduced.

`make test-host-filesystem-parent-graphs` runs the 60 CSH-108 mkdir parent graphs in all four invocation modes (240 assertions). Final/intermediate modes, unchanged existing identities, child mask probes, channels, status and cleanup are mandatory. See [the evidence](evidence/csh-108/README.md).

## CSH-109 directory removal environments

`make test-host-filesystem-removal` runs 19 rmdir graphs in direct, string, file
and stdin modes. Private owner-mode write/search denial requires an unprivileged
identity and an independently observed EACCES before execution. Exact effects
and preserved inode identities are checked before cleanup; denial is restored
for inspection. Arbitrary graphs, mounts, ACLs, limits and races remain open.
See [CSH-109 evidence](evidence/csh-109/README.md).

## CSH-110 link destination environments

`make test-host-filesystem-link-graphs` runs 29 authored `ln` cases through
direct exec and all three cshell modes (116 assertions). The same assertions
are required by the selected full profile and retained in the stock audit.
The fixture records pre-exec object identities and readback, post-exec link
counts and inode relationships, bytes, modes, channels/status and cleanup.
Failure tests reject corrupted effects, incomplete setup and readback; failed
exec and timeout checks require reaped children and removed fixtures.
See [CSH-110 evidence](evidence/csh-110/README.md).

## Link permission boundaries (CSH-111)

`make test-host-filesystem-link-permissions` runs 21 private ln cases in direct
execution and cshell string/file/stdin modes. Independent EACCES probes precede
the selected provider. Exact inode/link-count/content effects, channels, status,
exec records and cleanup are required. Run as an unprivileged identity. These
fixtures do not qualify ACLs, other credentials, mounts or exhaustion.
See [retained evidence](evidence/csh-111/README.md).

`make test-host-filesystem-touch-permissions` checks CSH-112 ordinary owner-mode touch permissions, explicit timestamps and operand continuation in direct execution and all shell input modes. See [CSH-112 evidence](evidence/csh-112/README.md).

`make test-host-filesystem-touch-current` checks CSH-113 touch creation modes and bounded current-time behavior in direct execution and all shell input modes. See [CSH-113 evidence](evidence/csh-113/README.md).
## Formatted-output provider qualification

`make test-host-formatted` runs the CSH-070 private printf/literal-echo selection
and strict threshold-harness regressions. It is included in `test-host-profile`.
See [the section map](host-formatted-output.md) for required locales/catalogs,
resource bounds, selected stacks, before/after failure oracles and the retained
Darwin low-stack cleanup failure. Output is `build/tests/host-formatted.json`;
missing prerequisites or failed assertions are never converted to passing cases.

`make test-host-formatted-contracts` selects ordinary format/catalog/policy
assertions plus bounded I/O/allocation failures, without rerunning the existing
stack/memory or exec-threshold probes. The JSON marks those scopes not run;
it is not a substitute for the complete host-profile target. The full target
includes the additional cases automatically.


### CSH-079 formatted-output environment probes

`make test-host-formatted` includes exact conversion/range cases, EUC-JP byte
inputs, denied catalog fallback, vprintf API-return faults and actual caught
EINTR/default SIGALRM on a full private pipe. `test-host-formatted-contracts`
omits resource/exec-capacity searches. `test-host-formatted-sanitize` checks
ordinary provider cases with ASan/UBSan; the source-including failure helpers
have separate instrumentation evidence. See [CSH-079 evidence](evidence/csh-079/README.md)
for each capability and its remaining limitations.

The dedicated `Formatted-output environments` workflow checks macOS/Linux and
runs `host_formatted_disposable.py --disposable-darwin` only on explicit
workflow dispatch to a GitHub-hosted macOS runner. It checkpoints the low-stack experiment and stops at its first
failure. Do not spoof runner variables or repeat that configuration on a
personal host. Normal threshold calls reject Darwin stacks below 8 MiB before
forking. Every launched threshold child is owned before exec and has bounded
wait/kill/reap with explicit PID-disappearance evidence.

Sanitizer Make builds pass `--instrumented` to the normal formatted-output
runner so every clean child environment receives explicit ASan/UBSan controls.
This preserves all normal resource/failure probes and is distinct from the
`--sanitizer` selection of dedicated provider binaries. Neither result claims
LeakSanitizer coverage.


## Host text and byte stream contracts (CSH-073)

`make test-host-text` checks the declared stock-PATH subset through direct exec
and all three public cshell invocation modes. `make test-host-profile` includes
the same cases with the opt-in PATH. `make test-host-text-audit` additionally
executes strict still-unqualified provider contracts and currently returns
failure on the recorded macOS and Debian providers. No failed audit assertion
is treated as a passing subset result or a known-gap allowance.

JSON is written to `build/tests/host-text-results.json` or
`build/tests/host-text-audit.json`, including per-case expected/actual bytes,
status, effects, setup failures, cleanup, source hashes and provider identities.
`HOST_TEXT_FLAGS='--capacity-root /capacity'` selects an explicitly supplied
small disposable filesystem; use a dedicated Docker tmpfs, never a working
filesystem. Missing native blocked-write/capacity capabilities are individually
unavailable, not passing tests. `make test-host-text-harness` checks independent
CRC answers, rejection of wrong output/effects, timeout cleanup, and section
accounting mutations. `make test-host-inventory` also validates the new ledger.
See [qualification scope and reproduction](host-text-contracts.md).


The CSH-073 transformation/offset/large-input extension runs in the same
`test-host-text` and `test-host-profile` targets. Reports now include separate
`qualification_groups` totals. File recipes permit exact multi-MiB comparisons
without unbounded capture; negative controls reject changed, short and extra
bytes. `Host text qualification` CI retains native and Docker JSON artifacts
and separate strict-audit statuses, even if other shell jobs fail.


For CSH-073's repaired provider selection, `make test-host-text-repaired`
explicitly downloads checksum-pinned sources, builds into `build/text-providers`,
verifies the executables while provisioning the existing opt-in host profile,
and runs the strict audit. See [provider setup and remaining environment needs](../tools/host-profile/text/README.md).
`make test-host-text-audit` retains stock-provider failures. Neither target
installs over system tools. Repaired CI also tests public runtime and PTY
fixtures with the selected PATH; disposable Debian capacity is recorded separately.


CSH-073 native capability and fault targets require the repaired profile above.
`make test-host-text-native-capacity` uses an owned macOS disk image and verifies
attachment, ENOSPC, detachment and removal. Blocked writers are observed with
`sample` on Darwin or `/proc/PID/wchan` on Linux before TERM delivery.
`make test-host-text-faults` requires injection attestation and exact outputs for
24 source-provider faults; it never injects faults into the shell itself.
The deliberate SIGQUIT child in the native jobs fault module clears inherited
Mach crash/corpse exception ports before signal delivery, preserving the default
signal status while avoiding a launcher crash-reporting dependency.

CSH-071 adds [predicate, permission and identity qualification](host-permissions-identities.md),
including `make test-host-permissions`, direct exec, public cshell dispatch,
independent effects, and explicit unqualified vendor/session/platform branches.

## Terminal and session providers (CSH-077)

`make test-host-terminal` tests stock providers; known contract failures stay
strict. `make test-host-terminal-profile` tests the opt-in repaired subset.
`make test-host-profile` includes the latter, `test-host-terminal-effects`
(90 real-byte, descriptor-priority and private-record assertions), and
`test-host-terminal-harness`.
The [section map](host-terminal-contracts.md) defines all 133 cases, five paths,
bounds, independent oracles and remaining CSH-081 contracts. No real login
records or recipient terminals are changed. Linux requires `ncurses-bin` and
`bsdextrautils` (included in Docker/CI); native macOS uses system tic/write.
Use `HOST_TERMINAL_FLAGS=--case=tty/` only for diagnosis.

The Linux registered-session subset is opt-in and requires a private mount
namespace. The [isolating command and scope](host-terminal-contracts.md#controlled-data-and-session-extension)
cover 47 strict session assertions with dropped credentials, including EOT,
sender alerts, canonical editing and synchronized SIGINT. The [repair evidence](evidence/csh-077-repairs/README.md)
retains current normal and sanitizer results separately; earlier extension
evidence remains unchanged. No physical hardware was supplied.

### CSH-081 terminal residuals

`make test-host-terminal-residuals` runs 137 strict residual cases through direct
exec, command strings, files, stdin and explicit exec. It is also required by
`make test-host-profile` and the terminal CI workflow, including ASan/UBSan.
It checks independent PTY termios and tab-stop models, error statuses, timezone
fields, locale precedence and inherited unused-input offsets. The continuation
adds three-phase tput initialization/reset policy, base stty report values checked
against the kernel, and private who idle-time records. See the
[section map](host-terminal-contracts.md#csh-081-residual-implementation) for the
exact boundary; there are no gap allowances or hidden skips.

The isolated Linux session runner now has 140 strict assertions, including
synchronized SIGINT/SIGTERM/SIGHUP/SIGQUIT/SIGPIPE through every path, UTF-8
conversion, IEXTEN, distinct registered users, cross-owner permission cases and
recipient closure during data/EOT output. It still requires root in a private mount namespace
and uses only its own PTYs and private login records. The syscall/command/PTY
captures and provider hashes are retained on failure. Physical serial devices
and privileged Darwin sessions were not supplied and remain unqualified.

## Host languages, editors and argument construction

`make test-host-languages` runs the CSH-074 harness controls and 705 strict
assertions against eight providers selected from the private host profile. Set
`CSH_TEST_PATH` to select a different profile. `make test-host-profile` includes
the selected-profile run after the existing host utility assertions. Linux CI
and Docker supply bc/m4; the private profile builds ed, xargs and M4 offline. No developer-host package installation occurs.

See [scope, bounds and reproduction](host-languages-evidence.md) and
[all-attempt evidence](evidence/csh-074/README.md). Full pages remain
unqualified. SIGINT is required by default using the private ed provider;
`--provider-regressions` selects the repaired M4 regressions, which are also
required by the default suite. No known-gap allowances are used.

CSH-129 adds a deterministic real-editor regression: after the final commands,
wait for ed to exit and present stderr EOF ahead of queued stdout. Run it with
`python3 tests/ed_signal_order_probe.py --ed build/host-ed --record build/tests/ed-order.json`.
The same probe accepts `--helper` to reproduce the pre-fix failure. Language
harness controls also reject missing/trailing output, wrong saved bytes, signal
death, floods and timeouts, and check PTY cleanup on setup failures. See the
[CSH-129 retained evidence](evidence/csh-129/README.md).

## Locale and message catalog providers

`make host-catalog-fixtures` supplies shared immutable locale/catalog generations
and the verified `build/host-profile/fixtures.json` manifest for dependent tracks.
`make host-locales` supplies only the locale capabilities without requiring the
full host profile. See the [consumer interface](host-locale-catalogs.md#shared-interface-for-dependent-tracks).

`make test-host-catalogs` verifies the CSH-076 bounded subset and is included in
`test-host-profile`. Setup requires GNU gettext in the provisioning PATH; Linux
needs the locales package's sources and charmaps. The runner uses private Linux
locales and independently checks installed Darwin locale identities.
`make test-host-catalog-contracts` runs the complete strict retained
reproducers; the repaired selected providers have no failure exclusions. See the
[clause map, bounds, providers and open contracts](host-locale-catalogs.md).


## Disposable host services (CSH-078)

`make test-host-profile` includes `test-host-service-codecs`, which runs only
safe codecs and read-only date formats natively. Linux requires `sharutils`;
macOS builds the opt-in `uudecode` provider. `make test-host-service-harness`
checks false successes, missing providers, timeout/descendant ownership and
output bounds without any host service effects.

`make docker-test-host-services` builds a separate service image and runs with
no network, no host mounts, no clock-setting capability, and an outer deadline.
The launcher saves image/package/executable identities, all assertions and
cleanup results under `build/tests/host-services/`, including failed runs, then
removes the container. CI retains that directory as an artifact. Do not invoke
`--services` on the developer host; it fails its environment guard.
See the [profile and clause boundaries](host-service-profile.md) and
[native/Linux evidence](evidence/csh-078/README.md). Full utility contracts
remain open under CSH-078; the CUPS byte sink is not a physical printer.

## Application images

See [Containers and Pipeline](containers.md) for the named test/runtime targets,
JUnit stage reports, restricted test-container command, and runtime-image checks.


`make test-host-filesystem-touch-objects` checks CSH-114 directory/FIFO timestamps and namespace-error continuation in direct execution and all shell input modes. See [CSH-114 evidence](evidence/csh-114/README.md).

### Measured ls block allocation

`make test-host-filesystem-ls-blocks` runs 20 CSH-115 cases in four dispatch modes. Independent pre-exec lstat and stat probes supply the explicit `-k` block counts, link identities and unchanged-object oracle. The runner records whether the seek-created file is physically sparse. Default units, directory totals, shared extents and capacity limits remain open. The pinned GNU ls is selected; stock Darwin -H failures remain in the separate audit. Five harness tests cover counts/order, channels/effects, partial setup, failed exec and bounded timeout cleanup.

`make test-host-filesystem-ls-totals` selects CSH-116: 32 ls cases / 128 assertions
for directory totals, hidden entries, multiple operands, recursive sections and
symlink following. The full selected profile also requires these cases.

## ls inode numbers and type suffixes

`make test-host-filesystem-ls-identity` selects CSH-117: 36 cases / 144 assertions
per platform. `-i`, `-F` and `-p` combine directory listings or reversed `-d`
operands with physical, `-H` and `-L` handling. Independent lstat/stat probes
measure inode numbers, types and execute bits. Exact output and unchanged
objects are required, with setup, timeout and cleanup failures remaining fatal.
See [the evidence](evidence/csh-117/README.md) for the oracle, limits and reproduction.

## Measured socket pathname listings

`make test-host-filesystem-ls-sockets` runs 36 CSH-118 cases in direct exec and cshell string/file/stdin modes (144 assertions). A bounded child binds and closes private AF_UNIX stream/datagram sockets, including an executable-mode socket; relative bind paths avoid temporary-directory socket-address limits. Independent metadata and referent probes check plain/-F/-p output, optional inode columns, and physical/-H/-L handling. Setup, provider failure, timeout, object preservation and cleanup are strict. See [CSH-118 evidence](evidence/csh-118/README.md).

`make test-host-filesystem-ls-visibility` runs the CSH-119 private hidden-entry and dot-directory matrix through direct exec and all three shell modes.

`make test-host-filesystem-ls-recursive` runs the 48 CSH-120 recursive ls cases in direct exec and all three shell modes (192 assertions). The authored acyclic tree, independent inode/type probes, exact section sets, C-sorted entries and unchanged-object checks cover default/-A/-a selection and physical/-L directory aliases. Section order is unspecified; dot and dot-dot are never descended into. Setup/exec failures and timeout cleanup are harness-tested. See [evidence](evidence/csh-120/README.md).

`make test-host-filesystem-ls-operands` qualifies mixed `ls` operands and operand/entry symlink following with independent inode/type probes. See [CSH-121 evidence](evidence/csh-121/README.md) for scope and retained stock failures.

`make test-host-filesystem-ls-names` checks CSH-122 literal and `-q` C-locale filename rendering, inode/type columns, original-name sorting, preserved objects and cleanup in all four execution modes.

### ls output errors (CSH-123)

`make test-host-filesystem-ls-output` independently arms EBADF and EPIPE on macOS and Linux, plus Linux virtual-device ENOSPC, for eight listing forms in all four invocation modes. The private measured object graph must remain unchanged; setup/exec failures cannot satisfy the output-error oracle. This does not fill a filesystem or qualify arbitrary I/O failures. See [retained evidence](evidence/csh-123/README.md).

`make test-host-filesystem-ls-utf8` runs the CSH-124 UTF-8 filename matrix
with an installed UTF-8 LC_CTYPE and C LC_COLLATE. Before provider exec a bounded
child verifies libc print classes, and byte-path directory reads verify authored
filenames. Literal and -q output, ordering, inode/type columns, metadata and
cleanup are checked in all four execution modes. See
[CSH-124 evidence](evidence/csh-124/README.md) for scope and reproduction.

### CSH-125 ls stream formatting

`make test-host-filesystem-ls-stream` requires 400 assertions across direct exec and all three cshell input modes. It covers -m separators, -1/-m precedence, -l followed by -m, type suffixes and C ordering with COLUMNS=1/4096. Exact outputs permit only the standard optional space before a wrapping newline. Setup, metadata/contents/link preservation and cleanup are required. Intermediate widths, terminal layouts and other locales remain open. See [evidence](evidence/csh-125/README.md).

## CSH-126 long-listing environments

`make test-host-filesystem-ls-long` requires 240 assertions across direct exec and all three cshell input modes. Sixty cases cover -l, -n, -n -l, -l -n, -1 -l, -l -1, and -C/-m/-x followed by -l/-n on five object types. Pre-exec filesystem and account-database probes supply expected owner/group fields, modes, link counts, sizes and old UTC dates. Setup errors, mutations, exec failure and timeout cleanup are tested. Missing-account fallback, other identities, recent timestamps and XSI -g/-o are not qualified. See [evidence](evidence/csh-126/README.md).

`make test-host-filesystem-ls-modes` runs the CSH-127 private permission-field
fixtures through direct exec and all three cshell input modes. Exact kernel
mode readback is required; no set-ID fixture is executed. See
[CSH-127 evidence](evidence/csh-127/README.md).

### CSH-128 ls dates

`make test-host-filesystem-ls-dates` runs 60 cases in four invocation modes, with recent, old and future modification timestamps in UTC and a fixed +05:45 zone. Exact pre-exec timestamp readback and before/after clock-category checks precede independent calendar rendering. Six-month boundaries, clock changes, DST and timestamp ranges remain open. [Evidence and reproduction](evidence/csh-128/README.md).

`make test-host-filesystem-ls-times` runs CSH-130 modification/access-time
sorting and display witnesses, including exact nanosecond differences, C ties,
reverse ordering and named/numeric long listings. Setup must read back every
authored timestamp exactly; post-exec checks include atime before content reads.

`make test-host-filesystem-ls-ctime` runs the CSH-131 measured change-time sorting, display and -c/-u precedence witnesses in direct, string, file and stdin modes. The bounded chmod/lstat setup proves strict order and a hard-link tie; recent UTC display requires before/after clock guards. Setup failures, changed metadata and incomplete cleanup fail the assertion. See [evidence](evidence/csh-131/README.md).

`make test-host-filesystem-ls-size` runs CSH-132 size/time sort precedence and long-listing date selection; [evidence](evidence/csh-132/README.md).

`make test-host-filesystem-ls-size-links` runs CSH-133 symbolic-link size sorting
for physical, -H and -L operands and directory entries, with short/named/numeric
output, ties and reversal. Independent link lengths, referent bytes and lstat/stat
probes supply expectations; stock Apple -H failures remain strict. See
[evidence and reproduction](evidence/csh-133/README.md).

### CSH-134 symbolic-link time sorting

CSH-134 supplies 72 ls cases / 288 assertions for symbolic-link modification/access-time sorting on directory entries and reverse-authored operands. Authored day-spaced link and referent timestamps distinguish physical, -H and -L selection, C-name ties and reversal. Short, named and numeric long listings require exact time/type/size fields and measured 1024-byte directory totals. Independent lstat/stat, byte/link readback and final exact utime/lstat probes supply the oracle; timestamp stamping follows all referent probes to avoid setup-induced link atime changes. Exact channels/status, unchanged metadata, regular-file access times, bytes, link texts, entries and cleanup are required. Selected providers are unchanged. Symlink access times may change during traversal. Ctime selection on links, dangling or cyclic links, nanosecond link ordering, other graphs, timestamp boundaries, non-C collation, terminal layouts and resource failures remain unqualified.

[Native/Linux evidence and reproduction](evidence/csh-134/README.md). Remaining contracts stay with [CSH-135](tickets/CSH-135-filesystem-environment-residuals.md); U-034/U-040 remain partial.

`make test-host-filesystem-ls-time-links` runs the 288 strict focused assertions.

`make test-host-filesystem-ls-ctime-links` checks CSH-135 measured link and referent change-time sorting, -H/-L selection and exact long fields in all four execution modes. See [CSH-135 evidence](evidence/csh-135/README.md).

`make test-host-filesystem-ls-nanosecond-links` selects the CSH-137 exact nanosecond symbolic-link/referent timestamp witnesses. Setup fails if exact timestamps cannot be represented; no precision fallback or provider allowance is used.

`make test-host-filesystem-ls-sort-precedence` checks CSH-138 last-option
precedence for `ls -S`/`-t` on links and referents, in direct execution and all
three shell modes. See [CSH-138 evidence](evidence/csh-138/README.md).

### ls time-selector/sort-key interactions (CSH-139)

`make test-host-filesystem-ls-time-selectors` checks 576 cases / 2304 assertions
for sixteen -u/-c/-S/-t sequences, including selectors following -S while -t
is present, both last-selector orders, size ordering with independent long dates,
and no-t controls. Private symlinks/referents cross physical/-H/-L selection,
operands/directory entries, short/named/numeric formats and reversal.
Pre-exec size and timestamp probes supply the oracle; exact output, unchanged
objects and cleanup are mandatory. The selected GNU provider has the CSH-139
source repair; stock mismatches remain strict. See [evidence](evidence/csh-139/README.md)
for reproduction and residual ownership. U-034/U-040 remain partial.

`make test-host-filesystem-ls-dangling` checks independently probed dangling
symlinks, link-following precedence, diagnostics and continuation in direct
execution and all three shell modes. See [CSH-140 evidence](evidence/csh-140/README.md).

`make test-host-filesystem-ls-cyclic` checks CSH-141 self and mutual symbolic-link cycles, independent ELOOP probes, physical metadata and selected-provider error continuation in all four execution modes. See [CSH-141 evidence](evidence/csh-141/README.md).

`make test-host-filesystem-ls-link-limits` checks CSH-142 measured acyclic symlink resolution boundaries, exact listings and failed-dereference continuation in all four execution modes. See [CSH-142 evidence](evidence/csh-142/README.md).

CSH-143 reproduced intermittent Linux boundary changes without invoking cshell
or ls. [CSH-144](evidence/csh-144/README.md) demonstrates that unrelated mount
activity can trigger these errors even across mount namespaces. For qualification,
use the documented disposable VM with scheduled maintenance stopped and strict
10,000-chain checks before and after the original suite. The quiescence helper
requires an explicit disposable-VM marker; do not apply it to a shared host.
Any failed stability or suite assertion still rejects the attempt. Preserve it
separately before changing the environment; do not add retries or allowances.

### Recursive directory-cycle witnesses

`make test-host-filesystem-ls-recursive-cycles` runs CSH-145's 120 cases in direct execution, command-string, script-file and stdin modes. Pre-exec stat/lstat probes distinguish ancestor cycles from harmless aliases; the strict oracle checks exact sections, C ordering, metadata, selected GNU diagnostics and continuation, nonzero cycle status, fixture preservation and cleanup. Run `python3 tests/test_host_filesystem.py -k recursive_cycles` for negative controls, and the complete filesystem harness for regression coverage. See [scope and evidence](evidence/csh-145/README.md).
