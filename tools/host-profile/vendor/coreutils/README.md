# Selected cp, mv and rm providers (CSH-086 / CSH-089)

The unmodified release archive is GNU coreutils 9.7 from
<https://ftp.gnu.org/gnu/coreutils/coreutils-9.7.tar.xz>, SHA-256
`e8bb26ad0293f9b5a1fc43fb42ba970e312c66ce92c1b0b16713d7500db251bf`.
The archive contains the corresponding source and GPLv3-or-later notices;
COPYING is also reproduced beside it. No network access is needed to build.

`../../build-cp.sh` verifies and extracts this archive into
ignored build directories, applies `cp-decline-status.patch`, configures and
builds `src/cp` and `src/rm`, then installs cp as `build/host-cp`.
Dependent Make targets install rm as `build/host-rm` and build mv as
`build/host-mv`. Make passes
CC, CPPFLAGS, CFLAGS, LDFLAGS and LIBS; configure/build logs remain under
`build/host-coreutils-build`. The profile manifest records the archive, patch
and selected executable hashes. All platforms select this same patched source.

The patch changes cp and mv decisions to skip an existing destination after a
negative interactive response. POSIX.1-2024 cp EXIT STATUS excludes declined
files from the requested copies. GNU's `--update=none-fail` extension retains
its failure result. No output or process exit status is translated externally.
Linux now selects the patched mv as well: a negative interactive response
retains the source and destination and succeeds, while actual move errors and
the explicit --update=none-fail extension still fail. Darwin retains its stock
mv. The patch is a
local provider repair; it does not claim an accepted upstream change.

The C-locale profile disables message catalogs, ACL support, SELinux and GMP.
Those environments remain unqualified in CSH-087. Existing ordinary ownership,
mode, timestamp, graph, EACCES and EFBIG assertions remain mandatory. Original
Apple and GNU stock-provider failures remain in separate evidence records.

## Recursive rm parent prompts

`rm-parent-prompt.patch` changes the ancestor-retained shortcut only when
explicit `-i` is active. POSIX rm DESCRIPTION 2d requires a separate final
parent decision even after a child was retained. The GNU shortcut can suppress
this decision after declining nested descent. Accepting removal of that still
nonempty parent must attempt removal, diagnose the error, and continue to later
operands. Existing root protection, traversal, non-interactive shortcuts and
normal error handling remain in place. This is a local provider repair, not an
upstream acceptance claim. Both platforms select the same pinned patched source;
stock Apple/GNU results are retained separately without allowances.

## ls time-selector and sort-key precedence (CSH-139)

`ls-time-selector-sort.patch` makes a later `-u` or `-c` restore time sorting
when `-t` has been specified and `-S` currently selects size sorting. Issue 8
ls OPTIONS explicitly makes these selectors compete with `-S` in that case.
Without `-t`, size sorting is retained. The last `-u`/`-c` still selects the
long-format timestamp independently of the final sort key. The shared build
applies this local repair; the manifest records its digest. The upstream 9.7
archive stays unchanged. This is not an upstream acceptance claim. Apple and
GNU stock failures are retained as strict failures with no allowances.
