"""Assemble the public beta from maintained source and locked npm packages."""
from player import build_player
import ast, lzma, argparse, hashlib, json, re, subprocess, zipfile, tempfile, os
from pathlib import Path
from bridge import build,root,assemble
PY_URL='https://www.python.org/ftp/python/3.14.4/python-3.14.4-embed-amd64.zip'
PY_SHA='cda80a9b1e75c0f1b4f9872ca1b417f0d19bce32facc811aea9180e70fad5fb9'
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
def need(test,reason):
 if not test:raise ValueError(reason)
def package(a):
 files={}
 def add(k,b):
  need(k not in files and '..' not in k and not k.startswith('/') and ':' not in k and '\\' not in k,k)
  if not k.startswith(('Programs/python/','Programs/benchmarks/')):
   need(Path(k).suffix in ('.txt','.html','.css','.md','.js','.json','.py','.cmd','.tsv'),k)
   need(not b.startswith((b'MZ',b'GTLS')),k)
   b.decode('utf8')
   need(not re.search(rb'[A-Za-z]:[\\/]+(?:users|gt99|github)[\\/]|hybrid-lab|studio-rc1|sourceMappingURL',b,re.I),k)
  if k.endswith('.py'):compile(b,k,'exec')
  files[k]=b
 runtime=a.python_zip.read_bytes()
 need(sha(runtime)==PY_SHA,'Supply verified '+PY_URL)
 import io
 with zipfile.ZipFile(io.BytesIO(runtime)) as archive:
  for name in archive.namelist():
   need('/' not in name and not name.startswith('.'),'Unexpected runtime entry')
   add('Programs/python/'+name,archive.read(name))
 table_hashes=ast.literal_eval((root/'studio/pins.py').read_text().split('TABLES=',1)[1])
 raw=(root/'benchmarks/signatures.json').read_bytes().replace(b'\r\n',b'\n')
 need(("SIGNATURES='"+sha(raw)+"'") in (root/'studio/pins.py').read_text(),'Changed reference signatures')
 add('Programs/benchmarks/signatures.xz',lzma.compress(raw))
 for g in ['index','gt1','gt2','gt3','gt4']:
  raw=(root/'benchmarks'/(g+'.ndjson')).read_bytes().replace(b'\r\n',b'\n')
  need(sha(raw)==table_hashes[g],'Changed benchmark '+g)
  add('Programs/benchmarks/'+g+'.xz',lzma.compress(raw,preset=6))
 for name in ('react','react-dom','scheduler','lucide-react'):
  add('Programs/LICENSES/'+name+'.txt',(root/'node_modules'/name/'LICENSE').read_bytes())
 adapters={n:assemble(a.assembler,n,0,{}) for n in ('multi','tyrepanel','tyrerouter','panel','router','compact','worker','road','paint')}
 pins=(root/'studio/pins.py').read_text()
 need(sha(json.dumps(adapters,sort_keys=True).encode()) in pins,'Unexpected assembler output')
 add('Programs/studio/events.json',dump(adapters))
 installer=build_player(a.assembler,a.csc,adapters)
 need(installer[:2]==b'MZ','Player compiler output')
 files['GT99LAB Player.exe']=installer
 add('Documentation/PLAYER.txt',(root/'docs/PLAYER.txt').read_bytes())
 version=json.loads((root/'package.json').read_bytes())['version']
 info=dict(product='GT99LAB',version=version,game='0.9.3',platform='win64',eventStudio='Stage 2 fitted grids',measurements=155291,models=1862,rm=518,fixed=880,workshop='NSX copy-only test',vehicleSchema='gt99-plus-vehicle/2',python='Bundled CPython 3.14.4 embedded amd64',pythonURL=PY_URL,pythonSHA256=PY_SHA,originalSHA256='21b71d34a7c3946bec9318a795dd2dc41867dbc88dd95f6ed786e3b9b989a599')
 info['player']=dict(format='gt99-pack/1 + playback/1',mode='Automatic at game startup',sha256=sha(installer),executable='GT99LAB Player.exe',requires='Windows .NET Framework 4.8 x64')
 info['dependencies']=json.loads((root/'package.json').read_bytes())['devDependencies']
 add('Documentation/BUILD.json',dump(info))
 for launcher in ('1 - Setup GT99LAB.cmd','GT99LAB Event Studio.cmd','GT99LAB Hybrid Workshop.cmd'):
  f=root/'launchers'/launcher
  add(f.name,f.read_text('utf8').replace('\n','\r\n').encode())
 add('README.md',(root/'README.md').read_bytes())
 for f in (root/'docs').iterdir():
  if f.name in ('BUILD.md','REVIEW.md','NOTICES.txt','MIGRATION.md','START HERE.txt'):
   add(('' if f.name=='START HERE.txt' else 'Documentation/')+f.name,f.read_bytes())
 for module in (
  'adaptive.py inventory.py evaluator.py bench.py body_builder.py compatibility.py compounds.py contract.py draft.py engine.py events_native.py expansion.py garage_runner.py grid_native.py main.py materialize.py measured.py observed.py pins.py portable.py player_export.py runner.py seed.py server.py settings.py vehicle.py workshop.py workshop_catalogue.py '
  'labels.json example.json worker.txt order.txt fixture.tsv'
 ).split():
  f=root/'studio'/module
  add('Programs/studio/'+f.name,f.read_bytes().replace(b'\r\n',b'\n'))
 spec=build(a.assembler)
 need(sha(spec).encode() in files['Programs/studio/garage_runner.py'],'Adapter differs from pinned definition')
 add('Programs/studio/bridge.json',spec)
 with tempfile.TemporaryDirectory() as d:
  subprocess.run(['node',root/'tools/ui.cjs',d],cwd=root,check=True)
  for f in Path(d).rglob('*'):
   if f.is_file():add('Programs/'+f.relative_to(d).as_posix(),f.read_bytes())
 def role(k):
  if k=='GT99LAB Player.exe':return 'GT99LAB Player and original adapter definitions','Documentation/PLAYER.txt'
  if k.startswith('Programs/python/'):return 'Official CPython Windows 3.14.4 embedded x64','Programs/python/LICENSE.txt and Documentation/NOTICES.txt'
  if k.startswith('Programs/benchmarks/'):return 'Project measured outcomes and configuration IDs','Documentation/NOTICES.txt'
  if k.startswith('Programs/LICENSES/'):return 'Upstream licence',k
  if k.startswith('Programs/dist/'):return 'Event Studio UI','Project + Programs/LICENSES/'
  if k.endswith(('bridge.json','events.json')):return 'GT99LAB MASM modules','Project'
  if k.endswith('observed.py'):return 'Project test readings','Project numerical observations'
  return 'GT99LAB source, metadata or documentation','Project'
 add('Documentation/MANIFEST.json',dump([dict(path=k,bytes=len(b),sha256=sha(b),role=role(k)[0],notice=role(k)[1]) for k,b in sorted(files.items())]))
 add('Documentation/SHA256SUMS.txt',''.join(sha(b)+'  '+k+'\n' for k,b in sorted(files.items())).encode())
 need(len([k for k in files if '/' not in k])==6,'Root layout')
 a.out.mkdir(parents=True,exist_ok=True)
 def emit(name,items):
  dest=a.out/(name+'-'+version+'-win64.zip')
  with zipfile.ZipFile(dest.with_suffix('.tmp'),'w') as z:
   for k,b in sorted(items.items()):z.writestr(zipfile.ZipInfo(name+'/'+k),b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
  os.replace(dest.with_suffix('.tmp'),dest)
  h=sha(dest.read_bytes())
  dest.with_suffix('.zip.sha256').write_text(h+'  '+dest.name+'\n','ascii')
  print(dest,len(items),dest.stat().st_size,sum(map(len,items.values())),h)
 emit('GT99LAB',files)
 light={'GT99LAB Player.exe':installer,'START HERE.txt':files['Documentation/PLAYER.txt']}
 light['SHA256SUMS.txt']=''.join(sha(b)+'  '+k+'\n' for k,b in sorted(light.items())).encode()
 emit('GT99LAB-Player',light)
if __name__=='__main__':
 cli=argparse.ArgumentParser()
 cli.add_argument('--python-zip',type=Path,default=root/'build/python-3.14.4-embed-amd64.zip')
 cli.add_argument('--out',type=Path,required=True)
 cli.add_argument('--assembler',default='ml64.exe')
 cli.add_argument('--csc',default='csc.exe')
 package(cli.parse_args())


