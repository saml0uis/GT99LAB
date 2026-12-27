"""Generate Player from source. No GT99 installation or previous build required."""
from bridge import root,assemble
import json,sys,hashlib,struct,subprocess,tempfile
from pathlib import Path
def build_player(ml,csc,adapters):
 sys.path.insert(0,str(root/'studio'))
 from events_native import event_image
 from compounds import GRADES
 modules=dict(adapters,installed=assemble(ml,'installed',0,{}))
 writes,code=event_image(None,modules,installed=True)
 plan=bytearray(struct.pack('<ii',len(code),len(writes))+code)
 for i,old,new in writes:
  assert len(old)==len(new)
  plan+=struct.pack('<ii',i,len(old))+old+new
 # Only an allowlist of serial names and hashes of recognized RM identities.
 # No tune search, measured grids, stock TSV, graphics or game program.
 b=root/'benchmarks'
 ref=json.loads((b/'signatures.json').read_bytes())
 paint={a:bytes(c).hex() for a,_,c in ref['paint']}
 allowed=set(json.loads((b/'index.ndjson').read_bytes())['serials'].values())
 allowed.update(p for _,p in GRADES.values() if p)
 for g in range(1,5):
  head,*rows=map(json.loads,(b/f'gt{g}.ndjson').read_text().splitlines())
  for _,k in head['fixed']:allowed.update(k['parts'])
  for _,car,body,setup,*_ in rows:
   if not body:continue
   ident=' '.join(map(str,[car,body,*setup,paint.get(car,'-')]))
   allowed.add(hashlib.sha256(ident.encode('ascii')).hexdigest())
 with tempfile.TemporaryDirectory() as d:
  tmp=Path(d)
  (tmp/'plan').write_bytes(plan)
  (tmp/'allowed').write_bytes('\n'.join(sorted(allowed)).encode('ascii'))
  exe=tmp/'GT99LAB Player.exe'
  subprocess.run([csc,'/nologo','/target:winexe','/optimize+','/deterministic+','/platform:x64',
    '/out:'+str(exe),'/resource:plan,plan','/resource:allowed,allowed',
    '/reference:System.Windows.Forms.dll','/reference:System.Drawing.dll',
    *sorted((root/'player').glob('*.cs'))],cwd=tmp,check=True)
  return exe.read_bytes()
if __name__=='__main__':
 names='multi tyrerouter tyrepanel paint road compact'.split()
 Path('GT99LAB Player.exe').write_bytes(build_player(sys.argv[1],sys.argv[2],{n:assemble(sys.argv[1],n,0,{}) for n in names}))

