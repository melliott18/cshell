# Requirements by owning ticket

Current audit disposition: [CSH-012 closure](conformance-closure.md),
[complete utility inventory](host-system-inventory.md), and [defect dispositions](defect-dispositions.md).

The [CSH-012 acceptance review](conformance-acceptance-review.md) at `c8c1c91`
records current requirement gaps, defect ownership, platform results and documentation corrections.

Use this reverse index with the [language/invocation matrix](posix-matrix.md),
[utilities and options](posix-utilities.md), and [evidence conventions](posix-evidence.md).
Each requirement link lands on its source, scope, intended fixture and current
evidence; each requirement row links back to its owners. A ticket appearing here
has assigned work, not verified behavior. Shared rows require integration between
all listed owners. Planned fixture IDs become actual test links in the same rows
when implemented.

Maintain this index whenever an owner changes or a row is split. Include every
owner named in a requirement table's owner cell. Scope decision coordinators
must allocate new linked implementation tickets before claiming the work is
covered by an existing ticket.

| Owning ticket | Requirement IDs |
| --- | --- |
| [CSH-004](tickets/CSH-004-lexer-and-words.md) | [LEX-001](posix-matrix.md#lex-001), [LEX-002](posix-matrix.md#lex-002), [LEX-003](posix-matrix.md#lex-003), [LEX-004](posix-matrix.md#lex-004), [LEX-005](posix-matrix.md#lex-005), [LEX-006](posix-matrix.md#lex-006), [GRAM-003](posix-matrix.md#gram-003), [ENV-004](posix-matrix.md#env-004) |
| [CSH-005](tickets/CSH-005-parser-and-ast.md) | [LEX-006](posix-matrix.md#lex-006), [GRAM-001](posix-matrix.md#gram-001), [GRAM-002](posix-matrix.md#gram-002), [GRAM-003](posix-matrix.md#gram-003), [GRAM-005](posix-matrix.md#gram-005) |
| [CSH-016](tickets/CSH-016-input-and-invocation.md) | [SH-001](posix-matrix.md#sh-001), [SH-002](posix-matrix.md#sh-002), [SH-003](posix-matrix.md#sh-003), [SH-004](posix-matrix.md#sh-004), [SH-005](posix-matrix.md#sh-005), [SH-006](posix-matrix.md#sh-006), [SH-007](posix-matrix.md#sh-007), [GRAM-005](posix-matrix.md#gram-005), [ENV-005](posix-matrix.md#env-005), [O-001](posix-utilities.md#o-001), [O-022](posix-utilities.md#o-022) |
| [CSH-018](tickets/CSH-018-status-and-cli-integration.md) | [SH-001](posix-matrix.md#sh-001), [SH-004](posix-matrix.md#sh-004), [SH-005](posix-matrix.md#sh-005), [SH-008](posix-matrix.md#sh-008), [GRAM-005](posix-matrix.md#gram-005), [EXEC-015](posix-matrix.md#exec-015), [EXEC-016](posix-matrix.md#exec-016), [U-008](posix-utilities.md#u-008) |
| [CSH-019](tickets/CSH-019-simple-command-redirections.md) | [SH-009](posix-matrix.md#sh-009), [RED-001](posix-matrix.md#red-001), [RED-002](posix-matrix.md#red-002), [RED-003](posix-matrix.md#red-003), [RED-004](posix-matrix.md#red-004), [RED-005](posix-matrix.md#red-005), [RED-006](posix-matrix.md#red-006), [EXEC-001](posix-matrix.md#exec-001), [EXEC-003](posix-matrix.md#exec-003), [EXEC-004](posix-matrix.md#exec-004), [EXEC-005](posix-matrix.md#exec-005), [EXEC-015](posix-matrix.md#exec-015), [EXEC-016](posix-matrix.md#exec-016), [U-001](posix-utilities.md#u-001), [U-007](posix-utilities.md#u-007), [O-004](posix-utilities.md#o-004), [O-026](posix-utilities.md#o-026) |
| [CSH-020](tickets/CSH-020-pipeline-lifecycle.md) | [EXEC-006](posix-matrix.md#exec-006), [EXEC-007](posix-matrix.md#exec-007), [JOB-002](posix-matrix.md#job-002), [O-013](posix-utilities.md#o-013) |
| [CSH-021](tickets/CSH-021-lists-and-execution-contexts.md) | [EXEC-008](posix-matrix.md#exec-008), [EXEC-009](posix-matrix.md#exec-009), [EXEC-010](posix-matrix.md#exec-010), [ENV-006](posix-matrix.md#env-006), [U-032](posix-utilities.md#u-032) |
| [CSH-022](tickets/CSH-022-shell-state-storage.md) | [SH-002](posix-matrix.md#sh-002), [ENV-001](posix-matrix.md#env-001), [ENV-002](posix-matrix.md#env-002), [ENV-003](posix-matrix.md#env-003), [ENV-005](posix-matrix.md#env-005), [U-023](posix-utilities.md#u-023), [O-025](posix-utilities.md#o-025) |
| [CSH-023](tickets/CSH-023-assignment-environments.md) | [EXEC-001](posix-matrix.md#exec-001), [EXEC-002](posix-matrix.md#exec-002), [EXEC-003](posix-matrix.md#exec-003), [EXEC-005](posix-matrix.md#exec-005), [U-001](posix-utilities.md#u-001), [U-009](posix-utilities.md#u-009), [U-010](posix-utilities.md#u-010), [U-020](posix-utilities.md#u-020), [O-002](posix-utilities.md#o-002) |
| [CSH-024](tickets/CSH-024-value-expansions.md) | [LEX-004](posix-matrix.md#lex-004), [LEX-005](posix-matrix.md#lex-005), [ENV-002](posix-matrix.md#env-002), [EXP-001](posix-matrix.md#exp-001), [EXP-002](posix-matrix.md#exp-002), [EXP-003](posix-matrix.md#exp-003), [EXP-004](posix-matrix.md#exp-004), [EXP-006](posix-matrix.md#exp-006), [O-012](posix-utilities.md#o-012) |
| [CSH-025](tickets/CSH-025-field-and-pathname-expansion.md) | [SH-009](posix-matrix.md#sh-009), [ENV-004](posix-matrix.md#env-004), [EXP-001](posix-matrix.md#exp-001), [EXP-004](posix-matrix.md#exp-004), [EXP-007](posix-matrix.md#exp-007), [EXP-008](posix-matrix.md#exp-008), [EXP-009](posix-matrix.md#exp-009), [EXP-010](posix-matrix.md#exp-010), [EXEC-012](posix-matrix.md#exec-012), [U-027](posix-utilities.md#u-027), [O-006](posix-utilities.md#o-006) |
| [CSH-026](tickets/CSH-026-substitution-and-heredoc-integration.md) | [LEX-004](posix-matrix.md#lex-004), [EXP-001](posix-matrix.md#exp-001), [EXP-005](posix-matrix.md#exp-005), [EXP-011](posix-matrix.md#exp-011), [RED-001](posix-matrix.md#red-001), [RED-004](posix-matrix.md#red-004), [EXEC-001](posix-matrix.md#exec-001), [EXEC-003](posix-matrix.md#exec-003), [ENV-006](posix-matrix.md#env-006), [SIG-003](posix-matrix.md#sig-003) |
| [CSH-027](tickets/CSH-027-compound-syntax.md) | [GRAM-001](posix-matrix.md#gram-001), [GRAM-004](posix-matrix.md#gram-004) |
| [CSH-028](tickets/CSH-028-control-flow-and-functions.md) | [EXP-010](posix-matrix.md#exp-010), [EXEC-002](posix-matrix.md#exec-002), [EXEC-011](posix-matrix.md#exec-011), [EXEC-012](posix-matrix.md#exec-012), [EXEC-013](posix-matrix.md#exec-013), [EXEC-014](posix-matrix.md#exec-014), [ENV-006](posix-matrix.md#env-006), [U-003](posix-utilities.md#u-003), [U-004](posix-utilities.md#u-004), [U-005](posix-utilities.md#u-005), [U-011](posix-utilities.md#u-011), [U-016](posix-utilities.md#u-016) |
| [CSH-029](tickets/CSH-029-state-builtins.md) | [ENV-001](posix-matrix.md#env-001), [ENV-003](posix-matrix.md#env-003), [EXP-011](posix-matrix.md#exp-011), [EXEC-002](posix-matrix.md#exec-002), [U-002](posix-utilities.md#u-002), [U-009](posix-utilities.md#u-009), [U-010](posix-utilities.md#u-010), [U-012](posix-utilities.md#u-012), [U-013](posix-utilities.md#u-013), [U-016](posix-utilities.md#u-016), [U-019](posix-utilities.md#u-019), [U-033](posix-utilities.md#u-033), [U-034](posix-utilities.md#u-034), [U-035](posix-utilities.md#u-035), [U-036](posix-utilities.md#u-036), [U-037](posix-utilities.md#u-037), [U-038](posix-utilities.md#u-038), [U-039](posix-utilities.md#u-039), [U-040](posix-utilities.md#u-040), [U-041](posix-utilities.md#u-041), [O-020](posix-utilities.md#o-020), [O-021](posix-utilities.md#o-021), [O-022](posix-utilities.md#o-022), [O-023](posix-utilities.md#o-023), [O-024](posix-utilities.md#o-024) |
| [CSH-030](tickets/CSH-030-alias-substitution.md) | [LEX-006](posix-matrix.md#lex-006), [ENV-006](posix-matrix.md#env-006), [U-017](posix-utilities.md#u-017), [U-031](posix-utilities.md#u-031) |
| [CSH-031](tickets/CSH-031-evaluation-builtins.md) | [SH-006](posix-matrix.md#sh-006), [ENV-005](posix-matrix.md#env-005), [EXP-011](posix-matrix.md#exp-011), [EXEC-004](posix-matrix.md#exec-004), [EXEC-015](posix-matrix.md#exec-015), [SIG-003](posix-matrix.md#sig-003), [U-001](posix-utilities.md#u-001), [U-005](posix-utilities.md#u-005), [U-006](posix-utilities.md#u-006), [U-007](posix-utilities.md#u-007), [U-011](posix-utilities.md#u-011), [U-014](posix-utilities.md#u-014), [U-020](posix-utilities.md#u-020), [U-021](posix-utilities.md#u-021), [U-023](posix-utilities.md#u-023), [U-024](posix-utilities.md#u-024), [U-027](posix-utilities.md#u-027), [U-028](posix-utilities.md#u-028), [U-029](posix-utilities.md#u-029), [U-030](posix-utilities.md#u-030), [U-034](posix-utilities.md#u-034), [U-035](posix-utilities.md#u-035), [U-036](posix-utilities.md#u-036), [U-037](posix-utilities.md#u-037), [U-038](posix-utilities.md#u-038), [U-039](posix-utilities.md#u-039), [U-040](posix-utilities.md#u-040), [U-041](posix-utilities.md#u-041), [O-007](posix-utilities.md#o-007), [O-011](posix-utilities.md#o-011), [O-014](posix-utilities.md#o-014), [O-017](posix-utilities.md#o-017), [O-021](posix-utilities.md#o-021), [O-022](posix-utilities.md#o-022) |
| [CSH-032](tickets/CSH-032-shell-options.md) | [ENV-005](posix-matrix.md#env-005), [EXP-008](posix-matrix.md#exp-008), [RED-002](posix-matrix.md#red-002), [EXEC-007](posix-matrix.md#exec-007), [U-012](posix-utilities.md#u-012), [O-001](posix-utilities.md#o-001), [O-002](posix-utilities.md#o-002), [O-003](posix-utilities.md#o-003), [O-004](posix-utilities.md#o-004), [O-005](posix-utilities.md#o-005), [O-006](posix-utilities.md#o-006), [O-007](posix-utilities.md#o-007), [O-008](posix-utilities.md#o-008), [O-009](posix-utilities.md#o-009), [O-010](posix-utilities.md#o-010), [O-011](posix-utilities.md#o-011), [O-012](posix-utilities.md#o-012), [O-013](posix-utilities.md#o-013), [O-014](posix-utilities.md#o-014), [O-015](posix-utilities.md#o-015), [O-016](posix-utilities.md#o-016), [O-017](posix-utilities.md#o-017), [O-018](posix-utilities.md#o-018), [O-023](posix-utilities.md#o-023), [O-024](posix-utilities.md#o-024), [O-025](posix-utilities.md#o-025) |
| [CSH-033](tickets/CSH-033-pty-test-harness.md) | [SH-004](posix-matrix.md#sh-004), [SH-007](posix-matrix.md#sh-007), [JOB-001](posix-matrix.md#job-001), [JOB-002](posix-matrix.md#job-002), [JOB-003](posix-matrix.md#job-003), [O-010](posix-utilities.md#o-010), [O-015](posix-utilities.md#o-015), [O-023](posix-utilities.md#o-023), [O-024](posix-utilities.md#o-024), [O-025](posix-utilities.md#o-025) |
| [CSH-034](tickets/CSH-034-job-control.md) | [EXEC-009](posix-matrix.md#exec-009), [JOB-001](posix-matrix.md#job-001), [JOB-002](posix-matrix.md#job-002), [JOB-003](posix-matrix.md#job-003), [SIG-001](posix-matrix.md#sig-001), [U-018](posix-utilities.md#u-018), [U-022](posix-utilities.md#u-022), [U-025](posix-utilities.md#u-025), [U-026](posix-utilities.md#u-026), [U-032](posix-utilities.md#u-032), [O-003](posix-utilities.md#o-003), [O-008](posix-utilities.md#o-008), [O-018](posix-utilities.md#o-018), [O-020](posix-utilities.md#o-020) |
| [CSH-035](tickets/CSH-035-traps-and-signal-semantics.md) | [ENV-005](posix-matrix.md#env-005), [EXEC-015](posix-matrix.md#exec-015), [EXEC-016](posix-matrix.md#exec-016), [SIG-001](posix-matrix.md#sig-001), [SIG-002](posix-matrix.md#sig-002), [SIG-003](posix-matrix.md#sig-003), [U-008](posix-utilities.md#u-008), [U-015](posix-utilities.md#u-015), [U-026](posix-utilities.md#u-026), [U-032](posix-utilities.md#u-032), [O-021](posix-utilities.md#o-021), [O-023](posix-utilities.md#o-023) |
| [CSH-036](tickets/CSH-036-conformance-matrix.md) | [O-020](posix-utilities.md#o-020) |
| [CSH-037](tickets/CSH-037-portability-audit.md) | [SH-009](posix-matrix.md#sh-009), [ENV-004](posix-matrix.md#env-004), [U-034](posix-utilities.md#u-034), [O-020](posix-utilities.md#o-020), [O-021](posix-utilities.md#o-021), [O-026](posix-utilities.md#o-026) |
| [CSH-041](tickets/CSH-041-arithmetic-substitution-replay.md) | [EXP-005](posix-matrix.md#exp-005), [EXP-006](posix-matrix.md#exp-006) |
| [CSH-042](tickets/CSH-042-locale-semantics.md) | [ENV-004](posix-matrix.md#env-004), [EXP-004](posix-matrix.md#exp-004), [EXP-007](posix-matrix.md#exp-007), [EXP-008](posix-matrix.md#exp-008), [EXP-010](posix-matrix.md#exp-010), [EXEC-012](posix-matrix.md#exec-012), [U-027](posix-utilities.md#u-027) |
| [CSH-043](tickets/CSH-043-redirection-offset.md) | [SH-009](posix-matrix.md#sh-009), [O-026](posix-utilities.md#o-026) |
| [CSH-044](tickets/CSH-044-intermittent-bg-prompt.md) | [JOB-002](posix-matrix.md#job-002), [JOB-003](posix-matrix.md#job-003) |
| [CSH-045](tickets/CSH-045-jobs-fixture-timeout.md) | [JOB-003](posix-matrix.md#job-003) |
| [CSH-046](tickets/CSH-046-invocation-syntax-evidence.md) | [SH-001](posix-matrix.md#sh-001), [SH-002](posix-matrix.md#sh-002), [SH-003](posix-matrix.md#sh-003), [SH-004](posix-matrix.md#sh-004), [SH-005](posix-matrix.md#sh-005), [SH-006](posix-matrix.md#sh-006), [SH-007](posix-matrix.md#sh-007), [SH-008](posix-matrix.md#sh-008), [LEX-001](posix-matrix.md#lex-001), [LEX-002](posix-matrix.md#lex-002), [LEX-003](posix-matrix.md#lex-003), [LEX-004](posix-matrix.md#lex-004), [LEX-005](posix-matrix.md#lex-005), [LEX-006](posix-matrix.md#lex-006), [GRAM-001](posix-matrix.md#gram-001), [GRAM-002](posix-matrix.md#gram-002), [GRAM-003](posix-matrix.md#gram-003), [GRAM-004](posix-matrix.md#gram-004), [GRAM-005](posix-matrix.md#gram-005), [U-017](posix-utilities.md#u-017), [U-031](posix-utilities.md#u-031) |
| [CSH-047](tickets/CSH-047-expansion-evidence.md), [clause/condition map and remaining limits](expansion-evidence.md) | [ENV-002](posix-matrix.md#env-002), [ENV-004](posix-matrix.md#env-004), [EXP-001](posix-matrix.md#exp-001), [EXP-002](posix-matrix.md#exp-002), [EXP-003](posix-matrix.md#exp-003), [EXP-004](posix-matrix.md#exp-004), [EXP-005](posix-matrix.md#exp-005), [EXP-006](posix-matrix.md#exp-006), [EXP-007](posix-matrix.md#exp-007), [EXP-008](posix-matrix.md#exp-008), [EXP-009](posix-matrix.md#exp-009), [EXP-010](posix-matrix.md#exp-010), [EXP-011](posix-matrix.md#exp-011) |
| [CSH-048](tickets/CSH-048-state-builtin-evidence.md) ([clause map](state-builtin-evidence.md)) | [ENV-001](posix-matrix.md#env-001), [ENV-003](posix-matrix.md#env-003), [ENV-005](posix-matrix.md#env-005), [ENV-006](posix-matrix.md#env-006), [U-001](posix-utilities.md#u-001), [U-002](posix-utilities.md#u-002), [U-005](posix-utilities.md#u-005), [U-006](posix-utilities.md#u-006), [U-007](posix-utilities.md#u-007), [U-009](posix-utilities.md#u-009), [U-010](posix-utilities.md#u-010), [U-011](posix-utilities.md#u-011), [U-012](posix-utilities.md#u-012), [U-013](posix-utilities.md#u-013), [U-014](posix-utilities.md#u-014), [U-016](posix-utilities.md#u-016), [U-019](posix-utilities.md#u-019), [U-020](posix-utilities.md#u-020), [U-023](posix-utilities.md#u-023), [U-024](posix-utilities.md#u-024), [U-027](posix-utilities.md#u-027), [U-029](posix-utilities.md#u-029), [U-030](posix-utilities.md#u-030), [U-033](posix-utilities.md#u-033) |
| [CSH-049](tickets/CSH-049-execution-evidence.md) | [SH-009](posix-matrix.md#sh-009), [RED-001](posix-matrix.md#red-001), [RED-002](posix-matrix.md#red-002), [RED-003](posix-matrix.md#red-003), [RED-004](posix-matrix.md#red-004), [RED-005](posix-matrix.md#red-005), [RED-006](posix-matrix.md#red-006), [EXEC-001](posix-matrix.md#exec-001), [EXEC-002](posix-matrix.md#exec-002), [EXEC-003](posix-matrix.md#exec-003), [EXEC-004](posix-matrix.md#exec-004), [EXEC-005](posix-matrix.md#exec-005), [EXEC-006](posix-matrix.md#exec-006), [EXEC-007](posix-matrix.md#exec-007), [EXEC-008](posix-matrix.md#exec-008), [EXEC-010](posix-matrix.md#exec-010), [EXEC-011](posix-matrix.md#exec-011), [EXEC-012](posix-matrix.md#exec-012), [EXEC-013](posix-matrix.md#exec-013), [EXEC-014](posix-matrix.md#exec-014), [EXEC-015](posix-matrix.md#exec-015), [EXEC-016](posix-matrix.md#exec-016), [U-003](posix-utilities.md#u-003), [U-004](posix-utilities.md#u-004), [O-026](posix-utilities.md#o-026) |
| [CSH-050](tickets/CSH-050-jobs-signals-evidence.md) | [EXEC-009](posix-matrix.md#exec-009), [JOB-001](posix-matrix.md#job-001), [JOB-002](posix-matrix.md#job-002), [JOB-003](posix-matrix.md#job-003), [SIG-001](posix-matrix.md#sig-001), [SIG-002](posix-matrix.md#sig-002), [SIG-003](posix-matrix.md#sig-003), [U-008](posix-utilities.md#u-008), [U-015](posix-utilities.md#u-015), [U-026](posix-utilities.md#u-026), [U-032](posix-utilities.md#u-032) |
| [CSH-054](tickets/CSH-054-signal-contract-gaps.md) | [EXEC-009](posix-matrix.md#exec-009), [JOB-001](posix-matrix.md#job-001), [JOB-002](posix-matrix.md#job-002), [JOB-003](posix-matrix.md#job-003), [SIG-001](posix-matrix.md#sig-001), [SIG-002](posix-matrix.md#sig-002), [SIG-003](posix-matrix.md#sig-003), [U-008](posix-utilities.md#u-008), [U-015](posix-utilities.md#u-015), [U-026](posix-utilities.md#u-026), [U-032](posix-utilities.md#u-032) |
| [CSH-055](tickets/CSH-055-execution-contract-gaps.md) | [RED-001](posix-matrix.md#red-001), [EXEC-001](posix-matrix.md#exec-001), [EXEC-003](posix-matrix.md#exec-003), [EXEC-004](posix-matrix.md#exec-004), [EXEC-005](posix-matrix.md#exec-005), [EXEC-014](posix-matrix.md#exec-014), [EXEC-015](posix-matrix.md#exec-015), [U-003](posix-utilities.md#u-003), [U-004](posix-utilities.md#u-004) |
| [CSH-051](tickets/CSH-051-shell-option-evidence.md) ([clause map](shell-option-evidence.md), [run records](evidence/csh-051/README.md)) | [O-001](posix-utilities.md#o-001), [O-002](posix-utilities.md#o-002), [O-004](posix-utilities.md#o-004), [O-005](posix-utilities.md#o-005), [O-006](posix-utilities.md#o-006), [O-007](posix-utilities.md#o-007), [O-009](posix-utilities.md#o-009), [O-012](posix-utilities.md#o-012), [O-013](posix-utilities.md#o-013), [O-014](posix-utilities.md#o-014), [O-016](posix-utilities.md#o-016), [O-017](posix-utilities.md#o-017), [O-018](posix-utilities.md#o-018) |
| [CSH-052](tickets/CSH-052-host-utility-evidence.md) ([clause map](host-utility-evidence.md), [runs](evidence/csh-052/README.md)) | [U-026 external host portion](posix-utilities.md#u-026), [U-034](posix-utilities.md#u-034), [U-035](posix-utilities.md#u-035), [U-036](posix-utilities.md#u-036), [U-037](posix-utilities.md#u-037), [U-038](posix-utilities.md#u-038), [U-039](posix-utilities.md#u-039), [U-040](posix-utilities.md#u-040), [U-041](posix-utilities.md#u-041) |
| [CSH-053](tickets/CSH-053-multibyte-lexical-boundaries.md) | [ENV-004](posix-matrix.md#env-004), [LEX-002](posix-matrix.md#lex-002), [LEX-004](posix-matrix.md#lex-004), [EXP-010](posix-matrix.md#exp-010), [U-027](posix-utilities.md#u-027) |
| [CSH-057](tickets/CSH-057-job-lifecycle-boundaries.md) | [EXEC-009](posix-matrix.md#exec-009), [JOB-001](posix-matrix.md#job-001), [JOB-002](posix-matrix.md#job-002), [JOB-003](posix-matrix.md#job-003), [U-032](posix-utilities.md#u-032) |
| [CSH-058](tickets/CSH-058-signal-edge-evidence.md) | [SIG-001](posix-matrix.md#sig-001), [SIG-002](posix-matrix.md#sig-002), [SIG-003](posix-matrix.md#sig-003), [U-015](posix-utilities.md#u-015), [U-026](posix-utilities.md#u-026), [U-032](posix-utilities.md#u-032) |

| [CSH-065](tickets/CSH-065-interactive-parser-recovery.md) | [SH-008](posix-matrix.md#sh-008), [GRAM-005](posix-matrix.md#gram-005), [EXEC-015](posix-matrix.md#exec-015) |
| [CSH-066](tickets/CSH-066-resource-bounded-nesting.md) | [SH-006](posix-matrix.md#sh-006), [GRAM-002](posix-matrix.md#gram-002), [GRAM-004](posix-matrix.md#gram-004), [GRAM-005](posix-matrix.md#gram-005), [EXP-001](posix-matrix.md#exp-001), [EXP-005](posix-matrix.md#exp-005), [EXP-006](posix-matrix.md#exp-006), [EXEC-014](posix-matrix.md#exec-014) |
| [CSH-067](tickets/CSH-067-shell-locale-pathname-qualification.md) | [SH-003](posix-matrix.md#sh-003), [LEX-002](posix-matrix.md#lex-002), [LEX-004](posix-matrix.md#lex-004), [LEX-005](posix-matrix.md#lex-005), [ENV-004](posix-matrix.md#env-004), [EXP-004](posix-matrix.md#exp-004), [EXP-007](posix-matrix.md#exp-007), [EXP-008](posix-matrix.md#exp-008), [EXP-009](posix-matrix.md#exp-009), [EXP-010](posix-matrix.md#exp-010), [EXEC-012](posix-matrix.md#exec-012), [U-017](posix-utilities.md#u-017), [U-027](posix-utilities.md#u-027), [U-031](posix-utilities.md#u-031) |
| [CSH-068](tickets/CSH-068-host-system-contract-inventory.md) | [U-034](posix-utilities.md#u-034), [U-040](posix-utilities.md#u-040), [U-026](posix-utilities.md#u-026), [U-035](posix-utilities.md#u-035), [U-036](posix-utilities.md#u-036), [U-037](posix-utilities.md#u-037), [U-038](posix-utilities.md#u-038), [U-039](posix-utilities.md#u-039) |
| [CSH-070](tickets/CSH-070-host-formatted-output.md) | [U-034](posix-utilities.md#u-034), [U-035](posix-utilities.md#u-035), [U-036](posix-utilities.md#u-036), [U-040](posix-utilities.md#u-040) |
| [CSH-079](tickets/CSH-079-formatted-output-residuals.md) | Remaining [U-034](posix-utilities.md#u-034), [U-035](posix-utilities.md#u-035), [U-036](posix-utilities.md#u-036), [U-040](posix-utilities.md#u-040) formatted-output contracts; [boundary](host-formatted-output.md) |
| [CSH-071](tickets/CSH-071-host-permissions-identities.md) | [U-034](posix-utilities.md#u-034), [U-037](posix-utilities.md#u-037), [U-040](posix-utilities.md#u-040) |
| [CSH-072](tickets/CSH-072-host-filesystem-paths.md) | [U-034](posix-utilities.md#u-034), [U-040](posix-utilities.md#u-040) |
| [CSH-073](tickets/CSH-073-host-text-streams.md) | [U-034](posix-utilities.md#u-034), [U-040](posix-utilities.md#u-040) |
| [CSH-074](tickets/CSH-074-host-languages-editors.md) | [U-034](posix-utilities.md#u-034), [U-040](posix-utilities.md#u-040) |
| [CSH-075](tickets/CSH-075-host-execution-processes.md) | [U-026](posix-utilities.md#u-026), [U-034](posix-utilities.md#u-034), [U-038](posix-utilities.md#u-038), [U-039](posix-utilities.md#u-039), [U-040](posix-utilities.md#u-040) |
| [CSH-076](tickets/CSH-076-host-locale-catalogs.md) | [U-034](posix-utilities.md#u-034), [U-040](posix-utilities.md#u-040) |
| [CSH-077](tickets/CSH-077-host-terminal-utilities.md) | [U-034](posix-utilities.md#u-034), [U-040](posix-utilities.md#u-040) |
| [CSH-078](tickets/CSH-078-host-service-utilities.md) | [U-034](posix-utilities.md#u-034), [U-040](posix-utilities.md#u-040) |
| [CSH-080](tickets/CSH-080-filesystem-remaining-contracts.md) | [U-034](posix-utilities.md#u-034), [U-040](posix-utilities.md#u-040) |

CSH-069 owns the finite historical validation disposition ledger in the current review;
it does not acquire implementation ownership for every family exercised by those runs.

## Supporting and audit tickets

- [CSH-001](tickets/CSH-001-project-foundation.md) provides the baseline build and
  smoke records. Its completion does not verify language requirements.
- [CSH-017](tickets/CSH-017-test-harness-and-ci.md) implements the shared fixture
  infrastructure for all rows. Harness self-checks are separate from shell cases.
- [CSH-033](tickets/CSH-033-pty-test-harness.md) provides terminal infrastructure
  in addition to the PTY requirements explicitly assigned above.
- [CSH-036](tickets/CSH-036-conformance-matrix.md) establishes and reviews this
  inventory; implementation tickets maintain it as their work lands.
- [CSH-037](tickets/CSH-037-portability-audit.md) audits every row across supported
  platforms, including rows not explicitly listing it as an implementation owner.
- [CSH-012](tickets/CSH-012-conformance-and-portability.md) remains the parent
  milestone. This baseline does not complete it or any behavioral milestone.

Open implementation choices D-001–D-008 are linked to affected requirements and
owners in the [choice register](posix-matrix.md#open-implementation-choices).
Option-profile/utility choices are rows in the utility map and appear above.

CSH-026 runtime evidence is recorded in [its ticket](tickets/CSH-026-substitution-and-heredoc-integration.md).
[CSH-041](tickets/CSH-041-arithmetic-substitution-replay.md) additionally owns the
arithmetic-first replay portion of EXP-005 and EXP-006. CSH-035 retains trap and
signal policy for SIG-003; copied substitution environments alone do not close it.

CSH-046 now provides the [clause/condition map and exact runtime/API witnesses](invocation-syntax-evidence.md) for its 21 rows. The mapped limitations remain open; no broad family is promoted to verified.

CSH-049 provides the [execution clause map](execution-evidence.md) for its 25
rows. CSH-055 fixes prefix PATH/builtin selection and adds [scoped residual contract
witnesses](execution-contracts.md) for the previously unverified
execution contracts. Parent rows remain implemented subsets.

CSH-052's scoped host qualification continued through
[CSH-056](tickets/CSH-056-host-contract-gaps.md), followed by
CSH-059/060/061/062/063. Their retained records describe the supplied environments
and exact assertions, not whole utility families.

The retained scoped qualification evidence is
[CSH-064](tickets/CSH-064-host-platform-external-prerequisites.md), now done.
[CSH-070–078](host-system-inventory.md#current-contract-ownership) own further
qualification of the individually retained external contracts transferred by CSH-068.
All 30 stable conditions in `tests/host_capability_limits.py` retain individual
sources, actual environments, executable identities, reasons and separate
implementation owners. [CSH-064 evidence](evidence/csh-064/README.md) preserves
204 strict unequal-ID predicate failures per tested vendor, unsupported tmpfs
ACL setup and the separate `fakeowner` socket-metadata and chmod failures. Missing privileged Darwin,
locales, controlled credentials and physical terminals remain capability limits.
[CSH-064 acceptance reconciliation](evidence/csh-064-acceptance/README.md) also
retains the historical project-owned probe timeout cleanup defect.
[The validated cleanup repair](evidence/csh-064-completion/README.md) satisfies
that acceptance gate; it remains separate from the vendor-owned
utility/libc/platform conditions. The ticket owns the current acceptance status.

The [current CSH-012 acceptance review](conformance-acceptance-review.md) records
completed scoped tickets and the remaining milestone gates. Qualification
ownership does not replace the original implementation owners in the table,
promote U-034–U-037/U-040, or close the system-wide utility obligation.

CSH-140 adds bounded dangling-link ls witnesses: 180 cases / 720 assertions
cover missing-final/prefix and chained links, physical/-H/-L selection and
precedence, C-name order, exact long fields, diagnostics and continuation.
Error-row rendering is selected-provider policy. U-034/U-040 remain partial;
all 21 residual contracts and four retained conditions retain CSH-140 ownership.
Acceptance depends on CSH-139 integration. See [CSH-140 evidence](evidence/csh-140/README.md).
