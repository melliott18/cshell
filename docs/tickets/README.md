# Implementation tickets

Use the [visual implementation plan](../implementation-plan.md) to understand
the dependency paths and parallel work. Ticket files own scope, acceptance,
and status; their GitHub links connect to the matching issues.

CSH-016, CSH-017, and CSH-036 were the first parallel tasks. Legacy repair
tickets CSH-002, CSH-014, and CSH-015 are superseded, not completed; they retain
defect history, while replacement tickets own the safety requirements.
CSH-039 explicitly switches the default executable and deletes the legacy code.

## Milestones

Active milestones collect child completion. Close them only after their
children, completion prerequisites, and acceptance criteria pass. CSH-002 is
retained below only as a superseded historical milestone.

| Milestone | Scope | Children | GitHub |
| --- | --- | --- | --- |
| [CSH-002](CSH-002-legacy-safety.md) | Contain memory and process defects in the legacy shell | [CSH-014](CSH-014-input-memory-safety.md), [CSH-015](CSH-015-process-pipe-safety.md) | [#3](https://github.com/melliott18/cshell/issues/3) |
| [CSH-003](CSH-003-invocation-and-test-harness.md) | Define invocation, input lifecycle, and behavioral testing | [CSH-016](CSH-016-input-and-invocation.md), [CSH-017](CSH-017-test-harness-and-ci.md), [CSH-018](CSH-018-status-and-cli-integration.md) | [#4](https://github.com/melliott18/cshell/issues/4) |
| [CSH-006](CSH-006-execution-and-redirection.md) | Execute syntax trees with explicit resource ownership | [CSH-019](CSH-019-simple-command-redirections.md), [CSH-020](CSH-020-pipeline-lifecycle.md), [CSH-021](CSH-021-lists-and-execution-contexts.md), [CSH-039](CSH-039-legacy-retirement.md) | [#7](https://github.com/melliott18/cshell/issues/7) |
| [CSH-007](CSH-007-variables-and-parameters.md) | Model variables, environments, and positional parameters | [CSH-022](CSH-022-shell-state-storage.md), [CSH-023](CSH-023-assignment-environments.md) | [#8](https://github.com/melliott18/cshell/issues/8) |
| [CSH-008](CSH-008-word-expansion.md) | Implement context-sensitive word expansion | [CSH-024](CSH-024-value-expansions.md), [CSH-025](CSH-025-field-and-pathname-expansion.md), [CSH-026](CSH-026-substitution-and-heredoc-integration.md), [CSH-041](CSH-041-arithmetic-substitution-replay.md) | [#9](https://github.com/melliott18/cshell/issues/9) |
| [CSH-009](CSH-009-compounds-and-functions.md) | Add compound commands and shell functions | [CSH-027](CSH-027-compound-syntax.md), [CSH-028](CSH-028-control-flow-and-functions.md) | [#10](https://github.com/melliott18/cshell/issues/10) |
| [CSH-010](CSH-010-builtins-options-and-aliases.md) | Complete required builtins, options, and aliases | [CSH-029](CSH-029-state-builtins.md), [CSH-030](CSH-030-alias-substitution.md), [CSH-031](CSH-031-evaluation-builtins.md), [CSH-032](CSH-032-shell-options.md) | [#11](https://github.com/melliott18/cshell/issues/11) |
| [CSH-011](CSH-011-signals-and-job-control.md) | Implement signals, traps, and interactive job control | [CSH-033](CSH-033-pty-test-harness.md), [CSH-034](CSH-034-job-control.md), [CSH-035](CSH-035-traps-and-signal-semantics.md) | [#12](https://github.com/melliott18/cshell/issues/12) |
| [CSH-012](CSH-012-conformance-and-portability.md) | Audit POSIX conformance and portability | [CSH-036](CSH-036-conformance-matrix.md), [CSH-037](CSH-037-portability-audit.md) | [#13](https://github.com/melliott18/cshell/issues/13) |

## Container application preparation

| Ticket | Deliverable | Depends on | GitHub |
| --- | --- | --- | --- |
| [CSH-082](CSH-082-container-readiness.md) | Prepare test/runtime images and Pipeline reports | CSH-039 | [#169](https://github.com/melliott18/cshell/issues/169) |
| [CSH-146](CSH-146-homelab-ci.md) | Supplementary Homelab GitLab CI and development artifacts | CSH-082 | [#310](https://github.com/melliott18/cshell/issues/310) |

## Standalone work

Foundation, front-end implementation, roadmap maintenance, and test infrastructure:

| Ticket | Deliverable | Depends on | GitHub |
| --- | --- | --- | --- |
| [CSH-001](CSH-001-project-foundation.md) | Establish the cshell project foundation | None | [#2](https://github.com/melliott18/cshell/issues/2) |
| [CSH-004](CSH-004-lexer-and-words.md) | Preserve shell tokens and quoting | [CSH-016](CSH-016-input-and-invocation.md), [CSH-017](CSH-017-test-harness-and-ci.md) | [#5](https://github.com/melliott18/cshell/issues/5) |
| [CSH-005](CSH-005-parser-and-ast.md) | Parse commands into an owned syntax tree | [CSH-004](CSH-004-lexer-and-words.md) | [#6](https://github.com/melliott18/cshell/issues/6) |
| [CSH-013](CSH-013-visual-roadmap.md) | Document visual architecture and parallel implementation work | [CSH-001](CSH-001-project-foundation.md) | [#14](https://github.com/melliott18/cshell/issues/14) |
| [CSH-038](CSH-038-legacy-retirement-plan.md) | Remove legacy constraints from the implementation roadmap | [CSH-013](CSH-013-visual-roadmap.md) | [#40](https://github.com/melliott18/cshell/issues/40) |
| [CSH-040](CSH-040-macos-harness-cleanup.md) | Make repeated macOS harness cleanup reliable | [CSH-017](CSH-017-test-harness-and-ci.md) | [#48](https://github.com/melliott18/cshell/issues/48) |
| [CSH-042](CSH-042-locale-semantics.md) | Complete locale-sensitive shell behavior found by the portability audit | [CSH-037](CSH-037-portability-audit.md) | [#73](https://github.com/melliott18/cshell/issues/73) |
| [CSH-043](CSH-043-redirection-offset.md) | Define and verify the redirection offset maximum | [CSH-037](CSH-037-portability-audit.md) | [#74](https://github.com/melliott18/cshell/issues/74) |
| [CSH-044](CSH-044-intermittent-bg-prompt.md) | Diagnose intermittent background-resume prompt stall | [CSH-034](CSH-034-job-control.md) | [#76](https://github.com/melliott18/cshell/issues/76) |
| [CSH-045](CSH-045-jobs-fixture-timeout.md) | Diagnose intermittent macOS sanitizer jobs fixture timeout | [CSH-034](CSH-034-job-control.md) | [#77](https://github.com/melliott18/cshell/issues/77) |
| [CSH-046](CSH-046-invocation-syntax-evidence.md) | Close invocation, lexical, grammar and alias evidence gaps | [CSH-036](CSH-036-conformance-matrix.md), [CSH-039](CSH-039-legacy-retirement.md) | [#78](https://github.com/melliott18/cshell/issues/78) |
| [CSH-047](CSH-047-expansion-evidence.md) | Close expansion, parameter and locale evidence gaps | [CSH-036](CSH-036-conformance-matrix.md), [CSH-039](CSH-039-legacy-retirement.md) | [#79](https://github.com/melliott18/cshell/issues/79) |
| [CSH-048](CSH-048-state-builtin-evidence.md) | Close shell state and builtin integration evidence gaps | [CSH-036](CSH-036-conformance-matrix.md), [CSH-039](CSH-039-legacy-retirement.md) | [#80](https://github.com/melliott18/cshell/issues/80) |
| [CSH-049](CSH-049-execution-evidence.md) | Close execution, redirection and control-flow evidence gaps | [CSH-036](CSH-036-conformance-matrix.md), [CSH-039](CSH-039-legacy-retirement.md) | [#81](https://github.com/melliott18/cshell/issues/81) |
| [CSH-050](CSH-050-jobs-signals-evidence.md) | Close jobs, signal and trap evidence gaps | [CSH-036](CSH-036-conformance-matrix.md), [CSH-039](CSH-039-legacy-retirement.md) | [#82](https://github.com/melliott18/cshell/issues/82) |
| [CSH-051](CSH-051-shell-option-evidence.md) | Close base shell-option evidence gaps | [CSH-036](CSH-036-conformance-matrix.md), [CSH-039](CSH-039-legacy-retirement.md) | [#83](https://github.com/melliott18/cshell/issues/83) |
| [CSH-052](CSH-052-host-utility-evidence.md) | Close host utility and intrinsic lookup evidence gaps | [CSH-036](CSH-036-conformance-matrix.md), [CSH-039](CSH-039-legacy-retirement.md) | [#84](https://github.com/melliott18/cshell/issues/84) |
| [CSH-053](CSH-053-multibyte-lexical-boundaries.md) | Preserve syntax-valued bytes inside multibyte source characters | [CSH-004](CSH-004-lexer-and-words.md) | [#86](https://github.com/melliott18/cshell/issues/86) |
| [CSH-054](CSH-054-signal-contract-gaps.md) | Complete residual jobs and signal contracts | [CSH-034](CSH-034-job-control.md), [CSH-035](CSH-035-traps-and-signal-semantics.md) | [#90](https://github.com/melliott18/cshell/issues/90) |
| [CSH-055](CSH-055-execution-contract-gaps.md) | Complete residual execution contracts | [CSH-031](CSH-031-evaluation-builtins.md), [CSH-039](CSH-039-legacy-retirement.md) | [#92](https://github.com/melliott18/cshell/issues/92) |
| [CSH-056](CSH-056-host-contract-gaps.md) | Resolve residual host utility contracts | [CSH-039](CSH-039-legacy-retirement.md) | [#97](https://github.com/melliott18/cshell/issues/97) |
| [CSH-057](CSH-057-job-lifecycle-boundaries.md) | Verify remaining job lifecycle boundaries | [CSH-034](CSH-034-job-control.md), [CSH-035](CSH-035-traps-and-signal-semantics.md) | [#99](https://github.com/melliott18/cshell/issues/99) |
| [CSH-058](CSH-058-signal-edge-evidence.md) | Complete signal inheritance and permission evidence | [CSH-035](CSH-035-traps-and-signal-semantics.md) | [#100](https://github.com/melliott18/cshell/issues/100) |
| [CSH-059](CSH-059-host-boundary-capabilities.md) | Extend qualified host boundary capabilities | [CSH-056](CSH-056-host-contract-gaps.md) | [#101](https://github.com/melliott18/cshell/issues/101) |
| [CSH-060](CSH-060-extended-host-environments.md) | Qualify remaining host environments and limits | [CSH-059](CSH-059-host-boundary-capabilities.md) | [#106](https://github.com/melliott18/cshell/issues/106) |
| [CSH-061](CSH-061-host-environment-residuals.md) | Resolve remaining host environment contracts | [CSH-060](CSH-060-extended-host-environments.md) | [#110](https://github.com/melliott18/cshell/issues/110) |
| [CSH-062](CSH-062-host-contract-controlled-platforms.md) | Supply remaining controlled host platforms | [CSH-061](CSH-061-host-environment-residuals.md) | [#116](https://github.com/melliott18/cshell/issues/116) |
| [CSH-063](CSH-063-host-platform-residual-qualification.md) | Qualify remaining supplied host platforms | [CSH-062](CSH-062-host-contract-controlled-platforms.md) | [#122](https://github.com/melliott18/cshell/issues/122) |
| [CSH-064](CSH-064-host-platform-external-prerequisites.md) | Supply external prerequisites for remaining host contracts | [CSH-063](CSH-063-host-platform-residual-qualification.md) | [#127](https://github.com/melliott18/cshell/issues/127) |

| [CSH-065](CSH-065-interactive-parser-recovery.md) | Recover from interactive main-parser syntax errors | [CSH-039](CSH-039-legacy-retirement.md) | [#134](https://github.com/melliott18/cshell/issues/134) |
| [CSH-066](CSH-066-resource-bounded-nesting.md) | Remove arbitrary shell nesting limits | [CSH-005](CSH-005-parser-and-ast.md), [CSH-028](CSH-028-control-flow-and-functions.md), [CSH-041](CSH-041-arithmetic-substitution-replay.md) | [#135](https://github.com/melliott18/cshell/issues/135) |
| [CSH-067](CSH-067-shell-locale-pathname-qualification.md) | Qualify remaining shell locale and pathname boundaries | [CSH-042](CSH-042-locale-semantics.md), [CSH-047](CSH-047-expansion-evidence.md), [CSH-053](CSH-053-multibyte-lexical-boundaries.md) | [#136](https://github.com/melliott18/cshell/issues/136) |
| [CSH-068](CSH-068-host-system-contract-inventory.md) | Inventory the complete required host utility contract | [CSH-052](CSH-052-host-utility-evidence.md), [CSH-056](CSH-056-host-contract-gaps.md) | [#137](https://github.com/melliott18/cshell/issues/137) |
| [CSH-069](CSH-069-historical-failure-dispositions.md) | Disposition retained unexplained validation failures | [CSH-046](CSH-046-invocation-syntax-evidence.md), [CSH-047](CSH-047-expansion-evidence.md), [CSH-048](CSH-048-state-builtin-evidence.md), [CSH-049](CSH-049-execution-evidence.md), [CSH-051](CSH-051-shell-option-evidence.md), [CSH-055](CSH-055-execution-contract-gaps.md), [CSH-058](CSH-058-signal-edge-evidence.md) | [#138](https://github.com/melliott18/cshell/issues/138) |

| [CSH-070](CSH-070-host-formatted-output.md) | Qualify host printf and echo contracts | [CSH-052](CSH-052-host-utility-evidence.md), [CSH-056](CSH-056-host-contract-gaps.md) | [#142](https://github.com/melliott18/cshell/issues/142) |
| [CSH-071](CSH-071-host-permissions-identities.md) | Qualify host predicates, permissions and identities | [CSH-052](CSH-052-host-utility-evidence.md), [CSH-056](CSH-056-host-contract-gaps.md) | [#143](https://github.com/melliott18/cshell/issues/143) |
| [CSH-072](CSH-072-host-filesystem-paths.md) | Qualify host filesystem and pathname utilities | [CSH-052](CSH-052-host-utility-evidence.md), [CSH-056](CSH-056-host-contract-gaps.md) | [#144](https://github.com/melliott18/cshell/issues/144) |
| [CSH-073](CSH-073-host-text-streams.md) | Qualify host text and byte stream utilities | [CSH-052](CSH-052-host-utility-evidence.md), [CSH-056](CSH-056-host-contract-gaps.md) | [#145](https://github.com/melliott18/cshell/issues/145) |
| [CSH-074](CSH-074-host-languages-editors.md) | Qualify host languages, editors and argument construction | [CSH-052](CSH-052-host-utility-evidence.md), [CSH-056](CSH-056-host-contract-gaps.md) | [#146](https://github.com/melliott18/cshell/issues/146) |
| [CSH-075](CSH-075-host-execution-processes.md) | Qualify host execution and process utilities | [CSH-052](CSH-052-host-utility-evidence.md), [CSH-056](CSH-056-host-contract-gaps.md) | [#147](https://github.com/melliott18/cshell/issues/147) |
| [CSH-076](CSH-076-host-locale-catalogs.md) | Qualify host locale and message catalog utilities | [CSH-052](CSH-052-host-utility-evidence.md), [CSH-056](CSH-056-host-contract-gaps.md) | [#148](https://github.com/melliott18/cshell/issues/148) |
| [CSH-077](CSH-077-host-terminal-utilities.md) | Qualify host terminal and session utilities | [CSH-052](CSH-052-host-utility-evidence.md), [CSH-056](CSH-056-host-contract-gaps.md) | [#149](https://github.com/melliott18/cshell/issues/149) |
| [CSH-078](CSH-078-host-service-utilities.md) | Qualify host scheduling, mail and service utilities | [CSH-052](CSH-052-host-utility-evidence.md), [CSH-056](CSH-056-host-contract-gaps.md) | [#150](https://github.com/melliott18/cshell/issues/150) |
| [CSH-080](CSH-080-filesystem-remaining-contracts.md) | Qualify remaining filesystem provider and fault contracts | [CSH-072](CSH-072-host-filesystem-paths.md) | [#158](https://github.com/melliott18/cshell/issues/158) |
| [CSH-084](CSH-084-filesystem-residual-environments.md) | Supply residual filesystem environments and contract oracles | [CSH-080](CSH-080-filesystem-remaining-contracts.md) | [#178](https://github.com/melliott18/cshell/issues/178) |
| [CSH-085](CSH-085-filesystem-isolated-contracts.md) | Supply remaining filesystem contracts and isolated environments | [CSH-084](CSH-084-filesystem-residual-environments.md) | [#181](https://github.com/melliott18/cshell/issues/181) |
| [CSH-086](CSH-086-filesystem-unsupplied-contracts.md) | Qualify unsupplied filesystem environments and utility contracts | [CSH-085](CSH-085-filesystem-isolated-contracts.md) | [#183](https://github.com/melliott18/cshell/issues/183) |
| [CSH-087](CSH-087-filesystem-environment-followup.md) | Supply remaining filesystem environments after terminal qualification | [CSH-086](CSH-086-filesystem-unsupplied-contracts.md) | [#185](https://github.com/melliott18/cshell/issues/185) |
| [CSH-088](CSH-088-filesystem-remaining-environments.md) | Supply filesystem environments beyond bounded decision graphs | [CSH-087](CSH-087-filesystem-environment-followup.md) | [#187](https://github.com/melliott18/cshell/issues/187) |
| [CSH-089](CSH-089-filesystem-environment-residuals.md) | Supply remaining filesystem environments after metadata qualification | [CSH-088](CSH-088-filesystem-remaining-environments.md) | [#189](https://github.com/melliott18/cshell/issues/189) |
| [CSH-090](CSH-090-filesystem-environment-residuals.md) | Supply remaining filesystem environments after recursive decision qualification | [CSH-089](CSH-089-filesystem-environment-residuals.md) | [#191](https://github.com/melliott18/cshell/issues/191) |
| [CSH-091](CSH-091-filesystem-environment-residuals.md) | Supply remaining filesystem environments after pathname boundary qualification | [CSH-090](CSH-090-filesystem-environment-residuals.md) | [#193](https://github.com/melliott18/cshell/issues/193) |
| [CSH-092](CSH-092-filesystem-environment-residuals.md) | Supply remaining filesystem environments after physical cwd qualification | [CSH-091](CSH-091-filesystem-environment-residuals.md) | [#195](https://github.com/melliott18/cshell/issues/195) |
| [CSH-093](CSH-093-filesystem-environment-residuals.md) | Supply remaining filesystem environments after creation-mode qualification | [CSH-092](CSH-092-filesystem-environment-residuals.md) | [#197](https://github.com/melliott18/cshell/issues/197) |
| [CSH-094](CSH-094-filesystem-environment-residuals.md) | Supply remaining filesystem environments after output-error qualification | [CSH-093](CSH-093-filesystem-environment-residuals.md) | [#199](https://github.com/melliott18/cshell/issues/199) |
| [CSH-095](CSH-095-filesystem-environment-residuals.md) | Supply remaining filesystem environments after logical cwd fallback qualification | [CSH-094](CSH-094-filesystem-environment-residuals.md) | [#201](https://github.com/melliott18/cshell/issues/201) |
| [CSH-096](CSH-096-filesystem-environment-residuals.md) | Supply remaining filesystem environments after numeric magic qualification | [CSH-095](CSH-095-filesystem-environment-residuals.md) | [#203](https://github.com/melliott18/cshell/issues/203) |
| [CSH-097](CSH-097-filesystem-environment-residuals.md) | Supply remaining filesystem environments after calendar timestamp qualification | [CSH-096](CSH-096-filesystem-environment-residuals.md) | [#205](https://github.com/melliott18/cshell/issues/205) |
| [CSH-098](CSH-098-filesystem-environment-residuals.md) | Supply remaining filesystem environments after reference timestamp qualification | [CSH-097](CSH-097-filesystem-environment-residuals.md) | [#207](https://github.com/melliott18/cshell/issues/207) |
| [CSH-099](CSH-099-filesystem-environment-residuals.md) | Supply remaining filesystem environments after date-form and timezone qualification | [CSH-098](CSH-098-filesystem-environment-residuals.md) | [#209](https://github.com/melliott18/cshell/issues/209) |
| [CSH-100](CSH-100-filesystem-environment-residuals.md) | Supply remaining filesystem environments after explicit daylight-saving rule qualification | [CSH-099](CSH-099-filesystem-environment-residuals.md) | [#211](https://github.com/melliott18/cshell/issues/211) |
| [CSH-101](CSH-101-filesystem-environment-residuals.md) | Supply remaining filesystem environments after Julian and numbered daylight-saving rule qualification | [CSH-100](CSH-100-filesystem-environment-residuals.md) | [#213](https://github.com/melliott18/cshell/issues/213) |
| [CSH-102](CSH-102-filesystem-environment-residuals.md) | Supply remaining filesystem environments after explicit transition-clock qualification | [CSH-101](CSH-101-filesystem-environment-residuals.md) | [#215](https://github.com/melliott18/cshell/issues/215) |
| [CSH-103](CSH-103-filesystem-environment-residuals.md) | Supply remaining filesystem environments after string-magic qualification | [CSH-102](CSH-102-filesystem-environment-residuals.md) | [#217](https://github.com/melliott18/cshell/issues/217) |
| [CSH-104](CSH-104-filesystem-environment-residuals.md) | Supply remaining filesystem environments after magic-message qualification | [CSH-103](CSH-103-filesystem-environment-residuals.md) | [#219](https://github.com/melliott18/cshell/issues/219) |
| [CSH-105](CSH-105-filesystem-environment-residuals.md) | Supply remaining filesystem environments after portable numeric magic qualification | [CSH-104](CSH-104-filesystem-environment-residuals.md) | [#221](https://github.com/melliott18/cshell/issues/221) |
| [CSH-106](CSH-106-filesystem-environment-residuals.md) | Supply remaining filesystem environments after default numeric magic qualification | [CSH-105](CSH-105-filesystem-environment-residuals.md) | [#223](https://github.com/melliott18/cshell/issues/223) |
| [CSH-107](CSH-107-filesystem-environment-residuals.md) | Supply remaining filesystem environments after opaque link byte qualification | [CSH-106](CSH-106-filesystem-environment-residuals.md) | [#225](https://github.com/melliott18/cshell/issues/225) |
| [CSH-108](CSH-108-filesystem-environment-residuals.md) | Supply remaining filesystem environments after omitted-who mode qualification | [CSH-107](CSH-107-filesystem-environment-residuals.md) | [#227](https://github.com/melliott18/cshell/issues/227) |
| [CSH-109](CSH-109-filesystem-environment-residuals.md) | Supply remaining filesystem environments after parent graph qualification | [CSH-108](CSH-108-filesystem-environment-residuals.md) | [#229](https://github.com/melliott18/cshell/issues/229) |
| [CSH-110](CSH-110-filesystem-environment-residuals.md) | Supply remaining filesystem environments after removal graph qualification | [CSH-109](CSH-109-filesystem-environment-residuals.md) | [#231](https://github.com/melliott18/cshell/issues/231) |
| [CSH-111](CSH-111-filesystem-environment-residuals.md) | Supply remaining filesystem environments after link graph qualification | [CSH-110](CSH-110-filesystem-environment-residuals.md) | [#233](https://github.com/melliott18/cshell/issues/233) |
| [CSH-112](CSH-112-filesystem-environment-residuals.md) | Supply remaining filesystem environments after link permission qualification | [CSH-111](CSH-111-filesystem-environment-residuals.md) | [#235](https://github.com/melliott18/cshell/issues/235) |
| [CSH-113](CSH-113-filesystem-environment-residuals.md) | Supply remaining filesystem environments after touch permission qualification | [CSH-112](CSH-112-filesystem-environment-residuals.md) | [#237](https://github.com/melliott18/cshell/issues/237) |
| [CSH-114](CSH-114-filesystem-environment-residuals.md) | Supply remaining filesystem environments after touch creation qualification | [CSH-113](CSH-113-filesystem-environment-residuals.md) | Pending allocation |
| [CSH-079](CSH-079-formatted-output-residuals.md) | Remaining formatted-output environments and Darwin exec cleanup | [CSH-052](CSH-052-host-utility-evidence.md), [CSH-056](CSH-056-host-contract-gaps.md) | [#157](https://github.com/melliott18/cshell/issues/157) |

| [CSH-081](CSH-081-host-terminal-residual-contracts.md) | Qualify residual terminal and session contracts | [CSH-077](CSH-077-host-terminal-utilities.md) | [#159](https://github.com/melliott18/cshell/issues/159) |

| [CSH-115](CSH-115-filesystem-environment-residuals.md) | Supply remaining filesystem environments after touch object qualification | [CSH-114](CSH-114-filesystem-environment-residuals.md) | [#242](https://github.com/melliott18/cshell/issues/242) |
| [CSH-116](CSH-116-filesystem-environment-residuals.md) | Supply remaining filesystem environments after ls block-allocation qualification | [CSH-115](CSH-115-filesystem-environment-residuals.md) | [#244](https://github.com/melliott18/cshell/issues/244) |
| [CSH-117](CSH-117-filesystem-environment-residuals.md) | Supply remaining filesystem environments after ls directory-total qualification | [CSH-116](CSH-116-filesystem-environment-residuals.md) | [#246](https://github.com/melliott18/cshell/issues/246) |
| [CSH-118](CSH-118-filesystem-environment-residuals.md) | Supply remaining filesystem environments after ls inode/type qualification | [CSH-117](CSH-117-filesystem-environment-residuals.md) | [#248](https://github.com/melliott18/cshell/issues/248) |
| [CSH-119](CSH-119-filesystem-environment-residuals.md) | Supply remaining filesystem environments after ls socket qualification | [CSH-118](CSH-118-filesystem-environment-residuals.md) | [#250](https://github.com/melliott18/cshell/issues/250) |
| [CSH-120](CSH-120-filesystem-environment-residuals.md) | Supply remaining filesystem environments after ls hidden-entry qualification | [CSH-119](CSH-119-filesystem-environment-residuals.md) | [#252](https://github.com/melliott18/cshell/issues/252) |
| [CSH-121](CSH-121-filesystem-environment-residuals.md) | Supply remaining filesystem environments after recursive ls qualification | [CSH-120](CSH-120-filesystem-environment-residuals.md) | [#254](https://github.com/melliott18/cshell/issues/254) |
| [CSH-122](CSH-122-filesystem-environment-residuals.md) | Supply remaining filesystem environments after mixed ls operands | [CSH-121](CSH-121-filesystem-environment-residuals.md) | [#256](https://github.com/melliott18/cshell/issues/256) |
| [CSH-123](CSH-123-filesystem-environment-residuals.md) | Supply remaining filesystem environments after literal and quoted ls filename qualification | [CSH-122](CSH-122-filesystem-environment-residuals.md) | [#258](https://github.com/melliott18/cshell/issues/258) |
| [CSH-124](CSH-124-filesystem-environment-residuals.md) | Supply remaining filesystem environments after ls output-error qualification | [CSH-123](CSH-123-filesystem-environment-residuals.md) | [#260](https://github.com/melliott18/cshell/issues/260) |
| [CSH-125](CSH-125-filesystem-environment-residuals.md) | Supply remaining filesystem environments after ls UTF-8 qualification | [CSH-124](CSH-124-filesystem-environment-residuals.md) | [#262](https://github.com/melliott18/cshell/issues/262) |
| [CSH-126](CSH-126-filesystem-environment-residuals.md) | Supply remaining filesystem environments after ls stream-format qualification | [CSH-125](CSH-125-filesystem-environment-residuals.md) | [#264](https://github.com/melliott18/cshell/issues/264) |
| [CSH-127](CSH-127-filesystem-environment-residuals.md) | Supply remaining filesystem environments after ls long-listing qualification | [CSH-126](CSH-126-filesystem-environment-residuals.md) | [#266](https://github.com/melliott18/cshell/issues/266) |
| [CSH-128](CSH-128-filesystem-environment-residuals.md) | Supply remaining filesystem environments after ls permission-field qualification | [CSH-127](CSH-127-filesystem-environment-residuals.md) | [#268](https://github.com/melliott18/cshell/issues/268) |
| [CSH-129](CSH-129-ed-signal-response.md) | Investigate intermittent ed SIGINT response capture | None | [#269](https://github.com/melliott18/cshell/issues/269) |
| [CSH-130](CSH-130-filesystem-environment-residuals.md) | Supply remaining filesystem environments after ls date qualification | [CSH-128](CSH-128-filesystem-environment-residuals.md) | [#271](https://github.com/melliott18/cshell/issues/271) |
| [CSH-131](CSH-131-filesystem-environment-residuals.md) | Supply remaining filesystem environments after ls time selection | [CSH-130](CSH-130-filesystem-environment-residuals.md) | [#274](https://github.com/melliott18/cshell/issues/274) |
| [CSH-132](CSH-132-filesystem-environment-residuals.md) | Supply remaining filesystem environments after ls change-time qualification | [CSH-131](CSH-131-filesystem-environment-residuals.md) | [#276](https://github.com/melliott18/cshell/issues/276) |
| [CSH-133](CSH-133-filesystem-environment-residuals.md) | Supply remaining filesystem environments after ls size-sort qualification | [CSH-132](CSH-132-filesystem-environment-residuals.md) | [#278](https://github.com/melliott18/cshell/issues/278) |
| [CSH-134](CSH-134-filesystem-environment-residuals.md) | Supply remaining filesystem environments after ls symbolic-link size qualification | [CSH-133](CSH-133-filesystem-environment-residuals.md) | [#280](https://github.com/melliott18/cshell/issues/280) |
| [CSH-135](CSH-135-filesystem-environment-residuals.md) | Supply remaining filesystem environments after ls symbolic-link time qualification | [CSH-134](CSH-134-filesystem-environment-residuals.md) | [#282](https://github.com/melliott18/cshell/issues/282) |
| [CSH-137](CSH-137-filesystem-environment-residuals.md) | Supply remaining filesystem environments after ls symbolic-link change-time qualification | [CSH-135](CSH-135-filesystem-environment-residuals.md) | [#289](https://github.com/melliott18/cshell/issues/289) |
| [CSH-138](CSH-138-ls-sort-precedence.md) | Qualify ls size and time sorting option precedence | [CSH-137](CSH-137-filesystem-environment-residuals.md) | [#292](https://github.com/melliott18/cshell/issues/292) |
| [CSH-139](CSH-139-filesystem-environment-residuals.md) | Supply remaining filesystem environments after ls sorting-precedence qualification | [CSH-137](CSH-137-filesystem-environment-residuals.md), [CSH-138](CSH-138-ls-sort-precedence.md) | [#294](https://github.com/melliott18/cshell/issues/294) |
| [CSH-140](CSH-140-filesystem-environment-residuals.md) | Supply remaining filesystem environments after ls time-selector qualification | [CSH-139](CSH-139-filesystem-environment-residuals.md) | [#296](https://github.com/melliott18/cshell/issues/296) |
| [CSH-141](CSH-141-ls-cyclic-links.md) | Qualify ls cyclic-link failures and retain filesystem residuals | [CSH-140](CSH-140-filesystem-environment-residuals.md) | [#299](https://github.com/melliott18/cshell/issues/299) |
| [CSH-142](CSH-142-ls-link-limits.md) | Qualify ls link-resolution limits and retain filesystem residuals | [CSH-141](CSH-141-ls-cyclic-links.md) | [#301](https://github.com/melliott18/cshell/issues/301) |
| [CSH-143](CSH-143-validation-completion.md) | Complete CSH-142 Linux validation and retain acceptance blockers | [CSH-142](CSH-142-ls-link-limits.md) | [#303](https://github.com/melliott18/cshell/issues/303) |
| [CSH-144](CSH-144-link-boundary-validation.md) | Resolve intermittent link-resolution validation failures | [CSH-143](CSH-143-validation-completion.md) | [#305](https://github.com/melliott18/cshell/issues/305) |
| [CSH-145](CSH-145-ls-recursive-cycles.md) | Qualify ls recursive directory cycles and continuation | [CSH-144](CSH-144-link-boundary-validation.md) | [#307](https://github.com/melliott18/cshell/issues/307) |
| [CSH-147](CSH-147-filesystem-environment-residuals.md) | Qualify remaining filesystem environments after link and recursive-cycle coverage | [CSH-142](CSH-142-ls-link-limits.md), [CSH-145](CSH-145-ls-recursive-cycles.md) | [#313](https://github.com/melliott18/cshell/issues/313) |
| [CSH-148](CSH-148-parent-graph-cleanup.md) | Wait for parent-graph timeout provider cleanup | None | [#315](https://github.com/melliott18/cshell/issues/315) |

## Child implementation tickets

### CSH-002: Legacy safety (superseded)

Parent acceptance: [CSH-002](CSH-002-legacy-safety.md).

| Ticket | Deliverable | Depends on | GitHub |
| --- | --- | --- | --- |
| [CSH-014](CSH-014-input-memory-safety.md) | Make legacy input and command storage safe | [CSH-001](CSH-001-project-foundation.md) | [#15](https://github.com/melliott18/cshell/issues/15) |
| [CSH-015](CSH-015-process-pipe-safety.md) | Contain legacy child and pipe failures | [CSH-001](CSH-001-project-foundation.md) | [#16](https://github.com/melliott18/cshell/issues/16) |

### CSH-003: Define invocation, input lifecycle, and behavioral testing

Parent acceptance: [CSH-003](CSH-003-invocation-and-test-harness.md).

| Ticket | Deliverable | Depends on | GitHub |
| --- | --- | --- | --- |
| [CSH-016](CSH-016-input-and-invocation.md) | Introduce input sources and shell invocation modes | [CSH-001](CSH-001-project-foundation.md) | [#17](https://github.com/melliott18/cshell/issues/17) |
| [CSH-017](CSH-017-test-harness-and-ci.md) | Build a bounded behavioral harness and continuous integration | [CSH-001](CSH-001-project-foundation.md) | [#18](https://github.com/melliott18/cshell/issues/18) |
| [CSH-018](CSH-018-status-and-cli-integration.md) | Integrate invocation modes with command and shell exit statuses | [CSH-016](CSH-016-input-and-invocation.md), [CSH-017](CSH-017-test-harness-and-ci.md), [CSH-019](CSH-019-simple-command-redirections.md) | [#19](https://github.com/melliott18/cshell/issues/19) |

### CSH-006: Execute syntax trees with explicit resource ownership

Parent acceptance: [CSH-006](CSH-006-execution-and-redirection.md).

| Ticket | Deliverable | Depends on | GitHub |
| --- | --- | --- | --- |
| [CSH-019](CSH-019-simple-command-redirections.md) | Execute simple commands with ordered redirections | [CSH-005](CSH-005-parser-and-ast.md), [CSH-022](CSH-022-shell-state-storage.md) | [#20](https://github.com/melliott18/cshell/issues/20) |
| [CSH-020](CSH-020-pipeline-lifecycle.md) | Execute pipelines with explicit child and descriptor ownership | [CSH-019](CSH-019-simple-command-redirections.md) | [#21](https://github.com/melliott18/cshell/issues/21) |
| [CSH-021](CSH-021-lists-and-execution-contexts.md) | Execute lists, groups, and background contexts | [CSH-020](CSH-020-pipeline-lifecycle.md) | [#22](https://github.com/melliott18/cshell/issues/22) |
| [CSH-039](CSH-039-legacy-retirement.md) | Switch cshell to the replacement runtime and delete the legacy code | [CSH-018](CSH-018-status-and-cli-integration.md), [CSH-020](CSH-020-pipeline-lifecycle.md) | [#41](https://github.com/melliott18/cshell/issues/41) |

### CSH-007: Model variables, environments, and positional parameters

Parent acceptance: [CSH-007](CSH-007-variables-and-parameters.md).

| Ticket | Deliverable | Depends on | GitHub |
| --- | --- | --- | --- |
| [CSH-022](CSH-022-shell-state-storage.md) | Define shell variable and parameter storage | [CSH-016](CSH-016-input-and-invocation.md) | [#23](https://github.com/melliott18/cshell/issues/23) |
| [CSH-023](CSH-023-assignment-environments.md) | Apply assignment prefixes by execution category | [CSH-019](CSH-019-simple-command-redirections.md), [CSH-022](CSH-022-shell-state-storage.md) | [#24](https://github.com/melliott18/cshell/issues/24) |

### CSH-008: Implement context-sensitive word expansion

Parent acceptance: [CSH-008](CSH-008-word-expansion.md).

| Ticket | Deliverable | Depends on | GitHub |
| --- | --- | --- | --- |
| [CSH-024](CSH-024-value-expansions.md) | Implement value expansions with quote provenance | [CSH-004](CSH-004-lexer-and-words.md), [CSH-022](CSH-022-shell-state-storage.md) | [#25](https://github.com/melliott18/cshell/issues/25) |
| [CSH-025](CSH-025-field-and-pathname-expansion.md) | Complete field splitting and pathname expansion | [CSH-024](CSH-024-value-expansions.md) | [#26](https://github.com/melliott18/cshell/issues/26) |
| [CSH-026](CSH-026-substitution-and-heredoc-integration.md) | Integrate substitutions and context-sensitive expansion | [CSH-005](CSH-005-parser-and-ast.md), [CSH-006](CSH-006-execution-and-redirection.md), [CSH-007](CSH-007-variables-and-parameters.md), [CSH-025](CSH-025-field-and-pathname-expansion.md) | [#27](https://github.com/melliott18/cshell/issues/27) |
| [CSH-041](CSH-041-arithmetic-substitution-replay.md) | Resolve arithmetic-first command-substitution ambiguity | [CSH-005](CSH-005-parser-and-ast.md), [CSH-024](CSH-024-value-expansions.md) | [#64](https://github.com/melliott18/cshell/issues/64) |

### CSH-009: Add compound commands and shell functions

Parent acceptance: [CSH-009](CSH-009-compounds-and-functions.md).

| Ticket | Deliverable | Depends on | GitHub |
| --- | --- | --- | --- |
| [CSH-027](CSH-027-compound-syntax.md) | Parse compound commands and function definitions | [CSH-005](CSH-005-parser-and-ast.md) | [#28](https://github.com/melliott18/cshell/issues/28) |
| [CSH-028](CSH-028-control-flow-and-functions.md) | Execute control flow and shell functions | [CSH-027](CSH-027-compound-syntax.md), [CSH-006](CSH-006-execution-and-redirection.md), [CSH-007](CSH-007-variables-and-parameters.md), [CSH-008](CSH-008-word-expansion.md) | [#29](https://github.com/melliott18/cshell/issues/29) |

### CSH-010: Complete required builtins, options, and aliases

Parent acceptance: [CSH-010](CSH-010-builtins-options-and-aliases.md).

| Ticket | Deliverable | Depends on | GitHub |
| --- | --- | --- | --- |
| [CSH-029](CSH-029-state-builtins.md) | Implement state builtins and allocate the utility inventory | [CSH-019](CSH-019-simple-command-redirections.md), [CSH-022](CSH-022-shell-state-storage.md) | [#30](https://github.com/melliott18/cshell/issues/30) |
| [CSH-030](CSH-030-alias-substitution.md) | Implement alias storage and token substitution | [CSH-004](CSH-004-lexer-and-words.md), [CSH-005](CSH-005-parser-and-ast.md) | [#31](https://github.com/melliott18/cshell/issues/31) |
| [CSH-031](CSH-031-evaluation-builtins.md) | Complete evaluation, lookup, and remaining utility builtins | [CSH-008](CSH-008-word-expansion.md), [CSH-009](CSH-009-compounds-and-functions.md), [CSH-029](CSH-029-state-builtins.md), [CSH-030](CSH-030-alias-substitution.md) | [#32](https://github.com/melliott18/cshell/issues/32) |
| [CSH-032](CSH-032-shell-options.md) | Complete shell option behavior and interactions | [CSH-008](CSH-008-word-expansion.md), [CSH-009](CSH-009-compounds-and-functions.md), [CSH-029](CSH-029-state-builtins.md), [CSH-031](CSH-031-evaluation-builtins.md) | [#33](https://github.com/melliott18/cshell/issues/33) |

### CSH-011: Implement signals, traps, and interactive job control

Parent acceptance: [CSH-011](CSH-011-signals-and-job-control.md).

| Ticket | Deliverable | Depends on | GitHub |
| --- | --- | --- | --- |
| [CSH-033](CSH-033-pty-test-harness.md) | Add a bounded pseudo-terminal test harness | [CSH-017](CSH-017-test-harness-and-ci.md) | [#34](https://github.com/melliott18/cshell/issues/34) |
| [CSH-034](CSH-034-job-control.md) | Implement process groups and terminal job control | [CSH-006](CSH-006-execution-and-redirection.md), [CSH-033](CSH-033-pty-test-harness.md) | [#35](https://github.com/melliott18/cshell/issues/35) |
| [CSH-035](CSH-035-traps-and-signal-semantics.md) | Complete traps and shell signal semantics | [CSH-009](CSH-009-compounds-and-functions.md), [CSH-031](CSH-031-evaluation-builtins.md), [CSH-032](CSH-032-shell-options.md), [CSH-034](CSH-034-job-control.md) | [#36](https://github.com/melliott18/cshell/issues/36) |

### CSH-012: Audit POSIX conformance and portability

Parent acceptance: [CSH-012](CSH-012-conformance-and-portability.md).

| Ticket | Deliverable | Depends on | GitHub |
| --- | --- | --- | --- |
| [CSH-036](CSH-036-conformance-matrix.md) | Map POSIX requirements to implementation and test evidence | [CSH-001](CSH-001-project-foundation.md) | [#37](https://github.com/melliott18/cshell/issues/37) |
| [CSH-037](CSH-037-portability-audit.md) | Audit integrated conformance and platform portability | [CSH-008](CSH-008-word-expansion.md), [CSH-009](CSH-009-compounds-and-functions.md), [CSH-010](CSH-010-builtins-options-and-aliases.md), [CSH-011](CSH-011-signals-and-job-control.md), [CSH-036](CSH-036-conformance-matrix.md) | [#38](https://github.com/melliott18/cshell/issues/38) |

Read the [contribution workflow](../../CONTRIBUTING.md) before starting work.
Use the [ticket template](TEMPLATE.md) for new work. A child uses its own
explicit prerequisites; it does not inherit all parent completion gates.
Milestones are not closed merely because they were split.

Use [requirements by ticket](../posix-owners.md) to find the POSIX requirements
and intended fixtures assigned to each implementation ticket. Each requirement
links its source, owner, scope and current evidence; update both directions when
splitting or reallocating work.

Tests and conformance evidence grow with each implementation ticket.
CSH-037 is the final audit, not the first testing milestone.

### Ticket identity governance

| Ticket | Deliverable | Depends on | GitHub |
| --- | --- | --- | --- |
| [CSH-083](CSH-083-ticket-allocation.md) | Prevent ticket identity collisions | None | [#176](https://github.com/melliott18/cshell/issues/176) |

New IDs must first be reserved in the [shared allocation ledger](../../CONTRIBUTING.md#reserve-a-ticket-number).
Do not calculate the next ID from this index or a worktree snapshot.

### Integration maintenance

| Ticket | Deliverable | Depends on | GitHub |
| --- | --- | --- | --- |
| [CSH-136](CSH-136-shared-ci.md) | Repair shared CI blockers and verify stacked integration | None | [#284](https://github.com/melliott18/cshell/issues/284) |

The [2026-11-28 integration acceptance](acceptance-review-2026-11-28.md) records
the completed CSH-115–134/136 stack, shared CI repairs and ten remaining owners.
