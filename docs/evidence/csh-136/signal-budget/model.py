import hashlib,json,os,platform,subprocess,sys,time
from pathlib import Path
sys.path.insert(0, '/Users/mitchell/Projects/cshell/tests')
import smoke
binary=Path('/tmp/cshell-csh054-sanitizer/cshell')
record=dict(binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),platform=platform.platform(),limits=dict(case_seconds=5,suite_seconds=600,output_bytes=65536),compiler=subprocess.check_output(['cc','--version'],text=True),source={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('/Users/mitchell/Projects/cshell/src').glob('*.c')},results=[])
wrapper=Path('/tmp/cshell-csh054-sanitizer/delayed-bin')
wrapper.mkdir(exist_ok=True)
(wrapper/'printf').write_text('#!/bin/sh\n/bin/sleep 0.35\nexec /usr/bin/printf "$@"\n')
(wrapper/'printf').chmod(0o700)
record['model']='Controlled 350ms delay per external printf; demonstrates aggregation mechanism, not a reproduction of hosted scheduling.'
record['wrapper_sha256']=hashlib.sha256((wrapper/'printf').read_bytes()).hexdigest()
for batch in (16,1):
 begun=time.monotonic();cases=[]
 for start in range(0,16,batch):
  ns=range(start,start+batch)
  script=''.join(f'(exit {n}); printf "%s\\n" "$?"\n' for n in ns)
  for mode in ('string','file','stdin'):
   case=dict(name=f'{batch}:{start}:{mode}',stdin='',env={'PATH':str(wrapper)+os.pathsep+os.defpath},expect=dict(stdout=''.join(f'{n}\n' for n in ns),stderr='',status=0))
   if mode=='string':case['args']=['-c',script]
   elif mode=='file':case.update(args=['script'],setup={'script':script})
   else:case['stdin']=script
   cases.append(case)
 for i,c in enumerate(cases):
  t=time.monotonic();errors=smoke.run_case(binary,c,5,65536)
  record['results'].append(dict(batch=batch,name=c['name'],seconds=time.monotonic()-t,errors=errors))
  if errors or i%64==0:print(c['name'],record['results'][-1],flush=True)
  if time.monotonic()-begun>600:raise RuntimeError('suite exceeded600s')
 duration=time.monotonic()-begun
 rs=[r for r in record['results'] if r['batch']==batch]
 print('BATCH',batch,'CASES',len(rs),'FAILURES',sum(bool(r['errors']) for r in rs),'SECONDS',duration,'MAX',max(r['seconds'] for r in rs),flush=True)
 Path('/tmp/cshell-csh054-sanitizer/model.json').write_text(json.dumps(record,indent=2)+'\n')
