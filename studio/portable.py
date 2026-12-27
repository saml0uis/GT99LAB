"""GT99LAB Event Studio beta. The selected game is always a read-only source."""
from pathlib import Path
import hashlib,struct,sys,json,os,msvcrt,re,shutil,time,contextlib
APP=Path(__file__).resolve().parent.parent
USER=APP/'StudioData'
GEN=APP/'Generated'
LOCATION=USER/'game.json'
def insist(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def hashfile(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,b):
 p.parent.mkdir(parents=True,exist_ok=True)
 tmp=p.with_name(p.name+'.part')
 insist(not tmp.exists() or tmp.stat().st_nlink==1,'Linked staging file')
 insist(not tmp.is_symlink() and not tmp.is_junction(),'Invalid staging link')
 with tmp.open('wb')as f:f.write(b)
 os.replace(tmp,p)
def put(p,obj):write(p,json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode())
from pins import SOURCES,IMAGES,MODULE_HASH
from events_native import ORIGINAL
def original(game):
 exe=game/'game.exe'
 insist(exe.is_file() and exe.resolve()==exe,'Missing or linked game.exe')
 h=hashfile(exe)
 if h==ORIGINAL:return exe
 home=game/'EVENTS'/'GT99LAB'
 record=home/(h+'.installed')
 stock=home/'game.093.original'
 insist(home.resolve()==home and record.resolve()==record and record.is_file() and
        record.stat().st_size<1000000 and record.read_bytes().startswith(('GT99LAB/1 '+h+'\n').encode()) and
        stock.resolve()==stock and stock.is_file() and hashfile(stock)==ORIGINAL,
        'Unsupported game.exe. Use original Windows 0.9.3 or Restore in the matching GT99LAB Player.')
 return stock
def check_source(source,expected=None):
 game=Path(source).expanduser().resolve()
 if game.is_file():game=game.parent
 insist(not APP.is_relative_to(game) and not game.is_relative_to(APP),'Keep Studio outside the game folder.')
 exe=original(game)
 digest=hashfile(exe)
 insist(digest==ORIGINAL and exe.stat().st_size==57074688,'Unsupported game.exe. Original Windows 0.9.3 required.')
 pid='093-win64-21b71d34'
 insist(not expected or expected==pid,'Different source')
 return game,APP/'studio',dict(id=pid,sha256=ORIGINAL,table=[47251168,48474,'a1eeb57a07e10f9d45ce37ed51e3d6f63bc7a46d2f7aa4263ff6090d63dac2d4'],recipeVersion='e7888141241522b34e5bec66902f9d39c8e092e83d55aa66d462416615f5b467',expansionVersion='51e8ee0bea4efba621135bbc1ad00cd663d72d6010eded0d3a55eb504b38e2c9')
def mounted():
 insist(LOCATION.exists(),'Run GT99LAB Event Studio.cmd for setup.')
 loc=read(LOCATION)
 return check_source(loc['game'],loc['id'])
def assert_current():
 game,pf,pr=mounted()
 insist(pr['id']==ACTIVE and game==GAME and hashfile(pf/'pins.py')==PROFILE_HASH,'Profile or game changed. Restart Studio.')
 # All gameplay uses the private asset snapshot. Detect title updates even if the EXE stayed the same.
 insist(read(LOCATION).get('key')==KEY and read(RT/'ready.json').get('key')==KEY,'Installed sources changed. Restart GT99LAB.')
 for key,(size,h) in ASSETS.items():
  if key.endswith(('.ovi','/catalog.ovf','/classic.ovf')):insist(hashfile(game/'content'/key)==h,'Source index or physics changed')
def activate(game,pf,pr):
 global GAME,ACTIVE,RT,PROFILE_HASH
 GAME=game;ACTIVE=pr['id'];RT=GEN/ACTIVE;PROFILE_HASH=hashfile(pf/'pins.py')
def path(root,key):
 p=root/key
 insist(p.resolve().is_relative_to(root.resolve()) and not p.is_symlink() and not p.is_junction(),'Unexpected linked path '+str(p))
 return p
def patch(raw,pr,name,paints=()):
 from events_native import event_image
 modules=read(APP/'studio/events.json')
 insist(sha(json.dumps(modules,sort_keys=True).encode())==MODULE_HASH,'Changed event adapters')
 data=event_image(raw,modules,name=='grid-worker.exe',paints)
 expected=pr['images'][name]
 insist(len(data)==expected['bytes'] and sha(data)==expected['sha256'],'Event adapter output mismatch')
 return data
@contextlib.contextmanager
def exclusive():
 GEN.mkdir(exist_ok=True)
 with (GEN/'setup.lock').open('a+b') as f:
  # Setup and both editors share one cache. A busy file lock is normal
  # while the first native session is copying the verified game volumes.
  since=next_message=time.monotonic()
  while True:
   try:
    f.seek(0)
    msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
    break
   except PermissionError:
    now=time.monotonic()
    insist(now-since<300,'GT99LAB cache still busy. Wait for the other setup or content copy to finish and retry.')
    if now>=next_message:
     note('Waiting for GT99LAB setup or native content copy...')
     next_message=now+10
    time.sleep(0.4)
  yield
# Source files are opened read-only by Python. Only a verified private snapshot
# reaches the native game or evaluator.
import concurrent.futures,itertools
start=time.monotonic()
def elapsed():return f'{time.monotonic()-start:5.1f}s'
def note(s):print('  '+elapsed()+'  '+s,flush=True)
def banner(title):
 print(r"""
  // ====  =====  9999  9999       GT99LAB
 //  G  =    T    9__9  9__9    =================
/    ====    T       9     9    0.1.0-rc.9  /  x64
 """,flush=True)
 note(title)
def bar(stage,n,total,detail=''):
 if total<=0:return
 pct=n*100//total
 msg=f'{elapsed()}  {stage:<14} [{"#"*(pct//5):.<20}] {pct:3}%  {detail}'
 if sys.stdout.isatty():
  print('\r  '+msg.ljust(76),end='\n' if n==total else '',flush=True)
 else:print('  '+msg,flush=True)
def human(n):return f'{n/2**20:,.1f} MiB'
def space(cost,stage):
 free=shutil.disk_usage(APP).free
 note(f'{stage} | {human(cost)} budget / {human(free)} free')
 insist(free>=cost,f'Not enough space for {stage}. Free at least {human(cost-free)} more on this volume.')
def active(k):return k.split('/',1)[0] in ('game',*GAMES)
def reference(k):
 if k.startswith('content/'):
  insist(k[8:] in ASSETS,'Unverified source '+k)
  return GAME/k
 return RT/k
def matching_profile(title,volumes):
 digest=sha(json.dumps(volumes,sort_keys=True).encode())
 for label,expected in SOURCES[title].items():
  if digest==expected:return label,digest
 insist(title!='game','Unsupported shared game resources. Restore the verified Windows 0.9.3 base.')
 return 'local inventory',digest
def detect(game,pf,pr):
 global ASSETS,GAMES,KEY,CONTENT_HASHES,ADAPTIVE
 ADAPTIVE=set()
 CONTENT_HASHES={}
 raw={}
 cache=GEN/'volumes.json'
 prior=read(cache) if cache.exists() else {}
 if prior.get('game')!=str(game):prior={}
 memo={}
 folder=game/'content'
 insist(folder.resolve()==folder and folder.is_dir(),'Missing or linked content root.')
 present=[]
 for g in ['game','gt1','gt2','gt3','gt4']:
  d=folder/g
  insist(not d.is_symlink() and not d.is_junction(),'Linked source '+g)
  if g!='game' and (not d.exists() or d.is_dir() and not any(d.iterdir())):
   note(g.upper()+'  -- absent / skipped')
   continue
  insist(d.is_dir(),'Missing content/'+g)
  if g!='game':present.append(g)
  local={}
  for f in d.rglob('*'):
   if f.suffix not in ('.ovi','.ovf') or '~' in f.name:continue
   insist(f.resolve()==f and f.is_file(),'Linked volume')
   key=f.relative_to(folder).as_posix()
   st=f.stat();meta=[st.st_size,st.st_mtime_ns]
   prev=prior.get('files',{}).get(key)
   h=prev[2] if prev and prev[:2]==meta else hashfile(f)
   memo[key]=meta+[h]
   local[key]=[meta[0],h]
   if len(local)%300==0:note(g.upper()+'  '+str(len(local))+' volumes checked')
  label,CONTENT_HASHES[g]=matching_profile(g,local)
  if g!='game':
   from inventory import validate_index
   validate_index(folder,g,local)
   if label=='local inventory':ADAPTIVE.add(g)
  note(f'{g.upper()}  {len(local)} checked | {label}')
  raw.update(local)
 put(cache,dict(game=str(game),files=memo))
 insist(present,'No supported installed games found.')
 GAMES=tuple(present)
 ASSETS={k:v for k,v in raw.items() if active(k)}
 KEY='-'.join(GAMES)+'-'+sha(json.dumps(ASSETS,sort_keys=True).encode())[:12]
def scan(base,keys):
 # One directory listing per relevant directory, regardless of the number of cars.
 table={}
 for directory in sorted({k.rsplit('/',1)[0] for k in keys}):
  d=base/directory
  insist(d.resolve()==d,'Linked path '+directory)
  if not d.exists():continue
  with os.scandir(d) as entries:
   for item in entries:
    key=directory+'/'+item.name
    if key not in keys:
     if directory.endswith(('/cars','/courses')) and item.name.endswith('.ovf') and '~' not in item.name:
      raise ValueError('Unexpected content in supported catalogue: '+key)
     continue
    insist(not item.is_symlink() and not item.is_junction() and item.is_file(),'Unexpected link '+key)
    st=item.stat()
    table[key]=[st.st_size,st.st_mtime_ns]
 return table
def verify_assets(game):
 states=scan(game/'content',ASSETS)
 insist(len(states)==len(ASSETS),'Source content changed')
class InvalidImport(RuntimeError):pass
def check_import(log):
 if log.exists():
  with log.open('rb') as f:
   f.seek(max(0,log.stat().st_size-32768));last=f.read()
  if b'TOC check failed' in last or re.search(rb'OVol root [^\n]*[(]skipped[)]',last):
   raise InvalidImport('GT99 rejected an installed volume during native validation. Repair the import in GT99. No results from this worker were accepted.')
def native_content(*,preparing=False):
 insist('gt2' in GAMES,'This installation supports authoring only. Native tests require GT2.')
 if not preparing:
  assert_current()
  insist(read(RT/'inventory.json')['nativeAllowed'],'GT2 shared physics tables are unsupported. Native use blocked.')
 with (contextlib.nullcontext() if preparing else exclusive()):
  note('Preparing isolated native resources')
  dest=path(GEN,'Native-'+KEY)
  insist(dest.resolve()==dest,'Linked native folder')
  dest.mkdir(exist_ok=True)
  stamp=GEN/('native-'+KEY+'.json')
  seen=read(stamp) if stamp.exists() else {}
  states=scan(dest,ASSETS)
  todo=[k for k,(n,h) in ASSETS.items() if states.get(k,[0])[0]!=n or seen.get(k)!=[h,states[k][1]]]
  total=sum(ASSETS[k][0] for k in todo)
  space(total+70*2**20,'Native + test')
  if todo:
   mark=-1;count=0
   for i,k in enumerate(todo):
    n,h=ASSETS[k]
    v=path(dest,k)
    v.parent.mkdir(parents=True,exist_ok=True)
    tmp=path(dest,k+'.partial')
    digest=hashlib.sha256()
    if tmp.exists():
     insist(tmp.is_file() and tmp.stat().st_nlink==1,'Linked temporary file')
     tmp.unlink()
    with (GAME/'content'/k).open('rb') as f,tmp.open('xb') as g:
     while chunk:=f.read(4*1024**2):
      digest.update(chunk);g.write(chunk);count+=len(chunk)
      if count*20//total!=mark:
       mark=count*20//total
       bar('Private copy',count,total,human(count))
    insist(digest.hexdigest()==h,'Changed source '+k)
    os.replace(tmp,v)
    seen[k]=[h,v.stat().st_mtime_ns]
    if i%250==0 or n>50_000_000:put(stamp,seen)
   put(stamp,seen)
  note(f'Native ready | {len(todo):,} copied | {len(ASSETS)-len(todo):,} reused')
  return dest
def setup(source,only=False):
 note('Verifying Windows executable and compatibility profile')
 game,pf,pr=check_source(source)
 activate(game,pf,pr)
 insist(not GEN.is_symlink() and not GEN.is_junction() and not USER.is_symlink() and not USER.is_junction(),'Do not link GT99LAB data folders.')
 with exclusive():
  detect(game,pf,pr)
  verify_assets(game)
  variant='both' if {'gt1','gt2'}<=set(GAMES) else next((g for g in ('gt1','gt2') if g in GAMES),'neither')
  pr['images']={k:dict(sha256=IMAGES[v][0],bytes=IMAGES[v][1]) for k,v in [('slot-template.exe',variant),('grid-worker.exe','worker')]}
  pr['anchors']={k:v[1] for k,v in ASSETS.items() if k.endswith('/catalog.ovf')}
  target=path(GEN,ACTIVE);target.mkdir(exist_ok=True)
  stamp=RT/'ready.json'
  version=sha((KEY+PROFILE_HASH+''.join(hashfile(k) for k in sorted((APP/'studio').glob('*')) if k.is_file())).encode())
  state=read(stamp) if stamp.is_file() else {}
  pins=state.get('files',{})
  ok=state.get('version')==version and all(k in pins for k in ['workshop.js.gz','coverage.json','data/cars.jsonl','proof.json']) and all(pins.get(k)==v['sha256'] for k,v in pr['images'].items())
  if ok and '--retry-measurements' in sys.argv:ok=False
  if ok:
   for i,(k,h) in enumerate(pins.items(),1):
    f=path(RT,k)
    if not f.is_file() or hashfile(f)!=h:ok=False;break
    if i==len(pins) or i%5==0:bar('Cache files',i,len(pins),f'{i}/{len(pins)}')
  if not ok:
   space(sum(i['bytes'] for i in pr['images'].values())+40*2**20,'Setup + staging')
   raw=original(game).read_bytes()
   path(USER,'data').mkdir(exist_ok=True,parents=True)
   import materialize,workshop_catalogue
   if stamp.exists():stamp.unlink()
   materialize.install(raw,pf,pr,RT)
   workshop_catalogue.generate(RT,pf)
   pins={p.relative_to(RT).as_posix():hashfile(p) for p in RT.rglob('*') if p.is_file() and p.name not in ('ready.json','launch.lock')}
   put(stamp,dict(version=version,key=KEY,files=pins))
  else:note('Reused verified fitted AI and Workshop catalogues. No simulations needed.')
  report=read(RT/'inventory.json')
  if not report['nativeAllowed']:note('Native play unavailable. See inventory.json for supported title and physics requirements.')
  if report['measured'] or report['cached']:
   note(f"Local fitted coverage | {report['builds']:,} builds | {report['measured']} measured models | {report['cached']} cached at indexing")
  if report['excluded'] or report['limited'] or report['missing']:
   note(f"Review {len(report['missing'])} missing models, {len(report['excluded'])} exclusions and {len(report['limited'])} limitations in {RT/'inventory.json'}")
  for d in ['data','playtests','backups','test-artifacts']:path(USER,d).mkdir(exist_ok=True,parents=True)
  path(APP,'WorkshopData/recipes').mkdir(exist_ok=True,parents=True)
  loc=dict(game=str(game),id=ACTIVE,key=KEY)
  if not LOCATION.exists() or read(LOCATION)!=loc:put(LOCATION,loc)
  note('Editing ready. Native content is prepared on demand.' if report['nativeAllowed'] else 'Authoring only.')


