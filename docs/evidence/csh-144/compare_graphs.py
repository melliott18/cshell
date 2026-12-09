"""Linux-only diagnostic: compare fixed 40-hop graphs without cshell or ls.

Exit 1 on any unexpected stat result. A 40-hop boundary is a diagnostic
control on the measured Linux hosts, not a portable qualification assumption.
"""
import errno,json,os,sys,tempfile,time
from pathlib import Path
n=int(sys.argv[1]) if len(sys.argv)>1 else 10000
with tempfile.TemporaryDirectory() as tmp:
 root=Path(tmp).resolve()
 (root/'target').write_bytes(b'x')
 identity=(root/'target').stat().st_ino
 for kind in ('dotdot','absolute','local'):
  d=root/kind; d.mkdir()
  os.link(root/'target',d/'target')
  for i in range(1,42):
   target={'dotdot':'../target','absolute':str(root/'target'),'local':'target'}[kind] if i==1 else str(i-1)
   (d/str(i)).symlink_to(target)
 failures={k:[] for k in ('dotdot','absolute','local')}
 start=time.monotonic()
 for repeat in range(n):
  for depth in (20,21,25,29,31,39,40,41):
   for kind in failures:
    try:
     observed=0 if (root/kind/str(depth)).stat().st_ino==identity else -1
    except OSError as e: observed=e.errno
    expected=errno.ELOOP if depth>40 else 0
    if observed!=expected: failures[kind].append([repeat,depth,observed])
 print(json.dumps(dict(uname=list(os.uname()),uid=os.getuid(),iterations=n,seconds=time.monotonic()-start,failures=failures)))

raise SystemExit(any(failures.values()))
