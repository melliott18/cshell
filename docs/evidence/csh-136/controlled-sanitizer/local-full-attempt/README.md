# Local controlled sanitizer success and superseded full run

The current-source Linux arm64 snapshot built with GCC 12 ASan/UBSan and `-Werror`.
Both controlled commands completed: 2,281 utility assertions passed with zero
failures or gaps, and 1,072 permission assertions passed with zero failures or
missing providers. The source hashes, compiler identity, provider manifest,
commands, logs and JSON results are retained here.

The following complete unprivileged sanitizer command was still running when
hosted run 46176357225 completed both its controlled and full sanitizer jobs.
The redundant local run was explicitly stopped, returning status 143. Its
partial log is retained as **superseded/cancelled, not passing**. The named
`cshell-csh136-full-sanitizer` container was stopped and its automatic removal
was verified by an empty exact-name container listing. `container-before-stop`
records the owned container before shutdown; `disposition.json` records why it
was stopped.

Hosted acceptance uses the completed controlled job 141075861324 and full job
141075861122, not this interrupted local full run.
