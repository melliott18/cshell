# Project documentation

Start with the [project README](../README.md) for installation and current status.

| Document | Purpose |
| --- | --- |
| [Contributing](../CONTRIBUTING.md) | Tickets, branch names, validation, and documentation workflow |
| [Architecture](architecture.md) | Current source layout and target module responsibilities |
| [Input and invocation](input-and-invocation.md) | Replacement input sources, invocation operands, ownership, positions, and errors |
| [Runtime behavior](candidate-runtime.md) | Public executable, cross-mode behavior, exit/status policy, and bootstrap limits |
| [Lexer and words](lexer-and-words.md) | Replacement tokens, quoting provenance, nested parser frames, and raw here-document handoff |
| [Parser and AST](parser-and-ast.md) | Complete-command parsing, owned syntax trees, ordered here-documents, and diagnostics |
| [Nesting resources](nesting-resources.md) | Removed fixed guards, native stack bounds, cleanup and finite regression witnesses |
| [Aliases](aliases.md) | Alias storage, handlers, parser eligibility, injected input, and read timing |
| [Shell state](shell-state.md) | Owned variables, parameters, attributes, environment snapshots, copying, and restoration |
| [Locale behavior](locales.md) | Startup/runtime precedence, patterns, IFS, diagnostics, host-qualified evidence and encoding limits |
| [Expansion evidence](expansion-evidence.md) | Clause/condition map, exact runtime/API cases, policies and locale limits for CSH-047 |
| [Value expansion](value-expansions.md) | Structured value/final-field contexts, IFS, pathname generation, arithmetic, decoding, and deferred substitutions |
| [Simple-command execution](execution.md) | Owned prepared commands, phased expansion, lookup, child ownership, bootstrap builtins, and reversible redirections |
| [Execution clause evidence](execution-evidence.md) | Ordering, descriptors, lookup, pipelines, control flow and error assertions |
| [Residual execution partitions](execution-residuals.md) | Filesystem, target expansion, context and controlled error boundaries |
| [Evaluation builtins](evaluation-builtins.md) | Dot/eval, exec, lookup, aliases, input and resource utilities |
| [Control flow and functions](control-flow.md) | Selection, loops, function lifetimes, control transfer, and validation |
| [Job control](job-control.md) | Interactive groups, terminal ownership, job builtins, retained statuses, and signal boundaries |
| [Jobs/signal clause evidence](jobs-signals-evidence.md) | Exact requirement assertions, applicability and remaining obligations |
| [Traps and signals](traps-and-signals.md) | Trap command, pending actions, inheritance, input interrupts, and hangup policy |
| [Visual implementation plan](implementation-plan.md) | Dependencies, parallel tasks, and milestone completion |
| [Testing](testing.md) | Native and Docker commands, smoke coverage, and troubleshooting |
| [POSIX tracking](posix.md) | Specification target, gaps, and conformance evidence |
| [Requirements matrix](posix-matrix.md) | Language and invocation requirements, sources, owners, and planned evidence |
| [Shell options](shell-options.md) | Invocation/set behavior, failure contexts and inheritance |
| [Utilities and options](posix-utilities.md) | Required shell utilities, host boundary, options, and profile decisions |
| [Evidence conventions](posix-evidence.md) | Fixture provenance, smoke limits, and differential example |
| [Independent audit review](audit-review.md) | Reproduced runtime sample, matrix findings, and explicit remaining evidence owners |
| [Current evidence reconciliation](evidence-reconciliation-current.md) | Current ticket dispositions, retained artifacts, host residual ownership and CSH-012 gates |
| [Requirements by ticket](posix-owners.md) | Reverse lookup from implementation tickets to requirements |
| [Ticket index](tickets/README.md) | Implementation order and dependencies |
| [Ticket template](tickets/TEMPLATE.md) | Format for new implementation work |
| [Agent entry point](../AGENTS.md) | Project navigation for agents |

The ticket files are the source of truth for implementation status. Architecture
and POSIX documents describe the design and requirements; neither substitutes
for acceptance evidence in a completed ticket.

The architecture, implementation plan, and testing documents contain Mermaid
diagrams. GitHub renders these diagrams; each is accompanied by text or tables
so the information remains accessible in a plain Markdown reader.

- [State builtins](state-builtins.md): variables, positionals, directories, and special-builtin integration.

- [Invocation, lexical, grammar and alias clause evidence](invocation-syntax-evidence.md)

- [Shell state and builtin clause evidence](state-builtin-evidence.md): CSH-048 startup, environments, utility assertions and run records.

- [Host utility clause evidence](host-utility-evidence.md): CSH-052 executable inventory, assertions and host gaps.
- [Base shell-option clause evidence](shell-option-evidence.md): CSH-051 entry, state, environment, policy and run mapping.

- [Qualified host contracts](host-contract-profile.md): CSH-056 profile, residual assertions and per-utility capability limits.
- [External host prerequisites](evidence/csh-064/README.md): CSH-064 namespace qualification, fakeowner diagnosis and individually retained requirements.
- [Host acceptance reconciliation](evidence/csh-064-acceptance/README.md): retained validation and the historical project-owned probe timeout cleanup gate.
- [Host acceptance completion](evidence/csh-064-completion/README.md): validated timeout cleanup repair and scoped acceptance.

- [Residual execution contracts (CSH-055)](execution-contracts.md): prefix PATH, inherited descriptors, read errors, and nested control evidence.

The [CSH-012 requirement, defect, platform and documentation review](conformance-acceptance-review.md) records the current acceptance decisions and open limitations.

[CSH-012 audit closure](conformance-closure.md) records complete requirement accounting and scoped defect dispositions; known implementation gaps remain open.

- [Shell locale and pathname qualification](locale-pathname-qualification.md):
  CSH-067 clauses, exact witnesses, supplied definitions and external prerequisites.

- [Filesystem and pathname qualification](host-filesystem-evidence.md): CSH-072
  strict native/Linux subsets, provider repairs and individual remaining contracts.

- [CSH-092 creation masks and final mode evidence](evidence/csh-092/README.md)

[CSH-094 logical cwd fallback evidence](evidence/csh-094/README.md) records inherited-PWD probes, native/Linux results and remaining ownership.
- [Selected formatted-output contracts](host-formatted-output.md): CSH-070 policies, section accounting and resource evidence.

- [Text and byte stream qualification](host-text-contracts.md): CSH-073 assertions, per-page section ledger, sparse offsets, signal/capacity probes and strict vendor audit.

CSH-071 adds [predicate, permission and identity qualification](host-permissions-identities.md),
including `make test-host-permissions`, direct exec, public cshell dispatch,
independent effects, and explicit unqualified vendor/session/platform branches.

[CSH-077 terminal/session section map](host-terminal-contracts.md) records the
strict selected profile and [CSH-081](tickets/CSH-081-host-terminal-residual-contracts.md)
ownership of unqualified full contracts and physical-terminal prerequisites.

- [Host languages, editors and argument construction](host-languages-evidence.md): CSH-074 bounded assertions, clause dispositions, signal recovery and retained failures.

## CSH-076 locale and catalog subset

[Provider setup, independent assertions and exact unqualified contracts](host-locale-catalogs.md)
cover gencat/gettext/iconv/locale/localedef/msgfmt/ngettext. `make test-host-profile`
includes the bounded strict subset; `make test-host-catalog-contracts` also runs
retained failing vendor reproducers. Full utility contracts remain open.

- [Disposable host service profile](host-service-profile.md): native codecs and isolated scheduler, mail, logging, print and clock witnesses.

- [Application containers and Pipeline](containers.md): image targets, reports, runtime checks, and registration handoff.

The [2026-11-28 stack integration acceptance](tickets/acceptance-review-2026-11-28.md)
records shared CI repairs, source-specific validation and remaining ticket scope.

[CSH-138 ls sorting precedence](evidence/csh-138/README.md) records the bounded
size/time option-order witnesses. U-034/U-040 remain partial; all remaining filesystem
residuals now belong to [CSH-140](tickets/CSH-140-filesystem-environment-residuals.md).

CSH-139 adds the bounded ls time-selector/sort-key matrix and selected GNU
provider repair. See [CSH-139 evidence](evidence/csh-139/README.md).
All other filesystem environments remain with [CSH-140](tickets/CSH-140-filesystem-environment-residuals.md);
U-034/U-040 remain partial.

CSH-140 adds bounded dangling-link ls listings, independently probed ENOENT,
link-following precedence and continued error output. See [CSH-140 evidence](evidence/csh-140/README.md).

`make test-host-filesystem-ls-cyclic` checks CSH-141 self and mutual symbolic-link cycles, independent ELOOP probes, physical metadata and selected-provider error continuation in all four execution modes. See [CSH-141 evidence](evidence/csh-141/README.md).

- [CSH-142 link-resolution-limit evidence](evidence/csh-142/README.md)
- [CSH-143 validation completion](evidence/csh-143/README.md)
- [CSH-144 isolated link-boundary validation](evidence/csh-144/README.md)

- [Supplementary Homelab CI](homelab-ci.md): private GitLab runner, regression reports and development artifacts.
