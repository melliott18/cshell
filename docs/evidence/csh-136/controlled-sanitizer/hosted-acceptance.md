# Hosted Linux sanitizer acceptance

[Run 46176357225](https://github.com/melliott18/cshell/actions/runs/46176357225)
completed the repaired controlled stage and the previously unreached full
sanitizer stage on the provider-hook fix.
The original 24-failure hosted attempt remains separate evidence.

| Completed job/profile | Passing assertions | Failures |
| --- | ---: | ---: |
| Controlled host utilities | 2,281 | 0 (zero gaps) |
| Controlled permissions | 1,072 | 0 (no missing providers) |
| Full unprivileged public runtime | 3,950 | 0 |
| Full selected filesystem | 16,251 | 0 |
| Full general host | 1,162 | 0 (zero gaps) |
| Full permissions | 988 | 0 |
| Full languages | 1,089 | 0 |
| Full text | 866 | 0 (two existing unavailable cases) |
| Full catalogs | 500 | 0 |
| Full formatted output | 799 | 0 |

The full job also passed all 268 filesystem harness tests and terminal/module
checks. Stock-host observations retain 787 passing assertions and nine known
gaps; these are separate from selected-profile results. The intentional missing
catalog-provider harness test prints `Shared catalog fixtures: FAILED`, followed
by its successful ten-test harness result; this is not a failed qualification.
No ASan or UBSan diagnostic appeared in either completed hosted log.

The full container artifact identifies user `cshell` and exit status 0.
Both evidence/cleanup steps passed, and the logs record removal of the owned
containers. The parent evidence directory retains the complete hosted logs,
container inventories, provider manifests and individual JSON reports under
`hosted-docker-*`, `hosted-full-*`, `hosted-controlled-*`, and
`hosted-host-*-sanitizer.json.gz`.

These results supply Linux ASan/UBSan validation. Ordinary/non-Linux acceptance
uses its separately completed records and byte-identical preprocessing evidence.
