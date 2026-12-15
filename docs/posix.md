# POSIX target and tracking

Current audit disposition: [CSH-012 closure](conformance-closure.md),
[complete utility inventory](host-system-inventory.md), and [defect dispositions](defect-dispositions.md).

The [CSH-012 acceptance review](conformance-acceptance-review.md) at `c8c1c91`
records current requirement gaps, defect ownership, platform results and documentation corrections.

## Target

cshell targets the shell language and `sh` behavior in POSIX.1-2024 (Issue 8).
It currently implements a bootstrap subset. No complete conformance claim is made.

## Selected profile

The current target is the base Shell Command Language and `sh` utility. The
optional User Portability Utilities (UP) and XSI groups are not selected. cshell
already implements some job-control and XSI-associated commands, but those
features do not establish either complete option group. The conditional rows
remain in the [utility and option map](posix-utilities.md); selecting either
group later reopens its full linked set of requirements. This profile decision
does not exclude base requirements or make the current shell conforming.

Normative references:

- [Shell Command Language](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html)
- [sh utility](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/sh.html)
- [Shell and Utilities introduction](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap01.html)

Use the selected edition when evaluating behavior. Issue 8 includes
dollar-single-quote syntax and the `pipefail` option. Track optional facilities
and implementation-defined choices explicitly as coverage grows. A shell
implementation's compliance is separate from certification of an entire system.

## Requirements and evidence

The [requirements matrix](posix-matrix.md) inventories the shell language and
`sh` contract using stable IDs, precise Issue 8 sources, scope decisions,
implementation owners, planned fixtures and current evidence. Its companion
[utility and option map](posix-utilities.md) covers special/intrinsic utilities,
host dependencies and conditional profiles. Use [requirements by ticket](posix-owners.md)
to find a ticket's rows, or follow a row's owner and evidence links in the other
direction.

[Evidence conventions](posix-evidence.md) define missing, implemented, verified
and inapplicable states, exact smoke-test limits, and a reproducible differential
example. Unimplemented requirements and pending scope decisions remain open.
Reference-shell output does not establish expected results or cshell conformance.
Ticket lifecycle status continues to live in the [ticket files](tickets/README.md).
The [independent CSH-037 review](audit-review.md) accounts for all 131 rows:
115 applicable rows were allocated to evidence owners CSH-046–CSH-052,
and 16 rows retain the documented UP/XSI exclusions. Completing this audit does
not turn those open evidence limitations into passing conformance requirements.
The [current CSH-012 reconciliation](evidence-reconciliation-current.md) records
CSH-049 completion, CSH-050 platform acceptance, CSH-064 host ownership, and
current versus historical validation. The original audit allocation and
[earlier reconciliation](evidence-reconciliation.md) remain historical snapshots. CSH-057's later
[formal retention disposition](evidence/csh-057-retention-disposition/README.md)
allows its scoped completion while retaining an unknown-cause historical failure
and explicit reopening conditions. The ticket subsequently reopened; a
[later hosted trace and test-budget repair](evidence/csh-057-retention-budget/README.md)
now establishes aggregate exhaustion during short operations in that captured
run. The [terminal fixture repair](evidence/csh-057-terminal-crash-notification/README.md)
then isolates a reproduced inherited crash-handler dependency; the original
handler remains unconfirmed. The [PTY teardown follow-up](evidence/csh-057-pty-teardown/README.md)
then repairs a reproduced unread-output exit dependency and scoped aggregate
budgets. [Final hosted verification and integration](evidence/csh-057-final-verification/README.md)
complete CSH-057 while retaining its recurrence policy and historical unknowns.
CSH-136 resolved the exit-operand timeouts. The [CSH-054 investigation](evidence/csh-054/resume/README.md)
records separate dispositions for the three earlier transcript failures.
CSH-050 and CSH-012 keep their separate gates.

## Runtime baseline

This summary describes the public replacement runtime after CSH-039. The
requirement matrix retains its recorded historical baseline and detailed planning;
standalone module evidence does not establish runtime feature support.

| Area | Current evidence / gap | Owning tickets |
| --- | --- | --- |
| Build and source organization | One runtime; legacy sources and scanner dependencies removed | [CSH-039](tickets/CSH-039-legacy-retirement.md) |
| Memory and process safety | Module ownership, allocation failures, descriptor restoration, and child cleanup fixtures | [CSH-016](tickets/CSH-016-input-and-invocation.md), [CSH-019](tickets/CSH-019-simple-command-redirections.md), [CSH-020](tickets/CSH-020-pipeline-lifecycle.md) |
| Invocation and input | String/script/stdin, EOF, interactive detection, strict output, and final statuses | [CSH-018](tickets/CSH-018-status-and-cli-integration.md), [Runtime behavior](candidate-runtime.md) |
| Token recognition and quoting | Structured words, quote provenance, and integrated expansion | [CSH-004](tickets/CSH-004-lexer-and-words.md) |
| Grammar and command composition | Lists, groups, control flow and functions run through the replacement AST; full conformance audit remains open | [CSH-005](tickets/CSH-005-parser-and-ast.md), [CSH-021](tickets/CSH-021-lists-and-execution-contexts.md), [CSH-028](tickets/CSH-028-control-flow-and-functions.md) |
| Execution and redirections | Literal commands, external lookup/statuses, ordered redirections, concurrent pipelines | [CSH-019](tickets/CSH-019-simple-command-redirections.md), [CSH-020](tickets/CSH-020-pipeline-lifecycle.md) |
| Variables and execution state | Owned state, environment import, literal assignments, state builtins | [CSH-007](tickets/CSH-007-variables-and-parameters.md) |
| Word expansion | Integrated value/field expansion, substitutions, here-documents, and arithmetic-first replay; milestone complete | [CSH-008](tickets/CSH-008-word-expansion.md) |
| Compound commands and functions | Parsing and runtime control flow, function lifetimes, and control transfer fixtures | [CSH-009](tickets/CSH-009-compounds-and-functions.md) |
| Builtins, aliases, and options | State/evaluation builtins, aliases and [shell options](shell-options.md); full conformance audit remains open | [CSH-010](tickets/CSH-010-builtins-options-and-aliases.md) |
| Signals, interactive mode, and jobs | Process groups, terminal handoff, job builtins, traps, input interrupt recovery, and hangup policy; full conformance audit pending | [CSH-034](tickets/CSH-034-job-control.md), [CSH-035](tickets/CSH-035-traps-and-signal-semantics.md) |
| Conformance evidence and portability | Native/Docker module and runtime fixtures, plus [locale, large-input and sparse-file probes](testing.md#portability-audit-probes); full requirement-level verification remains open | [CSH-037](tickets/CSH-037-portability-audit.md), [CSH-042](tickets/CSH-042-locale-semantics.md), [CSH-043](tickets/CSH-043-redirection-offset.md), [CSH-044](tickets/CSH-044-intermittent-bg-prompt.md), [CSH-045](tickets/CSH-045-jobs-fixture-timeout.md), [explicit coverage owners](audit-review.md) |

Legacy syntax such as `|&` and `>>&` must not be used as evidence of POSIX
coverage or retained as compatibility requirements. New modules take their
contracts from the standard. [CSH-039](tickets/CSH-039-legacy-retirement.md)
removes the old runtime without waiting for full POSIX coverage; unsupported
constructs must fail explicitly until their implementation tickets are complete.

## Replacement compound-syntax evidence

CSH-027 extends the [parser/AST API](parser-and-ast.md) to conditionals, loops,
case clauses (including POSIX.1-2024 `;&`), and function definitions. Structural
fixtures preserve words, redirections, source positions, and nested here-documents;
allocation-failure checks cover partial compound trees. CSH-028 adds
[execution evidence](control-flow.md) for control flow, function storage and
invocation, expansion, redirection lifetimes, and error cleanup. Full conformance
remains open; dot-script and trap integration subsequently landed in CSH-031/035,
with residual execution checks in CSH-055.

## Replacement value-expansion evidence

CSH-024 adds [module-level value expansion](value-expansions.md), with checked
parameter/tilde/arithmetic behavior, quote provenance, and dollar-single-quote
decoding. CSH-025 adds IFS field splitting, pathname generation, protected empty
fields, and explicit failure/interruption cleanup at the module level. CSH-026
integrates these APIs with substitutions, context-sensitive command preparation
and here-documents; [its evidence](tickets/CSH-026-substitution-and-heredoc-integration.md)
covers public runtime behavior and resource cleanup. CSH-041 adds arithmetic
ambiguity replay with lexer/parser fault sweeps and public cross-mode cases.
The [CSH-047 clause/condition map](expansion-evidence.md) reconciles exact
runtime/API witnesses, numeric/encoding policies and remaining limits.
Standalone API fixtures and selected integration cases do not establish shell
conformance.

## Replacement execution evidence

CSH-019 adds [module-level simple-command execution](execution.md), with
lookup/status conversion, owned children, ordered file/descriptor/here-document
redirections, and parent builtin restoration. CSH-026 replaces its initial literal
adapter with context-sensitive preparation. CSH-023 adds prefix
assignment categories, selective restoration, and readonly error handling, with
real external environment probes and resolved builtin/function dispatch fixtures.
CSH-029 adds the state builtin family and utility inventory. CSH-028/031 and
CSH-048/049 record integrated function and builtin semantics.
The public runtime uses integrated expansion and state builtins.

CSH-020 adds replacement pipeline API evidence through `make test-pipeline`:
concurrent multi-stage execution, default last-stage status and negation,
builtin subshell isolation, explicit redirection precedence, and partial-launch
child/descriptor cleanup. Every stage's raw and converted status is retained.
These API checks use `build/tests/execute_fixture`; CSH-018/CSH-039 also test
pipelines through the public `cshell` in all input modes. CSH-032 implements `pipefail`, with the CSH-051 option-context evidence; CSH-034 adds runtime process groups and job control. CSH-021 adds compound
stages as described below.

## Replacement context evidence

CSH-021 adds public-runtime and API evidence through `make test-context` for sequential and
AND/OR lists, brace/subshell state isolation, group redirection lifetimes,
compound pipeline stages, asynchronous return and background PID ownership.
Synchronization-based reaping checks and allocation/pipe/fork/wait injection
cover cleanup. Background PID storage and `$!` expansion are implemented and
covered by the expansion and jobs suites. CSH-034 adds retained wait statuses, idle SIGCHLD reaping and job
control through the optional runtime job manager. See [Execution contexts](execution.md#lists-groups-and-background-contexts).

## Replacement alias evidence

CSH-030 adds [alias storage, direct handlers, and token/AST substitution](aliases.md),
including recursive suppression and complete-command timing fixtures. CSH-031
adds [executed-script validation](evaluation-builtins.md) through the dispatcher,
nested dot/eval, functions, command lookup, and substitutions.

## Evidence required

As a feature is implemented, link its specific specification section and tests
from the owning ticket. Record the supported behavior, remaining cases, and any
implementation-defined decisions. A passing example is evidence for that case,
not every requirement in a section.

The test harness should compare observable output, exit status, filesystem
effects, and completion within a timeout. Fix the locale and environment when
needed for deterministic cases. Use pseudo-terminals for terminal behavior.

Differential tests against other shells help find discrepancies. Their output is
not the authority: use the standard to resolve differences and avoid asserting
one result where behavior is unspecified. Record reference-shell versions,
especially when testing Issue 8 additions.

Before claiming the target is covered, refine each matrix family into its full
fixture inventory, link passing results, close documented gaps, and validate on
the supported systems. Sanitizers and Linux/macOS builds are complementary safety and
portability checks, not substitutes for language conformance tests.

See [Testing](testing.md) for the current native and Docker entry points and
their intentionally limited smoke coverage.

## Job-control evidence

CSH-034 adds [job control](job-control.md) through the persistent runtime context.
Native and Docker script/PTY checks cover job builtins, process groups, terminal
signals, stopping/resuming, terminal modes, idle reaping, and failure cleanup.
CSH-035 adds [trap and signal evidence](traps-and-signals.md) for inheritance,
parser interruption, and exit/hangup policy. The combined tests do not by
themselves establish full conformance for the CSH-011 milestone.

## CSH-086 owned-terminal overwrite decisions

CSH-086 adds bounded C-locale owned-PTY cp/mv decisions to U-034/U-040.
The selected cp source repair and separate stock failures are recorded in
[evidence](evidence/csh-086/README.md). [CSH-091](tickets/CSH-091-filesystem-environment-residuals.md)
retains every unsupplied environment; no whole utility contract is qualified.

## CSH-087 operand and recursive decisions

CSH-087 extends U-034/U-040 with 68 bounded multi-operand, recursive terminal,
and same-device directory assertions. Exact provider provenance and the separate
stock failures remain required. [Evidence](evidence/csh-087/README.md) records
both platforms. [CSH-091](tickets/CSH-091-filesystem-environment-residuals.md)
retains every unsupplied contract, including all four original conditions.

## CSH-088 measured metadata and timestamp environments

CSH-088 adds 64 U-034/U-040 assertions through direct exec and cshell string,
file and stdin modes. Private lstat measurements check numeric ls listings
for regular files, hard links, directories, FIFOs and symlinks. Authored sizes
and independently read-back access/modification timestamps check sorting,
C-locale ties and reversal. Exact nanosecond readback precedes find -newer
comparisons before, equal to and after the reference, including -H/-L reference
symlinks. Setup and cleanup failures are failures, never profile allowances.

[CSH-088 evidence](evidence/csh-088/README.md) records both platforms and
separate stock failures. [CSH-091](tickets/CSH-091-filesystem-environment-residuals.md)
owns each remaining environment and all four original conditions. Whole
utility contracts, non-C collation, live-clock age boundaries, mount/depth
limits, ACLs, capacity exhaustion and libc-internal faults remain unqualified.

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
[CSH-091](tickets/CSH-091-filesystem-environment-residuals.md) owns every remaining
utility environment and all four retained conditions. These cases do not
qualify arbitrary branching, depth/path exhaustion, mounts, races, non-C prompts,
ACLs, quotas, real filesystem exhaustion, libc-internal faults or whole utilities.

## CSH-090 total pathname boundaries

`make test-host-filesystem-path-limits` adds eight cases / 32 strict U-034/U-040
assertions in direct, string, file and stdin modes. CSH-090 supplies 32 total pathname
byte assertions: the selected filesystem PATH_MAX and portable 256-byte limit, operand
lengths limit-1, limit and limit+1 (the limit includes NUL), plus diagnostic
continuation across two invalid operands and a valid missing operand. Independent
pathconf and unnormalized stat probes distinguish kernel ENAMETOOLONG from the portable
policy. Components are at most two bytes; no deep tree or filesystem exhaustion is
exercised.

The full selected profile requires these assertions without allowances. No selected
provider or build configuration changes. All other individual environments and the four
original retained conditions remain open under
[CSH-091](tickets/CSH-091-filesystem-environment-residuals.md). See [CSH-090
evidence](evidence/csh-090/README.md) for native/Linux results.

## CSH-092 creation masks and final permissions

`make test-host-filesystem-creation` adds 26 cases / 104 strict U-034/U-040
assertions through direct exec and cshell string, file and stdin modes. A child
helper sets masks 027, 077 or 777, reads back the mask, and independently creates
a directory and FIFO to prove its effect before execing the inventoried provider.
The oracle checks final object types and modes, preserved existing data and parent
identity, output channels, status, and cleanup. Symbolic removal, sequential copies,
conditional execute, existing-middle continuation and two-level mkdir parents
are bounded witnesses. Six harness regressions check corrupted evidence, partial
setup, failed exec, wrong probes and timeout cleanup.

See [CSH-092 evidence](evidence/csh-092/README.md) for native/Linux results and
provider provenance. [CSH-117](tickets/CSH-117-filesystem-environment-residuals.md)
retains each unsupplied contract and all four original conditions. Final-state
checks do not observe transient permissions, qualify every symbolic mode, ACL
inheritance, privilege, arbitrary graphs, capacity or whole utilities.

### Output errors (CSH-093)

CSH-093 supplies 32 external pwd output-error assertions on macOS and 56 pathname
utility assertions on Linux: closed stdout EBADF and readerless-pipe EPIPE for pwd -P,
-L, -L -P and -P -L, plus Linux virtual-device ENOSPC for those forms and
basename/dirname. PWD is unset, so logical forms fall back to the physical cwd. Child-
only kernel probes precede exact provider exec. These cases do not supply libc-internal
faults, actual filesystem exhaustion, logical namespace changes or arbitrary output
failures.

`make test-host-filesystem-output` requires zero allowances. See
[CSH-093 evidence](evidence/csh-093/README.md). All four original conditions remain open under CSH-117.

### Logical cwd fallback (CSH-094)

CSH-094 supplies 48 external pwd assertions after leaf/parent rename/removal, with default options, -L and -P -L. The helper observes unchanged inherited PWD: absent for direct exec or naming the fixture root for shell modes, independently distinct from the cwd inode. It never sets or unsets PWD. Physical resolution or ENOENT is measured before exact provider exec. Valid logical symlink paths, arbitrary namespace races, inaccessible ancestors, path limits and allocation failures remain unqualified.

`make test-host-filesystem-cwd-logical` runs the focused cases. The full selected
profile requires them with zero allowances; all earlier assertions and provider
sources/build flags remain unchanged. Five harness regressions exercise immutable
specifications, corrupted markers and result channels, setup/exec failures,
inappropriate inherited PWD and timeout/reaping/cleanup. See
[CSH-094 evidence](evidence/csh-094/README.md). All unsupplied environments and
four original conditions remain open under
[CSH-117](tickets/CSH-117-filesystem-environment-residuals.md).

### Authored numeric magic boundaries (CSH-095)

CSH-095 supplies 46 authored file magic cases / 184 assertions for native signed byte/short minima and maxima, comparisons across zero, masks and bit tests on negative values, hexadecimal/octal short constants, complete/truncated numeric fields and first-match/continuation order within one database. Exact sample bytes, native ABI widths, channels, status and unchanged input effects are retained. Other types/widths, unsigned ranges, cross-database -m/-M/-d precedence, default classification, encodings and locales remain unqualified.

`make test-host-filesystem-magic` runs the focused cases. They are also mandatory
in the full selected profile with zero allowances. See [CSH-095 evidence](evidence/csh-095/README.md).
All four original U-040 conditions and every unsupplied environment remain open
under [CSH-117](tickets/CSH-117-filesystem-environment-residuals.md); utility/libc/platform
vendors retain implementation ownership. Historical evidence is unchanged.

## Calendar timestamps (CSH-096)

CSH-096 supplies 40 touch calendar cases / 160 assertions for the Epoch, two-digit years 70/99/00/68, omitted seconds, leap day, second-60 year rollover, the required January 2038 date and the signed-32-bit timestamp boundary. Integer UTC calendar arithmetic supplies expected timestamps; exact target and unequal fractional baselines are independently read back on the target inode before execution. Default, -a, -m and explicit -a -m selections require exact timestamps, empty channels, zero status and unchanged content. Other date/timezone forms, current-time tolerances, unsupported timestamp errors, arbitrary symlink graphs and permission/ACL boundaries remain unqualified.

See [CSH-096 evidence](evidence/csh-096/README.md). Every remaining contract and
all four retained U-040 conditions belong to [CSH-117](tickets/CSH-117-filesystem-environment-residuals.md).

## Reference timestamps and alias graphs (CSH-097)

CSH-097 supplies 28 touch reference cases / 112 assertions for distinct access/modification timestamps, regular and symlink-chain references, hard-linked and symlink-chain operands, all four field selections, and silent -c continuation past missing/dangling paths. Exact nanoseconds and inode relationships are independently probed before execution; post-exec metadata is captured before content reads. Reference files, link texts, inode identities and unselected fields must remain unchanged. Arbitrary graphs, creation/current-time tolerances, unsupported timestamps, races and permission/ACL errors remain unqualified.

See [CSH-097 evidence](evidence/csh-097/README.md). All 21 full utility contracts
and four original U-040 conditions remain open under
[CSH-117](tickets/CSH-117-filesystem-environment-residuals.md).

## CSH-098 date forms and fixed timezones

CSH-098 supplies 64 touch date-form cases / 256 assertions for period/comma fractional seconds down to one nanosecond, T/space separators, absent-zone fixed TZ interpretation, Z overriding nonzero TZ, and -t fixed-zone rollover. Independently authored UTC fields and integer fractions are exactly read back on the target inode before execution; all four field selections require exact timestamps, unchanged identity/mode/content and empty channels. DST transitions, timezone databases, arbitrary fractions/ranges, creation/current-time tolerances, races and permission/ACL errors remain unqualified.

The U-034 direct-exec and U-040 default contracts retain their existing evidence.
[CSH-117](tickets/CSH-117-filesystem-environment-residuals.md) owns all unsupplied
environments and the four original U-040 conditions. See [CSH-098 evidence](evidence/csh-098/README.md).

CSH-099 adds 104 touch cases / 416 assertions for explicit POSIX daylight-saving
rules, using unique local times around northern and southern transitions,
seasonal offsets, -d/-t forms and Z overrides. Exact UTC expectations, inode
probes and channel/status/effect checks are mapped in the current filesystem
section inventory. See [CSH-099 evidence](evidence/csh-099/README.md).
U-034 and U-040 remain partial; [CSH-117](tickets/CSH-117-filesystem-environment-residuals.md)
owns all unsupplied environments and the four retained conditions.

## CSH-100 Julian and numbered day rules

CSH-100 supplies 128 touch cases / 512 assertions for explicit POSIX Jn and zero-based n daylight-saving rules across common and leap years, including default 02:00 transitions and unique times before/after the authored changes. Independently authored UTC fields and exact target-inode timestamp probes supply the oracle for -d/-t and all four field selections. Skipped/repeated times, arbitrary rule values and transition times, timezone databases, timestamp ranges, creation/current-time tolerances, races and permission/ACL errors remain unqualified.

See [retained evidence](evidence/csh-100/README.md). All remaining contracts and four original U-040 conditions
remain open under CSH-117; no whole-utility qualification is claimed.

## CSH-101 explicit transition clocks and offsets

CSH-101 supplies 96 touch cases / 384 assertions for explicit M/J/n transition clocks, minute/second standard and daylight offsets, 45-minute-10-second and 30-minute-15-second advances, and negative/next-day transition times. Independently authored UTC fields and exact target-inode probes supply the oracle for -d/-t and all four field selections. Skipped/repeated times, arbitrary rules and offsets, timezone databases, timestamp ranges, creation/current-time tolerances, races and permission/ACL errors remain unqualified.

See [retained evidence](evidence/csh-101/README.md). All remaining contracts and
four original U-040 conditions remain open under CSH-117.

The selected touch provider is GNU coreutils 9.7 linked with pinned IANA tzcode 2025b. Both Apple touch and the installed GNU touch using Darwin conversion return wrong timestamps for the authored previous-day start and next-day end boundaries (64 stock assertions). Preserve these failures separately and require all 384 new assertions without allowances for the selected provider. The replacement does not qualify arbitrary timezone rules or databases.

## CSH-102 string magic and offset boundaries

CSH-102 supplies 91 file string-magic cases / 364 assertions for required backslash and control-character escapes, one/two/three-digit octal escapes including NUL and byte 255, decimal/octal/hexadecimal offsets, exact/trailing/mismatched/truncated fields and at/past-EOF boundaries. Independently authored bytes, exact channels/status and unchanged sample/database contents supply the oracle. Other types/widths, unsigned ranges, multiple databases, default classification, arbitrary encodings/locales and utility resource failures remain unqualified.

See [retained evidence](evidence/csh-102/README.md). U-034/U-040 remain partial;
all 21 utility residuals and four original conditions remain owned by
[CSH-117](tickets/CSH-117-filesystem-environment-residuals.md).

## CSH-103 magic-message qualification

CSH-103 supplies 108 file magic-message cases / 432 assertions for native signed byte/short and string printf-style descriptions at top level and in continuations. Literal expected bytes cover signs, width, precision, zero padding, decimal/octal/hexadecimal output, alternate forms, characters and literal percent signs. Exact channels/status, pre-exec readback and unchanged sample/database contents supply the oracle. The pinned file 5.46 provider repairs one-byte magic dispatch, bounded format validation and textual rule order; original stock failures remain separately retained. Other types/widths, unsigned ranges, multiple databases, arbitrary formats/encodings/locales and utility resource failures remain unqualified.

All 21 residual utility contracts and four original U-040 conditions remain open in
[CSH-117](tickets/CSH-117-filesystem-environment-residuals.md).
See [CSH-103 evidence](evidence/csh-103/README.md) for provider provenance, strict results and stock failures.

## CSH-106 opaque link bytes

CSH-106 supplies 1088 readlink cases / 4352 assertions: each non-NUL byte, authored valid and invalid UTF-8 sequences, embedded newlines and shell metacharacters, and mixed targets of 255/256/257/511/512/513/1023 bytes, in C and an installed UTF-8 locale, with and without -n. Authored output bytes are independent of the provider; pre-exec lstat/readlink probes establish stored bytes, and post-exec probes require unchanged inode, mode, size and contents. Exact channels/status and cleanup are mandatory.

Arbitrary byte sequences and locale repertoires, libc-internal allocation failures, true filesystem limits, namespace races and other error environments remain unqualified. U-034/U-040 remain partial; [CSH-117](tickets/CSH-117-filesystem-environment-residuals.md) owns all residuals. See [retained evidence](evidence/csh-106/README.md).

## CSH-107 omitted-who creation modes

CSH-107 supplies 72 mkdir/mkfifo cases / 288 assertions for symbolic creation modes with omitted who under independently proved child-only masks 027, 077 and 777. Authored literal modes cover masked addition/removal, copy addition/removal/assignment, conditional execute, empty assignment and multiple actions, alongside explicit-who controls. Exact channels/status, final type/mode and cleanup are required. The selected pinned GNU coreutils 9.7 creation utilities replace Apple providers that retain masked group bits during copy assignment.

Further symbolic-mode and parent graphs, special-bit modes, transient permissions, ACL inheritance, other identities, path/depth limits and capacity exhaustion remain unqualified; FIFO transfer is outside creation. U-034/U-040 remain partial; [CSH-117](tickets/CSH-117-filesystem-environment-residuals.md) owns all residuals. See [retained evidence](evidence/csh-107/README.md).

## CSH-108 bounded parent graphs

CSH-108 supplies 60 mkdir -p cases / 240 assertions for shared parents, repeated operands, existing directory symlinks and continuation after regular-file or dangling-symlink prefix obstructions. Literal final and intermediate modes under independently proved child-only masks 027, 077 and 777 cover default, numeric, empty and copy-assignment modes. Existing directory, file and link identities/modes and contents are preserved; output, status, effects and cleanup are required.

Further mode/parent graphs, special bits, transient permissions, ACL inheritance, other identities, path/depth limits, namespace races and capacity exhaustion remain unqualified. All 21 utility dispositions and four original U-040 conditions remain open under [CSH-117](tickets/CSH-117-filesystem-environment-residuals.md). See [retained evidence](evidence/csh-108/README.md).

## CSH-109 directory removal graphs

CSH-109 adds 19 rmdir cases / 76 assertions for ordered child and sibling
removal, parent chains, nonempty ancestors, duplicate/shared operands and
continuation after errors. Independent rmdir probes require EACCES for private
owner-mode write/search denial before dispatch. Removed paths and preserved
identities, modes, bytes and links, channels/status and cleanup are mandatory.
Native Apple and Linux GNU rmdir need no provider override.

U-034/U-040 remain partial. Arbitrary graphs, credentials/ACLs, mounts, total
depth/path boundaries, namespace races, other filesystem failures and diagnostic
locales remain open under [CSH-117](tickets/CSH-117-filesystem-environment-residuals.md).
See [CSH-109 evidence](evidence/csh-109/README.md).

## CSH-110 link destination graphs

CSH-110 supplies 29 ln cases / 116 assertions for directory and directory-symlink destinations, literal symbolic-link contents, explicit -L/-P precedence for valid/dangling source links, physical links to directory symlinks, and continuation past missing sources and existing file/link/dangling/FIFO/directory destinations. Forced replacement and same-entry refusal require exact inode relationships, link counts, preserved identities/modes/bytes, channels, status and cleanup. The selected unmodified GNU coreutils 9.7 ln preserves same-entry symbolic sources that Apple ln -fs incorrectly replaces; stock failures remain failures.

Further graphs and default-policy alternatives, cross-device and permission/ACL errors, other identities, hard-link count limits, namespace races, filesystem failures, diagnostic locales and resource exhaustion remain unqualified. Directory hard-link behavior and destinations created earlier in the same invocation are not assigned a portable oracle.

All 21 utility dispositions and four original U-040 conditions remain open under [CSH-117](tickets/CSH-117-filesystem-environment-residuals.md). U-034/U-040 remain partial. See [CSH-110 evidence](evidence/csh-110/README.md).

## CSH-111: link permission environments

CSH-111 supplies 21 ln cases / 84 assertions for denied source search and destination write/search permissions. Independent link, symlink and unlink probes require kernel EACCES under one unprivileged fixture identity before exact provider exec. Hard-link failures continue to later operands; -s with and without -L/-P preserves inaccessible source spellings as literal link contents. Forced replacement failures preserve regular files, symlinks, FIFOs and referents. Inodes, modes, link counts, bytes, channels, status, exec records and cleanup are required.

Further graph/default-policy alternatives, cross-device and other permission/ACL errors, other identities, hard-link count limits, namespace races, filesystem failures, diagnostic locales and resource exhaustion remain unqualified. Directory hard-link behavior and destinations created earlier in the same invocation have no portable oracle here. Remaining contracts are owned by [CSH-117](tickets/CSH-117-filesystem-environment-residuals.md). U-034/U-040 remain partial. See [retained validation](evidence/csh-111/README.md).

## CSH-112: touch permission environments

CSH-112 supplies 20 touch cases / 80 assertions for denied ancestor search on existing and missing operands, denied parent write during creation, silent -c suppression, and explicit timestamps on owned non-writable files. All four field selections process accessible operands before and after the middle operand. Independent kernel EACCES probes and exact authored timestamp readback precede exact provider exec. Timestamps, inode identities, modes, link counts, bytes, channels, status, exec records and cleanup are required.

Other identities and ACLs, current-time and successful-creation tolerances, arbitrary namespace graphs and races, skipped/repeated timezone times, further rules and databases, timestamp ranges, filesystem failures, diagnostic locales and resource exhaustion remain unqualified. Remaining contracts are owned by [CSH-117](tickets/CSH-117-filesystem-environment-residuals.md). U-034/U-040 remain partial. See [retained validation](evidence/csh-112/README.md).

## CSH-113: touch creation and current time

CSH-113 supplies 60 touch cases / 240 assertions for current-time existing-file updates, creation and silent -c handling, plus creation with explicit UTC or reference timestamps. All four field selections and child-only masks 027, 077 and 777 require accessible operands before and after the middle operand. Independent kernel creation probes, authored timestamp readback and realtime/monotonic brackets supply the oracles. Current times use a documented one-second lower-bound floor; this is seconds-resolution evidence, not nanosecond accuracy. Exact channels/status, preserved identities/modes/bytes/link counts, created empty-file modes, exec records and cleanup are required.

Other identities and ACLs, subsecond current-time accuracy and clock changes, arbitrary namespace graphs and races, skipped/repeated timezone times, further rules and databases, timestamp ranges, filesystem failures, diagnostic locales and resource exhaustion remain unqualified. Remaining contracts are owned by [CSH-117](tickets/CSH-117-filesystem-environment-residuals.md). U-034/U-040 remain partial. See [retained validation](evidence/csh-113/README.md).

## CSH-114: touch objects and namespace errors

CSH-114 supplies 28 touch cases / 112 assertions for existing directories and FIFOs, directory/FIFO symlink chains, a FIFO hard link, and continued processing after ENOTDIR and ELOOP operands. All four field selections use authored explicit UTC timestamps and distinct fractional baselines. Independent kernel namespace probes and exact timestamp readback precede exact provider exec. Exact channels/status, preserved inode identities, modes, sizes, link counts, bytes, link texts, child contents, exec records and cleanup are required. FIFOs are never opened or used for data transfer.

Other identities and ACLs, subsecond current-time accuracy and clock changes, arbitrary namespace graphs and races, skipped/repeated timezone times, further rules and databases, timestamp ranges, other filesystem failures, diagnostic locales and resource exhaustion remain unqualified. Remaining contracts are owned by [CSH-117](tickets/CSH-117-filesystem-environment-residuals.md). U-034/U-040 remain partial. See [retained validation](evidence/csh-114/README.md).

## CSH-116 directory allocation totals

CSH-116 supplies 32 ls cases / 128 assertions for directory allocation totals with -s -k and -k -s, empty/populated directories, hidden-entry selection with -A, C-sorted multiple operands, recursive sections and -L file-symlink following. Pre-exec lstat allocation and stat alias probes supply 1024-byte totals by summing raw 512-byte counts before rounding, counting each hard-link name and excluding unlisted descendants. Exact section/count/name order, permitted initial recursive heading omission, channels/status, unchanged metadata/bytes/link text/directory entries and cleanup are required. Selected providers are unchanged. Default units, arbitrary graphs, other filesystem accounting policies, shared extents, physical rounding boundaries, capacity, non-C locales and resource failures remain unqualified.

See [CSH-116 evidence](evidence/csh-116/README.md). U-034/U-040 remain partial;
[CSH-117](tickets/CSH-117-filesystem-environment-residuals.md) owns every remaining
utility environment and all four retained conditions.

## CSH-117 inode and file-type rendering

CSH-117 supplies 36 ls cases / 144 assertions for inode numbers (-i) and plain, -F and -p type rendering on regular files, independently set user/group/other execute bits, directories, FIFOs, a hard-link pair and file/directory/executable/FIFO symlinks. C-sorted directory entries and reverse-authored -d operands exercise physical, -H and -L handling. Pre-exec lstat inode/type/mode and stat referent probes supply the oracle. Exact names, suffixes, inode numbers, channels/status, unchanged metadata/bytes/link text/directory entries and cleanup are required. Selected providers are unchanged. Sockets/devices, arbitrary graphs, other identities/ACLs, terminal layouts, non-C locales, namespace races and resource failures remain unqualified.

See [CSH-117 evidence](evidence/csh-117/README.md). U-034/U-040 remain partial;
[CSH-147](tickets/CSH-147-filesystem-environment-residuals.md) owns all 21 full
utility contracts and four retained conditions.

## CSH-118 socket pathname qualification

CSH-118 supplies 36 ls cases / 144 assertions for closed AF_UNIX stream/datagram socket pathnames and symlinks, with plain, -F and -p rendering, optional -i, physical/-H/-L handling, directory entries and reverse-authored -d operands. A bounded child binds and closes the sockets before provider exec. Independent lstat type/mode/inode and stat referent probes supply the oracle; the executable-mode socket still requires the socket suffix. Exact channels/status, names/order/inodes, unchanged metadata/bytes/link text/directory entries and cleanup are required. Selected providers are unchanged. Live socket communication, devices, arbitrary graphs, other identities/ACLs, terminal layouts, non-C locales, namespace races and resource failures remain unqualified. U-034/U-040 remain partial. [CSH-147](tickets/CSH-147-filesystem-environment-residuals.md) owns all remaining contracts and four retained conditions. See [evidence](evidence/csh-118/README.md).

CSH-119 adds 24 bounded ls hidden-entry cases (96 assertions per platform), covering default, -A and -a selection, dot-directory identities, reversal and plain/inode/type rendering. See [evidence](evidence/csh-119/README.md); full contracts and U-034/U-040 remain partial.

CSH-120 adds 48 bounded recursive ls cases (192 assertions per platform) for hidden directories, dot entries and directory-link traversal. See [evidence](evidence/csh-120/README.md); U-034/U-040 and full contracts remain partial, with residual ownership in [CSH-147](tickets/CSH-147-filesystem-environment-residuals.md).


CSH-121 supplies 36 ls cases / 144 assertions for mixed file, FIFO, directory and symlink operands, automatic directory-link following, -H versus -L, plain/-F/-p rendering, optional inode numbers and reverse C sorting. Authored groups and independent pre-exec lstat/stat probes require non-directory operands first, separately sorted directory operands, mandatory headings and empty-directory sections. Operand and entry links have distinct referent identities; nested contents must remain unlisted. Exact channels/status, unchanged metadata/bytes/link text/directory entries and cleanup are required. Selected providers are unchanged. Apple stock ls retains 48 new assertion failures for default -i directory-link following and -H file-link metadata; these are not allowances. Arbitrary graphs, devices, other identities/ACLs, terminal layouts, non-C locales, namespace races and resource failures remain unqualified. See [CSH-121 evidence](evidence/csh-121/README.md). CSH-141 owns all remaining contracts and the four retained conditions; U-034/U-040 remain partial.

CSH-122 supplies 48 ls cases / 192 assertions for literal and -q rendering of every non-NUL ASCII control character, printable punctuation and spaces in the C locale. Directory entries and reverse-authored -d operands combine plain/-F/-p rendering, optional inode numbers and reverse sorting. Authored names and pre-exec listdir/lstat/stat probes require sorting before replacement, preserved question-mark collisions, exact channels/status, unchanged metadata/bytes/link text/directory entries and cleanup. Selected providers are unchanged. Non-ASCII names, other locales, terminal layouts, arbitrary graphs, namespace races and resource failures remain unqualified. U-034/U-040 remain partial; [CSH-147](tickets/CSH-147-filesystem-environment-residuals.md) owns all remaining contracts and four retained conditions. See [evidence](evidence/csh-122/README.md).

CSH-123 supplies 16 ls cases / 64 assertions on macOS and 24 cases / 96 assertions on Linux for closed stdout EBADF, readerless-pipe EPIPE and Linux virtual-device ENOSPC. Eight listing forms cover directory entries, multiple operands, long and numeric formats, allocation and inode/type columns, recursion and followed operand links. A child-only kernel write probe precedes exact provider exec; SIGPIPE is ignored for EPIPE. Nonzero status, empty captured stdout, nonempty diagnostics, unchanged private graph metadata/bytes/link text/directory entries and cleanup are required. Selected providers are unchanged. These witnesses do not supply actual filesystem exhaustion, arbitrary or partial writes, libc-internal faults, terminal layouts, other locales, namespace races or general resource limits. U-034/U-040 remain partial; [CSH-147](tickets/CSH-147-filesystem-environment-residuals.md) owns all remaining contracts and four retained conditions. See [evidence](evidence/csh-123/README.md).

CSH-124 supplies 48 ls cases / 192 assertions for literal and -q rendering of authored UTF-8 two-, three- and four-byte printable characters, C1 controls and mixed names. LC_CTYPE selects an installed UTF-8 locale while LC_COLLATE remains C. A bounded child checks libc print classes before exact provider exec; byte-path listdir and lstat/stat probes establish names and identities. Directory entries and reverse-authored -d operands combine plain/-F/-p rendering, inode numbers and reverse ordering. Exact channels/status, character-wise replacement, original-byte ordering, question-mark collisions, unchanged metadata/bytes/link text/directory entries and cleanup are required. Selected providers are unchanged. Invalid byte encodings, arbitrary character repertoires, other locale definitions, non-C collation, terminal layouts, namespace races and resource failures remain unqualified. U-034/U-040 remain partial; [CSH-147](tickets/CSH-147-filesystem-environment-residuals.md) owns all remaining contracts and four retained conditions. See [evidence](evidence/csh-124/README.md).

CSH-125 supplies 100 ls cases / 400 assertions for stream formatting (-m), last -1/-m precedence and -l followed by -m, plain/-F/-p suffixes, C and reverse ordering, directory entries, reverse-authored -d operands, empty directories and single files. Authored ASCII names include commas and spaces. COLUMNS=1 forces wrapping and COLUMNS=4096 fits the complete list; the oracle permits only the standard optional space before a wrapping newline. Independent pre-exec lstat/stat/listdir probes establish types, modes, identities and entries. Exact channels/status, unchanged metadata/bytes/link text/directory entries and cleanup are required. Selected providers are unchanged. Intermediate widths, multibyte display widths, terminal defaults, other format combinations, arbitrary graphs, invalid filename encodings, non-C collation and resource failures remain unqualified. U-034/U-040 remain partial; [CSH-147](tickets/CSH-147-filesystem-environment-residuals.md) owns all remaining contracts and four retained conditions. See [evidence](evidence/csh-125/README.md).

## CSH-126 long-listing qualification

CSH-126 supplies 60 ls cases / 240 assertions for named owner/group and numeric-ID long listings on regular files, hard links, directories, FIFOs and symlinks. The -l/-n combinations, -1 before/after -l, and -C/-m/-x followed by -l or -n exercise cumulative numeric selection and long-format precedence. Independent pre-exec lstat, exact old UTC timestamp readback and getpwuid/getgrgid probes supply the oracle. Exact semantic fields, channels/status, unchanged metadata/bytes/link text/directory entries and cleanup are required; column padding and existing alternate-access markers remain provider-dependent. Selected providers are unchanged. Missing-account fallback, other identities and ACLs, recent timestamps, further option combinations, arbitrary graphs, terminal layouts, non-C locales and resource failures remain unqualified.

U-034/U-040 remain partial. [CSH-147](tickets/CSH-147-filesystem-environment-residuals.md) owns the remaining contracts and four retained conditions. See [evidence](evidence/csh-126/README.md).

Stock Apple ls adds 20 failures for -l -1: it prints only the pathname instead of preserving long format. All predecessor stock failures remain intact; these failures are not allowances. The selected GNU provider passes every new case.

CSH-127 adds 512 measured permission-field assertions per platform; see
[qualification scope and retained evidence](evidence/csh-127/README.md).
U-034/U-040 remain partial, with remaining environments assigned to
[CSH-147](tickets/CSH-147-filesystem-environment-residuals.md).

## CSH-128: ls date formatting

CSH-128 supplies 60 ls cases / 240 assertions for recent, old and future modification dates on regular files, hard links, directories, FIFOs and symlinks. Named and numeric long listings use UTC and a fixed +05:45 offset, including date rollover and minute offsets. Authored integer timestamps, exact pre-exec utime/lstat readback and before/after interior clock-category checks supply the oracle. Exact date fields, channels/status, unchanged metadata including ctime, bytes, links, entries and cleanup are required. Selected providers are unchanged. Six-month and current-instant boundaries, clock changes, DST, timestamp ranges, other locales and arbitrary timezone definitions remain unqualified.

[CSH-147](tickets/CSH-147-filesystem-environment-residuals.md) owns all remaining contracts and the four retained conditions. U-034/U-040 remain partial. See [evidence and reproduction](evidence/csh-128/README.md).


CSH-130 supplies 48 ls cases / 192 assertions for modification/access-time sorting and display on four private regular operands. Day-spaced and one-nanosecond timestamps, tied primary keys, reverse ordering, -t/-u option order, named/numeric long listings and -u without -t distinguish time selection from name sorting. Authored ranks and exact pre-exec utime/lstat readback supply the oracle. Exact channels/status, unchanged access/modification/change times, identities, modes, bytes and directory entries, and cleanup are required. Selected providers are unchanged. Ctime selection, other object graphs, clock boundaries, timestamp ranges, non-C collation, terminal layouts and resource failures remain unqualified. U-034/U-040 remain partial; [CSH-147](tickets/CSH-147-filesystem-environment-residuals.md) owns all remaining contracts and four retained conditions. See [evidence](evidence/csh-130/README.md).


## CSH-131 change-time qualification

CSH-131 supplies 32 ls cases / 128 assertions for status-change-time sorting and display on private regular operands and a hard-link pair. Strict pre-exec chmod/lstat ordering and the shared-inode tie supply an independent oracle; authored access and modification orders differ from change time. Short, named and numeric long listings, both -t/-c orders, -c without -t, last -c/-u precedence and reversal are checked. Measured current ctime is rendered in UTC with before/after recent/nonfuture clock guards. Exact channels/status, unchanged access/modification/change times, identities, modes, bytes, directory entries and cleanup are required. Selected providers are unchanged. Other object graphs, arbitrary timestamp resolutions, clock changes and boundaries, timestamp ranges, non-C collation, terminal layouts and resource failures remain unqualified.

[CSH-147](tickets/CSH-147-filesystem-environment-residuals.md) owns all remaining contracts and four retained conditions. U-034/U-040 remain partial. See [evidence and reproduction](evidence/csh-131/README.md).

## CSH-132 size/time sorting qualification

CSH-132 supplies 54 ls cases / 216 assertions for size/time sorting precedence on private regular operands and a hard-link pair. Authored 3/7/19-byte contents, exact atime/mtime readback and measured ctime order distinguish size, modification, access and change-time orders. Short, named and numeric long listings cross -S/-t precedence, retained -u/-c date selection, equal-size C-name ties and reversal. Exact channels/status, unchanged timestamps, identities, modes, bytes, directory entries and cleanup are required. Selected providers are unchanged. Other option permutations, object graphs, size limits, clock boundaries, non-C collation, terminal layouts and resource failures remain unqualified.

[Reproduction and retained evidence](evidence/csh-132/README.md). Full contracts remain owned by [CSH-147](tickets/CSH-147-filesystem-environment-residuals.md).

## CSH-133 symbolic-link size qualification

CSH-133 supplies 36 ls cases / 144 assertions for symbolic-link size sorting on directory entries and reverse-authored operands. Authored 12/14/18-byte link texts and 19/7/3-byte regular referents distinguish physical, -H and -L ordering, equal-size C-name ties and reversal. Short, named and numeric long listings require exact size/type/date fields and measured 1024-byte directory totals. Independent lstat/stat, byte/link readback and exact old UTC timestamps supply the oracle. Exact channels/status, unchanged metadata/bytes/link text/directory entries and cleanup are required. Selected providers are unchanged. Dangling or cyclic links, other object graphs, arbitrary option permutations, size/capacity limits, non-C collation, terminal layouts and resource failures remain unqualified.

[Reproduction and retained evidence](evidence/csh-133/README.md). U-034/U-040 remain partial. All remaining contracts and four retained conditions are owned by [CSH-147](tickets/CSH-147-filesystem-environment-residuals.md).

### CSH-134 symbolic-link time sorting

CSH-134 supplies 72 ls cases / 288 assertions for symbolic-link modification/access-time sorting on directory entries and reverse-authored operands. Authored day-spaced link and referent timestamps distinguish physical, -H and -L selection, C-name ties and reversal. Short, named and numeric long listings require exact time/type/size fields and measured 1024-byte directory totals. Independent lstat/stat, byte/link readback and final exact utime/lstat probes supply the oracle; timestamp stamping follows all referent probes to avoid setup-induced link atime changes. Exact channels/status, unchanged metadata, regular-file access times, bytes, link texts, entries and cleanup are required. Selected providers are unchanged. Symlink access times may change during traversal. Ctime selection on links, dangling or cyclic links, nanosecond link ordering, other graphs, timestamp boundaries, non-C collation, terminal layouts and resource failures remain unqualified.

[Native/Linux evidence and reproduction](evidence/csh-134/README.md). Remaining contracts stay with [CSH-147](tickets/CSH-147-filesystem-environment-residuals.md); U-034/U-040 remain partial.

CSH-135 supplies 36 ls cases / 144 assertions for symbolic-link status-change-time sorting on directory entries and reverse-authored operands. Strict nofollow utime/lstat ordering preserves authored access/modification dates while distinguishing physical, -H and -L selection, shared-referent C-name ties and reversal. Short, named and numeric long listings require exact selected fields and measured 1024-byte directory totals. Before/after recent UTC clock guards, unchanged metadata including ctime and regular-file atime, bytes, link texts, entries and cleanup are required. Selected providers are unchanged. Symlink access times may change during traversal. Dangling or cyclic links, other graphs, arbitrary timestamp resolutions, clock changes and boundaries, non-C collation, terminal layouts and resource failures remain unqualified.

See [CSH-135 evidence](evidence/csh-135/README.md). CSH-141 retains all 21 utility residuals and four original U-040 conditions; U-034/U-040 remain partial.

## CSH-137 bounded symbolic-link nanosecond evidence

CSH-137 adds 72 ls cases / 288 assertions for one-nanosecond modification/access-time differences on symbolic links and regular referents. Directory entries and reverse-authored operands cross physical/-H/-L selection, equal-time C-name ties, reversal and short/named/numeric long listings. Exact nofollow utime/lstat readback after all traversal probes must establish the authored nanoseconds before provider exec. Long dates remain January 2, 2000 UTC; the sorting oracle requires subsecond order. Exact channels/status, unchanged metadata including ctime and regular-file atime, bytes/link text/entries and cleanup are required. Selected providers are unchanged. Other timestamp resolutions, dangling/cyclic links, arbitrary graphs, clocks/ranges, non-C collation, terminal layouts and resource failures remain open under CSH-141; utility/libc/platform vendors retain implementation ownership.

See [CSH-137 evidence](evidence/csh-137/README.md). U-034/U-040 remain partial; all 21 utility residuals and four retained conditions are now explicitly owned by CSH-141.

[CSH-138 ls sorting precedence](evidence/csh-138/README.md) records the bounded
size/time option-order witnesses. U-034/U-040 remain partial; all remaining filesystem
residuals now belong to [CSH-147](tickets/CSH-147-filesystem-environment-residuals.md).

CSH-139 adds the bounded ls time-selector/sort-key matrix and selected GNU
provider repair. See [CSH-139 evidence](evidence/csh-139/README.md).
All other filesystem environments remain with [CSH-147](tickets/CSH-147-filesystem-environment-residuals.md);
U-034/U-040 remain partial.

CSH-140 adds bounded dangling-link ls witnesses: 180 cases / 720 assertions
cover missing-final/prefix and chained links, physical/-H/-L selection and
precedence, C-name order, exact long fields, diagnostics and continuation.
Error-row rendering is selected-provider policy. U-034/U-040 remain partial;
CSH-141 received the 21 residual contracts and four conditions at integration.
See [CSH-140 evidence](evidence/csh-140/README.md).


CSH-141 adds 180 ls cases / 720 assertions for self and mutual symbolic-link cycles. Independent pre-exec stat probes require ELOOP while lstat, link texts, regular controls and valid referent identities establish the graph. Operands and directory entries cross physical/-H/-L selection and precedence, short/named/numeric listings, indicators and reversal. Exact selected-provider error rows and continuation are policy checks, not POSIX-prescribed bytes. Channels/status, preserved metadata/bytes/links/entries and cleanup are required. Other graphs, recursion cycles, path-resolution limits, races, errors, locales and resource limits remain unqualified.
See [CSH-141 evidence](evidence/csh-141/README.md).

CSH-142 adds 180 ls cases / 720 assertions for independently measured acyclic link-resolution limits. A bounded private chain establishes adjacent successful and ELOOP depths before provider execution; the displayed links resolve at the boundary or fail one and two hops beyond it. Resolved fixture prefixes match provider cwd semantics without consuming extra ancestor-link hops. Physical/-H/-L selection and precedence, operand/directory listings, short/named/numeric fields, indicators, reversal, exact selected-provider error output and continuation, preserved metadata/bytes/link texts/namespace and cleanup are required. Error-row bytes remain selected-provider policies. Arbitrary graphs, recursive traversal cycles, other errors, races, non-C locales and resource limits remain unqualified. All 21 utility residuals and four conditions remain open under CSH-147.
See [CSH-142 evidence](evidence/csh-142/README.md) and the [CSH-144 validation](evidence/csh-144/README.md).
