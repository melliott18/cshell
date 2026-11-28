# CSH-054 retained transcript review

Decision: **keep issue #90 open**. The exit-operand deadline repair may complete
its own scoped follow-up after final validation, but it does not dispose the
separate hosted transcript observations below. These observations remain outside the accepted exit-operand repair.

| Record | What is established | Closure consequence |
| --- | --- | --- |
| [September 26 comment: run 36248784353/job 108422789637](https://github.com/melliott18/cshell/issues/90#issuecomment-5847148114) | Original job log was fetched through the GitHub connector. The repeated-background-resume case reports only output mismatch: 7,216 expected versus 7,328 captured bytes, with identical displayed 1,024-byte prefixes. It contains no adjacent status failure. Comment also references [earlier CSH-042 run 36220761709](https://github.com/melliott18/cshell/actions/runs/36220761709). [Original failed job](https://github.com/melliott18/cshell/actions/runs/36248784353/job/108422789637). | Extra bytes are not available in that prefix-only diagnostic; a cause cannot be recovered from the length alone. No explicit disposition of these run identities was found. |
| [September 26 duplicate-run comment](https://github.com/melliott18/cshell/issues/90#issuecomment-5847221145) | Same-tree [passing run 36249340695](https://github.com/melliott18/cshell/actions/runs/36249340695) is distinguished from [failed duplicate 36249343939](https://github.com/melliott18/cshell/actions/runs/36249343939), with 7,216 expected versus 7,440 captured bytes; comment explicitly retains unresolved ownership. | The passing duplicate is not a repair or disposition. |
| [Later job-budget comment](https://github.com/melliott18/cshell/issues/90#issuecomment-5847822312) | A cancelled budget-limited run had no FAIL cases, explicitly separate from the existing transcript failure. | No disposition of the transcript mismatch. |
| [CSH-057 foreground resume evidence](../../csh-057-pty-fix/README.md) | Deterministic SIGCONT/EPERM race repair addresses [later run 36313720185/job 108604370895](https://github.com/melliott18/cshell/actions/runs/36313720185/job/108604370895): status 1 versus 130 and 7,526 versus 7,280 bytes. It has exact forced-ordering before/after evidence. | Valid causal repair for its demonstrated mechanism, but no explicit mapping to the older #90 observations; do not infer matching cause from similar output growth. |
| [CSH-069 H07 disposition](../../../defect-dispositions.md) and [triage boundary](../../csh-069/README.md) | H07 explicitly dispositions the CSH-053 observation at [job 108450341412/run 36258729341](https://github.com/melliott18/cshell/actions/runs/36258729341/job/108450341412). The triage record says similar symptoms across revisions are not duplicate attempts or proof of a common cause. | Existing scoped unknown-cause acceptance cannot silently be expanded to the three older run identities. |

No source repair or status change was made by this read-only review. Preserve
these exact comments and record the remaining investigation/disposition under
CSH-054. Issue comments remain part of the acceptance record alongside Markdown
criteria and the exit-operand follow-up.

Original job failure neighborhood and source URL: [retained excerpt](historical-transcript-excerpt.txt). The historical diagnostic exposes a prefix and byte count only; no complete original output tail is claimed.
