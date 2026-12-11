# cshell

A Unix shell written in C, being developed toward POSIX.1-2024 shell language
and `sh` behavior. **cshell is currently a bootstrap implementation, not a POSIX-compliant
shell.** The executable is named `cshell`; this project implements the Bourne-style
POSIX language, not the C shell (`csh`) language.

The current target is the [base shell profile](docs/posix.md#selected-profile).
Native macOS and Linux and the documented Docker image are tested; this
repository has no native installation target yet. Build locally and run `./cshell`,
or use the [application container and Pipeline guide](docs/containers.md).

## Build and run

Requirements: Clang or GCC with C99 support, POSIX threads, and GNU Make.
The handwritten lexer needs no scanner generator or scanner runtime library.

```sh
make -j
./cshell
./cshell -c 'printf "%s\n" "hello world"'
./cshell script-file arg1 arg2
printf 'exit 23\n' | ./cshell
```

Enter `exit` or send EOF to quit. The [runtime](docs/candidate-runtime.md) supports
expanded simple commands, external lookup, state builtins including `cd` and
`exit`, lists, groups, ordered redirections, and concurrent pipelines through
command strings, script files, and stdin. Command substitutions and expanded
here-documents use the same parser and executor. Non-interactive execution prints
no prompt or banner. Background jobs and interactive
[job control](docs/job-control.md) are supported. [Control flow and functions](docs/control-flow.md) include conditionals,
loops, case selection, and explicit control transfer. [Evaluation, lookup, aliases, and stateful utilities](docs/evaluation-builtins.md)
are supported. [Shell options](docs/shell-options.md) include errexit, pipefail, nounset,
noclobber, noglob, tracing and noexec. [Traps and signal handling](docs/traps-and-signals.md)
provide the documented subset; [clause evidence](docs/jobs-signals-evidence.md)
records remaining gaps. Unsupported syntax is diagnosed before that
construct executes.
See [Runtime behavior](docs/candidate-runtime.md) for the exact subset and statuses.

```sh
make clean     # Remove the executable and generated build files
make CC=clang  # Select a compiler
```

## Application container

```sh
make docker-runtime
docker run --rm -it cshell:local
docker run --rm cshell:local -c 'printf "hello world\n"'
make docker-runtime-test
```

The Dockerfile provides separate `test` and `runtime` targets for Pipeline. The
[test contract](docs/containers.md#pipeline-test-contract) documents JUnit reports,
resource limits, and application registration. Packaging prepares development
testing; it does not establish production or POSIX qualification.

## Test

```sh
make test-tickets  # Ticket allocation races and identity consistency
make test          # Module API and selected behavioral fixtures; Python 3.9+
make test-syntax   # Clause-mapped invocation, descriptor, syntax and alias checks
make test-input    # Replacement input/invocation API checks only
make test-lexer    # Replacement lexer/token API checks only
make test-parser   # Replacement parser/AST API checks only
make test-nesting  # Deep constructs and stack/resource exhaustion
make test-alias    # Alias storage, handlers, and token/AST substitution
make test-expansion # Clause-mapped public-runtime expansion evidence
make test-expand   # Replacement value/field expansion, arithmetic, and quote APIs
make test-substitution # Integrated expansion, child ownership, and capture failures
make test-fields   # IFS splitting, pathname expansion, and cleanup checks
make test-options  # Invocation/set, option effects, and environment interactions
make test-host-terminal-residuals # Strict residual terminal/locale/error witnesses
make test-host-filesystem-ls-blocks # Measured ls allocation and operand-link counts
make test-host-filesystem-ls-totals # Measured directory totals, selection and recursion
make test-host-filesystem-ls-identity # Measured inode numbers and file-type suffixes
make test-host-inventory # Complete utility and residual ownership consistency
make test-host-utilities # Stock-host integration, identities and known gaps
make test-host-filesystem # Bounded filesystem/pathname provider witnesses
make test-host-filesystem-audit # Strict stock Issue-8 pathname audit
make test-host-filesystem-residual # Private permission, magic, byte and stdout-fault checks
make test-host-filesystem-isolated # Private allocation graphs, numeric magic and subsecond dates
make test-host-filesystem-recursive # Declined children and nested rm decisions
make test-host-filesystem-metadata # Measured metadata and exact timestamp checks
make test-host-filesystem-path-limits # Measured total pathname byte boundaries
make test-host-filesystem-creation # Child masks and final directory/FIFO modes
make test-host-filesystem-cwd-logical # Inherited-PWD fallback after cwd rename/removal
make test-host-formatted # Catalogs, format/resource regressions and exec thresholds

make test-host-permissions # Predicate, mode, ownership and identity assertions

make test-host-terminal # Stock terminal-provider checks (strict failures retained)
make test-host-terminal-profile # Qualified bounded PTY/session-record checks
make test-host-filesystem-ls-operands # Mixed ls operands and symlink following
make test-host-profile   # Opt-in qualified utilities, strict gaps and boundaries
make test-host-filesystem-ls-sockets # Measured socket inode/type rendering
make test-host-filesystem-removal # rmdir parent graphs, permissions and continuation

make test-host-text      # Strict bounded text/byte utility subset
make test-host-text-audit # Required-contract audit (retains current provider failures)

make test-host-languages # Bounded host language/editor/xargs contracts

make host-catalog-fixtures # Shared verified locales/catalogs; no shell build
make host-locales       # Locale-only setup for dependent tracks
make test-host-catalogs  # Bounded locale/catalog subset; private Linux locales
make test-host-catalog-contracts # Strict complete retained case set (no failure exclusions)
make test-host-service-harness # Service fixture timeout/failure cleanup
make docker-test-host-services # Disposable scheduler/mail/log/print service witnesses
make test-evaluation # Evaluation, lookup, aliases, and remaining utilities
make test-builtins # Replacement state builtins and executor integration
make test-state-builtins # Clause-mapped runtime state and utility evidence
make test-state-edges # Startup/fault, directory, permission and locale evidence
make test-state    # Replacement shell-state API checks only
make test-execution-evidence # Clause-mapped execution/redirection/control witnesses
make test-redirection-edges # Controlled open errors, retries and noclobber races
make test-execute  # Replacement command, assignment, and redirection API checks
make test-pipeline # Concurrent pipeline, stage-status, and failure-cleanup checks
make test-control  # Conditionals, loops, case, functions, and failure cleanup
make test-context  # Lists, groups, background ownership, and cleanup checks
make test-kill-job-state # Partial signal failures preserve correct per-stage state
make test-jobs     # Job builtins, retained statuses, idle reaping, and failure checks
make test-signal-edges # Inheritance/delivery matrix, public waits, group and permission edges
make test-traps    # Trap/exit runtime, signal contracts, inherited ignores and waits
make test-jobs-signals # Combined jobs, signals, traps and terminal evidence
make test-jobs-pty # Process groups, terminal signals, stop/resume, and restoration
make test-runtime  # Cross-mode invocation/status behavior
make test-redirection-offset # Sparse-file offset and resource-limit boundaries
make test-locale-pathname # Shell locale, pathname and controlled read-error evidence
make test-portability # Locale, large input, sparse files, bounded generated cases
make test-prompt   # Interrupted and partial primary/continuation prompt writes
make test-runtime-pty # Shell prompts, EOF, and exit errors on a terminal
make test-pty      # Shell terminal behavior, prompts, EOF, and exit errors
make test-harness  # Test the runner's failure detection and cleanup
make docker-test   # Build and run the selected fixtures in a Linux container
make docker-test-pty # Build and run the selected terminal fixtures in Linux
```

`make test` includes module API and controlled failure checks, plus strict
runtime fixtures against `./cshell` in all three input modes. `make test-pty`
runs the terminal suite. The focused `test-runtime` and `test-runtime-pty`
targets select the same public executable. Alternate executables and suites can
be selected with `TEST_*` and `PTY_TEST_*` variables. The job suite exercises terminal signals and foreground ownership through cshell;
harness self-tests separately validate the runner with helper programs.

The Docker path requires Docker with a running Linux engine and uses its own
compiler and Python. Native Linux, native macOS, and Docker checks also run
in CI. [Supplementary Homelab CI](docs/homelab-ci.md) uses the private GitLab
mirror and a local Linux runner. See [Testing](docs/testing.md) for fixture authoring, executable selection,
resource limits, direct Docker commands, and troubleshooting.

## Where to start

| Task | Read |
| --- | --- |
| Find the next implementation ticket | [Ticket index](docs/tickets/README.md) |
| See dependencies and parallel work | [Visual implementation plan](docs/implementation-plan.md) |
| Create a branch or contribute a change | [Contributing](CONTRIBUTING.md) |
| Run native or Docker tests | [Testing](docs/testing.md) |
| Understand the code and planned modules | [Architecture](docs/architecture.md) |
| Use replacement input and invocation APIs | [Input and invocation](docs/input-and-invocation.md) |
| Run the shell and understand its limits | [Runtime behavior](docs/candidate-runtime.md) |
| Use replacement tokens, words, and parser handoffs | [Lexer and words](docs/lexer-and-words.md) |
| Parse complete commands and inspect owned trees | [Parser and AST](docs/parser-and-ast.md) |
| Store aliases and substitute command words | [Aliases](docs/aliases.md) |
| Use owned shell variables and parameters | [Shell state](docs/shell-state.md) |
| Expand structured words with quote provenance | [Value expansion](docs/value-expansions.md) |
| Execute prepared commands and restore redirections | [Simple-command execution](docs/execution.md) |
| Execute loops, conditionals, and functions | [Control flow](docs/control-flow.md) |
| Use evaluation and utility builtins | [Evaluation builtins](docs/evaluation-builtins.md) |
| Use invocation and runtime options | [Shell options](docs/shell-options.md) |
| Use interactive jobs and job builtins | [Job control](docs/job-control.md) |
| Check the POSIX target and known gaps | [POSIX tracking](docs/posix.md) |
| Browse all project documentation | [Documentation index](docs/README.md) |
| Find project context as an agent | [Agent entry point](AGENTS.md) |

## Repository layout

```text
include/cshell/   Internal module interfaces
src/main.c       Invocation, complete-command loop, prompts, and final status
src/input.c      Replacement physical-line input sources
src/invocation.c Replacement invocation and operand mapping
src/lexer.c      Replacement tokens, word fragments, and parser handoffs
src/character.c  Startup lexical and current-locale character decoding
src/parser.c     Replacement complete-command parser and here-documents
src/ast.c        Owned syntax trees and cleanup
src/alias.c      Alias storage and alias/unalias handlers
src/state.c      Replacement variable, parameter, and state storage
src/expand.c     Replacement value expansion with quote provenance
src/fields.c     Final field splitting and quote removal
src/pathname.c   Component-wise filename generation
src/arithmetic.c Checked signed-long arithmetic evaluation
src/stack.c      Native stack bounds and resource headroom
src/quote.c      Shared dollar-single-quote escape decoding
src/builtin.c    Replacement state builtin handlers
src/utility.c    Read, getopts, umask, times, and resource-limit handlers
src/prepare.c    Context-sensitive command preparation and lazy substitution handoff
src/execute.c    Execution contexts, assignment scopes, dispatch, capture, and pipelines
src/redirect.c   Ordered descriptor operations and restoration
src/jobs.c       Process groups, terminal ownership, job statuses, and builtins
src/traps.c      Trap actions, signal flags, dispositions, and listing
docs/            Architecture, POSIX tracking, and implementation tickets
tests/           Module fixtures, pipe/PTY behavioral runner, and self-tests
build/           Object files and generated test fixtures (ignored by Git)
```

[CSH-039](docs/tickets/CSH-039-legacy-retirement.md) makes the replacement runtime
the only `cshell` implementation. The legacy sources, scanner build rules,
internal candidate executable, and prototype test allowances are removed.
Historical tickets and Git history retain the previous implementation record.
CSH-026 replaces the bounded literal adapter with context-sensitive expansion.
CSH-041 adds arithmetic-first lexer replay for ambiguous `$((` input; new
modules follow POSIX requirements and explicit ownership contracts.

Originally authored by Mitchell Elliott.

The [CSH-012 requirement, defect, platform and documentation review](docs/conformance-acceptance-review.md) records the current acceptance decisions and open limitations.

[CSH-012 audit closure](docs/conformance-closure.md) records complete requirement accounting and scoped defect dispositions; known implementation gaps remain open.

`make test-host-filesystem-touch-permissions` checks CSH-112 ordinary owner-mode touch permissions, explicit timestamps and operand continuation in direct execution and all shell input modes. See [CSH-112 evidence](docs/evidence/csh-112/README.md).

`make test-host-filesystem-touch-current` checks CSH-113 touch creation modes and bounded current-time behavior in direct execution and all shell input modes. See [CSH-113 evidence](docs/evidence/csh-113/README.md).

`make test-host-filesystem-touch-objects` checks CSH-114 directory/FIFO timestamps and namespace-error continuation in direct execution and all shell input modes. See [CSH-114 evidence](docs/evidence/csh-114/README.md).

`make test-host-filesystem-ls-operands` qualifies mixed `ls` operands and operand/entry symlink following with independent inode/type probes. See [CSH-121 evidence](docs/evidence/csh-121/README.md) for scope and retained stock failures.

`make test-host-filesystem-ls-names` checks CSH-122 literal and `-q` C-locale filename rendering, inode/type columns, original-name sorting, preserved objects and cleanup in all four execution modes.

`make test-host-filesystem-ls-output` checks CSH-123 independently armed `ls` stdout errors, preserved private objects and cleanup in all four execution modes.

`make test-host-filesystem-ls-ctime-links` checks CSH-135 measured link and referent change-time sorting, -H/-L selection and exact long fields in all four execution modes. See [CSH-135 evidence](docs/evidence/csh-135/README.md).

`make test-host-filesystem-ls-nanosecond-links` checks exact subsecond symbolic-link/referent time sorting in all four execution modes. See [CSH-137 evidence](docs/evidence/csh-137/README.md).

`make test-host-filesystem-ls-sort-precedence` checks CSH-138 last-option
precedence for `ls -S`/`-t` on links and referents, in direct execution and all
three shell modes. See [CSH-138 evidence](docs/evidence/csh-138/README.md).

`make test-host-filesystem-ls-time-selectors` checks CSH-139 time-selector/sort-key
interactions on links and referents in all four execution modes. See
[CSH-139 evidence](docs/evidence/csh-139/README.md).

`make test-host-filesystem-ls-dangling` checks independently probed dangling
symlinks, link-following precedence, diagnostics and continuation in direct
execution and all three shell modes. See [CSH-140 evidence](docs/evidence/csh-140/README.md).

`make test-host-filesystem-ls-cyclic` checks CSH-141 self and mutual symbolic-link cycles, independent ELOOP probes, physical metadata and selected-provider error continuation in all four execution modes. See [CSH-141 evidence](docs/evidence/csh-141/README.md).

`make test-host-filesystem-ls-link-limits` checks CSH-142 measured acyclic symlink resolution boundaries, exact listings and failed-dereference continuation in all four execution modes. See [CSH-142 evidence](docs/evidence/csh-142/README.md).

`make test-host-filesystem-ls-recursive-cycles` checks CSH-145 bounded recursive directory cycles, harmless aliases, selected-provider continuation and cleanup in all four execution modes. See [CSH-145 evidence](docs/evidence/csh-145/README.md).
