"""Closed NSX calibration set. Vehicle descriptions never contain setup bytes or owner IDs."""
import json,struct,zlib,re,os,uuid,base64,subprocess
import portable as p, draft
from portable import insist as need,sha
from draft import NSX,CAST,PEU,cars
catalogue={x['car_id']:x for x in map(json.loads,(p.RT/'data/cars.jsonl').read_bytes().splitlines())}
from functools import lru_cache
SCHEMA='gt99-plus-vehicle/2'
CASES={'road':'90313863673a1252e45055dba90ad3d23e43a3ad3829b79bcd1656cd16003a49',
'motor':'7e664892fea802949628e476942b3fb485dff814682d5223d1efae829af9976e',
'boxsame':'b780246b014fd33d062eba18aa84bf57d53b865a1ca22894860caaf5190d315e',
'boxcross':'08913672aab5738732b802a23abb48345d086c7d58a90818e6b560a88695a142',
'end2':'656cd3966cf3f34a2289b343ca3145f5ae9a7e3e04a1ed54fc55f2b3126e57e2'}
def ident(k):
 c=cars[k]
 return {**draft.ref(k),'game':c['game'],'edition':catalogue[k]['edition']}
def calculate(r,verify=True):
 need(isinstance(r,dict) and r.get('schema')==SCHEMA,'Import a GT99LAB vehicle v2 or validated RC1 draft.')
 legacy=dict(r,schema='gt99-plus-draft/1')
 plan,case=draft.compile_plan(legacy,False,legacy=False)
 model=r['recipient']['id']
 data={};req={model}
 for slot,k in plan['resolved'].items():
  role='recipient stock' if k==model else 'proposal only'
  if slot=='engine' and model==NSX:
   if k==CAST:role='native GT2 engine row'
   if k==PEU:role='GT99LAB runtime curve on GT2 Castrol row'
  if slot=='gearbox' and model==NSX:
   if k==PEU:role='numeric transplant on GT2 host'
   if k==CAST:role='native GT2 row + calibration'
   if r['calibration'] is not None:role+=' / edited ratios'
  if slot=='tyres' and r['widthsMm'] is not None:
   role='GT99LAB runtime width' if plan['runtimeWidthsMm'] else 'recipient width setting'
  if r['components'][slot] not in ('stock','keep') and slot not in ('engine','gearbox'):role='proposal only'
  req.add(k)
  data[slot]=dict(origin=ident(k),operation=role,crossGame=cars[k]['game']!=cars[model]['game'],selection=r['components'][slot] if isinstance(r['components'][slot],str) else 'donor')
 if plan['gearboxHostRow']==630 or plan['nativeEngineRow']==177:req.add(CAST)
 if 'gt2' not in p.GAMES:plan['blocked'].append('The GT2 recipient and its verified local content are required.')
 if not case and not plan['blocked']:plan['blocked'].append('Unknown combination.')
 runtime=bool(plan['runtimeCurve'] or plan['runtimeWidthsMm'])
 plan['provenance']=dict(recipient=ident(model),components=data,crossGame=any(v['crossGame'] for v in data.values()),
   requiredContent=[ident(k) for k in sorted(req)],requiresPlus=runtime,host=ident(CAST) if CAST in req and model==NSX and (plan['gearboxHostRow']==630 or plan['nativeEngineRow']==177) else None,
   policy='All sources must be installed for GT99LAB. Numeric gearing is stored in the GT2 setup. Missing-source operation is unverified.')
 if verify:need(draft.same(plan,r['plan']),'Recipe plan or provenance changed. Rebuild the recipe in Workshop.')
 return plan,case
def upgrade(r):
 if isinstance(r,dict) and r.get('schema')=='gt99-plus-draft/1':
  draft.compile_plan(r)
  r=dict(r,schema=SCHEMA)
  r['plan']=calculate(r,False)[0]
 calculate(r)
 return r
def check_sources(plan):
 p.assert_current()
 for entry in plan['provenance']['requiredContent']:
  c=catalogue[entry['id']]
  f=p.reference(c['file'])
  need(f.resolve()==f and p.hashfile(f)==entry['sha256'],'Required vehicle changed: '+entry['id'])
@lru_cache(maxsize=5)
def setup(case):
 need(case in CASES,'Unsupported setup')
 # NSX control reconstructed from measured part indices and adjustment fields.
 need(cars.get(NSX,{}).get('native'),'Stock NSX calibration unavailable on this installation')
 n=cars[NSX]['native']
 t=bytearray(132)
 def word(i,x):struct.pack_into('<H',t,2*i,x)
 for i,x in {0:256,2:425,5:228,6:228,7:228,9:819,10:976,11:1724,12:1724,14:381,22:816,28:6,39:65535,40:3084,55:1792,56:7680,57:3840,58:257,59:10021,60:2816,61:192}.items():word(i,x)
 t[82:84]=bytes(n['aero'])
 t[92:94]=bytes(n['ride'])
 t[94:96]=bytes([128,128])
 t[96:98]=bytes(n['spring'])
 t[98:100]=bytes([75,75])
 t[100:110]=bytes([1])*10
 if case in ('motor','end2'):struct.pack_into('<H',t,12,177)
 donor={'boxsame':CAST,'boxcross':PEU,'end2':PEU}.get(case,NSX)
 gears=cars[donor]['native']
 host=818 if donor==NSX else 630
 ratios=gears['reverse_and_seven_raw']+[gears['final_raw']]
 need(draft.gears(host,ratios)==gears['count'],'Gear count')
 struct.pack_into('<H',t,16,host)
 struct.pack_into('<9H',t,60,*ratios)
 need(sha(t)==CASES[case],'Unknown setup calibration')
 return bytes(t)
def entry(case):
 return struct.pack('<H',len(NSX))+NSX.encode()+bytes([0,0,23])+bytes(12)+setup(case)+bytes(14)+bytes([3])
def pack(version,chunks):
 b=b''.join(k+struct.pack('<I',len(v))+v for k,v in chunks.items())
 return b'GTLS'+struct.pack('<II',version,zlib.crc32(b))+b
def u(b,i=0):return struct.unpack_from('<I',b,i)[0]
def string(b,i):
 need(i+2<=len(b),'Missing GTLS string')
 n=struct.unpack_from('<H',b,i)[0]
 need(0<n<=128 and i+2+n<=len(b),'Bad GTLS string')
 return b[i+2:i+2+n].decode('utf8'),i+2+n
@lru_cache(maxsize=1)
def licence_ids():
 f=p.RT/'fresh.gtls'
 need('gt2' in p.GAMES and p.hashfile(f)==p.read(p.RT/'proof.json')['files']['fresh.gtls'],'Verified GT2 source required')
 b=f.read_bytes()
 # Only the locally generated, hash-checked template defines allowed IDs.
 i=12
 while i+8<=len(b):
  n=u(b,i+4)
  if b[i:i+4]==b'LICN':
   data=b[i+8:i+8+n];ids=set();j=4
   for _ in range(u(data)):
    key,j=string(data,j)
    ids.add(key);j+=10
   need(j==len(data) and len(ids)==u(data),'Malformed licence reference')
   return ids
  i+=8+n
 raise ValueError('Missing licence reference')
def parse(s):
 need(12<=len(s)<=2_000_000 and s[:4]==b'GTLS','Expected one GTLS save')
 v=u(s,4)
 need(v in (13,17),'Unsupported GTLS version '+str(v))
 need(u(s,8)==zlib.crc32(s[12:]),'GTLS checksum mismatch')
 i=12;chunks={}
 while i<len(s):
  need(i+8<=len(s),'Short chunk header')
  k=s[i:i+4];n=u(s,i+4);i+=8
  need(k not in chunks and i+n<=len(s),'Truncated or duplicate GTLS chunk')
  chunks[k]=s[i:i+n];i+=n
 required={b'GARG',b'PROG',b'LICN',b'NAME'}
 need(set(chunks)==(required if v==13 else required|{b'PART'}),'Unexpected save sections. Export the draft instead.')
 need(len(chunks[b'PROG'])==12 and string(chunks[b'NAME'],0)[1]==len(chunks[b'NAME']),'Unknown profile fields')
 lic=chunks[b'LICN'];j=4;seen=set()
 need(len(lic)>=4 and u(lic)<=188,'Unrecognized licence list')
 for _ in range(u(lic)):
  k,j=string(lic,j)
  need(k in licence_ids() and k not in seen and j+10<=len(lic),'Missing licence source or unknown format')
  seen.add(k);j+=10
 need(j==len(lic),'Licence tail')
 g=chunks[b'GARG']
 need(len(g)>=8,'Garage header')
 count=u(g);sel=u(g,4)
 need(0<count<=100 and (sel<count or sel==0xffffffff),'Unsupported garage size or selection')
 rows=[];j=8
 for num in range(count):
  start=j;key,j=string(g,j)
  need(key in cars and j+3<=len(g),'Missing garage content or bad record: '+key)
  flag=g[j+2]
  need(flag in (19,23,27),'Unknown ownership flags at car '+str(num+1))
  j+={19:30,23:162,27:38}[flag]
  need(j<=len(g) and g[j-1]==(2 if flag==27 else 3),'Unknown record ending at car '+str(num+1))
  if flag==23:
   need(cars.get(NSX,{}).get('native'),'Unknown installed NSX calibration')
   need(key==NSX and (sha(g[j-147:j-15]) in CASES.values()),'Unknown tuned record at car '+str(num+1))
  if flag==27:need(key==NSX and v==13,'Unsupported purchase record')
  rows.append(g[start:j])
 need(j==len(g),'Unrecognized garage extension')
 part=chunks.get(b'PART',b'')
 if v==17:need(part==bytes(8),'Unsupported parts inventory')
 need(pack(v,chunks)==s,'GTLS round-trip failed')
 return v,chunks,rows,sel
def demo():
 f=p.RT/'fresh.gtls'
 need('gt2' in p.GAMES and p.hashfile(f)==p.read(p.RT/'proof.json')['files']['fresh.gtls'],'GT2 source required')
 v,chunks,_,_=parse(f.read_bytes())
 chunks[b'GARG']=struct.pack('<II',2,0)+entry('road')*2
 return pack(v,chunks)
def append(s,r):
 plan,case=calculate(r)
 need(not plan['blocked'],'Unsupported recipe. Save a draft instead.')
 v,chunks,rows,sel=parse(s)
 need(len(rows)<100,'Workshop copy limit reached')
 car=entry(case)
 target=chunks.copy()
 target[b'GARG']=struct.pack('<I',len(rows)+1)+chunks[b'GARG'][4:]+car
 out=pack(v,target)
 a,b,rr,cur=parse(out)
 need(rr==rows+[car] and cur==sel and v==a and all(k==b'GARG' or chunks[k]==b[k] for k in b),'Append verification failed')
 return out
def for_test(s):
 v,c,rows,_=parse(s)
 g=c[b'GARG'];c[b'GARG']=g[:4]+struct.pack('<I',len(rows)-1)+g[8:]
 return pack(v,c)
def protected(folder):
 need(folder.resolve()==folder and folder.is_relative_to(p.APP/'WorkshopData'),'Unexpected output location')
 return folder
base=protected(p.APP/'WorkshopData/Copies')
base.mkdir(exist_ok=True)
def fresh():return uuid.uuid4().hex
def canonical(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode()
def receipt_key(s,r):
 # One per source snapshot and actual build, independent of cosmetic edits.
 plan,case=calculate(r)
 return sha(canonical([p.KEY,sha(s),case,plan['runtimeCurve'],plan['runtimeWidthsMm']]))
def folder(key):
 need(isinstance(key,str) and re.fullmatch('[a-f0-9]{64}',key),'Receipt ID')
 return protected(base/key)
def read_copy(key):
 d=folder(key)
 def get(k):
  f=protected(d/k)
  need(f.is_file() and f.stat().st_nlink==1 and f.stat().st_size<=2_000_000,'Missing or linked receipt file')
  return f.read_bytes()
 r=json.loads(get('vehicle.json'));m=json.loads(get('ownership.json'))
 src=get('backup/original.gtls');out=get('vehicle/garage.gtls')
 need(sha(canonical([m,r]))==get('complete.sha256').decode(),'Modified receipt')
 need(m['receipt']==receipt_key(src,r)==key and m['source']==sha(src) and m['result']==sha(out) and m['content']==p.KEY,'Snapshot or source set mismatch')
 need(append(src,r)==out and m['target']==m['ids'][-1] and len(m['ids'])==len(parse(out)[2]),'Ownership mismatch')
 ids=m['ids']+[m['profile']]
 need(len(set(ids))==len(ids) and all(uuid.UUID(hex=x).version==4 for x in ids),'Duplicate profile identities')
 return m,r,out
def closed():
 for image in ('game.exe','career.exe'):
  result=subprocess.run([os.path.join(os.environ['SystemRoot'],'System32','tasklist.exe'),'/FI','IMAGENAME eq '+image,'/FO','CSV','/NH'],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=10)
  need(result.returncode==0 and not result.stderr and image.encode() not in result.stdout.lower(),'Close GT99 and other playtests before creating the copy.')
def inspect(obj,commit=False):
 r=obj['recipe']
 plan,case=calculate(r)
 need(not plan['blocked'],'Draft only. Unsupported configuration.')
 check_sources(plan)
 src=demo() if obj['source']=='demo' else base64.b64decode(obj['source'],validate=True)
 out=append(src,r)
 v,c,rows,sel=parse(src)
 key=receipt_key(src,r)
 dest=folder(key)
 dup=rows.count(entry(case))
 exists=dest.exists()
 if commit and not exists:
  need(obj['confirm']==key and obj.get('closed') is True and (not dup or obj.get('allowDuplicate') is True),'Preview and confirm this exact copy first.')
  closed()
  for f in base.glob('*/ownership.json'):
   if re.fullmatch('[0-9a-f]{64}',f.parent.name) and protected(f).is_file():
    need(json.loads(f.read_bytes())['result']!=sha(src),'This is an existing managed output. Reopen its receipt or use the original backup.')
  ids=[fresh() for _ in range(len(rows)+1)]
  m=dict(schema='gt99-plus-copy/1',receipt=key,source=sha(src),result=sha(out),profile=fresh(),ids=ids,target=ids[-1],content=p.KEY)
  stage=protected(base/('.stage-'+fresh()));stage.mkdir()
  for name,data in [('backup/original.gtls',src),('vehicle/garage.gtls',out),('vehicle.json',canonical(r)),('ownership.json',canonical(m)),('complete.sha256',sha(canonical([m,r])).encode())]:
   f=stage/name;f.parent.mkdir(exist_ok=True)
   with f.open('xb') as h:h.write(data);h.flush();os.fsync(h.fileno())
   need(f.read_bytes()==data,'Staging verification failed')
  os.rename(stage,dest)
 result=dict(key=key,version=v,count=len(rows),selected=sel+1 if sel<len(rows) else None,credits=format(struct.unpack_from('<Q',c[b'PROG'],4)[0],','),day=u(c[b'PROG']),duplicates=dup,existing=exists,sourceHash=sha(src),managed=plan['provenance']['requiresPlus'])
 if exists or commit:
  meta,stored,_=read_copy(key)
  result.update(target=meta['target'],profile=meta['profile'],path=str(dest),savedName=stored['name'])
 return result

