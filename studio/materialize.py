from portable import *
from compression import zstd
import gzip,zlib,body_builder
def unpack(a,off):
 n,=struct.unpack_from('<Q',a,off+16)
 assert n<100000000
 block=struct.unpack_from('<I',a,off+8)[0]
 count=struct.unpack_from('<I',a,off+24)[0]
 data=bytearray()
 i=off+32+4*count
 for idx in range(count):
  size=struct.unpack_from('<I',a,off+32+4*idx)[0]
  length=min(block,n-len(data))
  out=zstd.decompress(a[i:i+size]);assert len(out)==length;data+=out;i+=size
 assert len(data)==n
 return bytes(data)

def records(p):
 a=p.read_bytes()
 n,o=struct.unpack_from('<IQ',a,12)
 for i in range(n):
  l=struct.unpack_from('<H',a,o)[0]; o+=2
  key=a[o:o+l].decode(); o+=l
  typ=a[o:o+4];off=struct.unpack_from('<Q',a,o+12)[0]
  assert a[off:off+4]==b'OVE2'
  if a[off+5]&1: yield key,typ,unpack(a,off)
  else: yield key,typ,a[off+32:off+32+struct.unpack_from('<Q',a,off+16)[0]]
  o+=76
class R:
 def __init__(self,data,pos=4):self.data=data;self.i=pos
 def get(self,f):
  a=struct.unpack_from('<'+f,self.data,self.i)[0];self.i+=struct.calcsize('<'+f);return a
 def s(self):
  n=self.get("I");assert n<4000,n
  self.i+=n
  return self.data[self.i-n:self.i].decode()
 def loc(self):
  n=self.get("I");assert n<=32,n
  return {self.s():self.s() for _ in range(n)}
 def opt(self,typ='d'):
  tag=self.get('B');assert tag in (0,1),(tag,self.i)
  if tag:return typ() if callable(typ) else self.get(typ)
 def header(self):
  return [self.s(),self.loc(),self.opt(self.loc),self.opt(self.loc),self.opt(self.s),self.opt('H'),self.opt('I')]
 def peek(self,n):return self.data[self.i:self.i+n]

def desc(r):return r.header()+[r.opt('B'),r.opt(r.s),r.opt(r.s),r.opt(r.s)]
def specs(key):
 d=Path('content',key[:3],key[:3])
 v=next(records(d/'cars'/(key+'.ovf')))[2]
 r=R(v);h=desc(r)
 return r,h

from collections import Counter
import csv
def makers_data():
 a=next(records(Path('content',GAMES[0],'meta/defs.ovf')))[2]
 assert all(next(records(p))[2]==a for p in [Path('content',g,'meta/defs.ovf') for g in GAMES])
 r=R(a);n=r.get('I');makers={}
 for i in range(n):
  id=r.s();name=r.loc();kind=r.get('B');parent=r.opt(r.s);country=r.opt(r.s)
  codes=[r.opt(r.s),r.opt('B'),r.opt(r.s),r.opt('B')]
  makers[id]=[name,country,parent,kind,codes]
 assert r.i==4+struct.unpack_from('<I',a)[0]
 return makers
def themes_data():
 a=EXE
 b=a[a.index(b'# The themes of GT2'):a.index(b'mixed fields: the themes file:')]
 return {key:[d.split() if d!='-' else [],h.split() if h!='-' else []] for row in b.decode().splitlines() if row.startswith('car\t') for _,key,d,h in [row.split('\t')]}
def cars():
 for p in sorted([Path('content',g,g,'catalog/catalog.ovf') for g in GAMES]):
  a=next(records(p))[2];r=R(a);n=r.get('I')
  folder=p.parent.parent/'cars'
  files={f.stem for f in folder.glob('*.ovf') if '~' not in f.stem}
  for z in range(n):
   h=desc(r);nums=[r.opt() for _ in range(5)]
   tail=[r.opt('B'),r.opt(r.s),r.opt('B')]
   key=h[0]
   if '~' in key:continue
   files.remove(key)
   yield h,nums,tail,folder/(key+'.ovf')
  assert not files and r.get('I')<500 and r.s().startswith(p.parts[1]+'-')
def label(names):
 return next((names[k] for k in ('en-US','en-GB','en') if names and k in names),next(iter(names.values()),None) if names else None)
def sha(b):return hashlib.sha256(b).hexdigest()
def colors(a,key):
 # Require a unique contiguous set of named paint entries and 1-based material IDs.
 out=[]
 for m in re.finditer(rb'(?=([\x02-\x40]\0\0\0[\x01-\x80]\0\0\0[^\x00-\x1f]))',a):
  i=m.start()
  def get():
   nonlocal i
   n=struct.unpack_from('<I',a,i)[0];i+=4;return n
  def string():
   nonlocal i
   n=get();assert n<=128
   s=a[i:i+n].decode();i+=n
   assert s.isprintable()
   return s
  try:
   n=get();rows=[]
   for j in range(n):
    label=string();code=string();mat=get()
    assert label.strip() and mat==j+1 and len(code)<=1
    if key.startswith('gt2'):assert len(code)==1 and 32<=ord(code)<=126
    rows.append([label,code,mat])
   assert get()==4
   if key.startswith('gt2'):assert len(set(x[1] for x in rows))==n
   out.append(rows)
  except (AssertionError,UnicodeError,struct.error):pass
 if len(out)==1:return out[0]
 return []

def extract(stats):
 makers=makers_data();themes=themes_data()
 membership={};rosters=[]
 for p in sorted([Path('content',g,g,'career.ovf') for g in GAMES]):
  for k,t,v in records(p):
   if t!=b'veVO': continue
   i=v.find(b'\x04\0\0\0cars\x04')
   if i<0:continue
   r=R(v,i+9)
   for j in range(r.get("I")):
    assert r.get('B')==3
    car=r.s()
    membership.setdefault(car,[]).append(k)
    rosters.append(dict(game=p.parts[1],event_id=k,position=j+1,car_id=car))
 pickup={}
 for k,t,v in (records(Path('content/gt4/gt4/career.ovf')) if 'gt4' in GAMES else []):
  if t==b'veVO' and '-pickup-' in k:
   i=v.find(b'\x04\0\0\0cars\x04')
   if i<0:continue
   r=R(v,i+9)
   for _ in range(r.get('I')):
    assert r.get('B')==3
    pickup.setdefault(r.s(),[]).append(k)
 rows=[];seen=set()
 for h,n,t,p in cars():
  key=h[0];game=key[:3];src=game+('-'+h[9] if h[9] else '')
  assert key not in seen;seen.add(key)
  k,typ,v=next(records(p));r=R(v);assert k==key and typ==b'acVO' and desc(r)==h
  dims=[r.opt() for _ in range(8)]
  assert [dims[6],dims[0]]==n[2:4]
  core=v[:4+struct.unpack_from('<I',v)[0]]
 
  def mm(x):return round(x*1000) if x!=None else None
  maker=makers.get(h[4],[None]*5)
  derived,hand=themes.get(key,(None,None))
  tags=(derived or [])+(hand or [])
  ps,kg,a=stats.get(key,(None,None,None))
  status='absent' if a==None else 'invalid' if a==2 else 'zero_power' if ps==0 else 'measured'
  if a==2:ps=kg=None
  tyres=[]
  if (len(rows)+1)%200==0:bar('Car records',len(rows)+1,sum('/cars/' in k for k in ASSETS),str(len(rows)+1))
  rows.append(dict(car_id=key,game=game,source=src,version='local',edition=h[9],same_code_as=t[1],related_id=h[8],edition_link_raw=h[10],
  name=label(h[1]),model=label(h[2]),variant=label(h[3]),names=h[1],models=h[2],variants=h[3],maker_id=h[4],maker=label(maker[0]),maker_country=maker[1],theme_country=next((s.split('=')[1] for s in tags if s.startswith('country=')),None),
  year=h[5],price_credits=h[6],source_class_code=h[7],source_flag_raw=t[2],drive={0:'FR',1:'FF',2:'4WD',3:'MR',4:'RR',None:None}[t[0]],drive_raw=t[0],
  rated_power_w=n[0],rated_ps=round(n[0]/735.49875,3) if n[0]!=None else None,torque_raw=n[1],mass_kg=n[2],length_mm=mm(dims[0]),width_mm=mm(dims[1]),height_mm=mm(dims[2]),wheelbase_mm=mm(dims[3]),front_track_mm=mm(dims[4]),rear_track_mm=mm(dims[5]),front_share_raw=dims[7],displacement_raw=n[4],displacement_cc=n[4] or None,
  rating_status=status,stock_ps=ps,stock_kg=kg,aspiration_code=a if a in (0,1) else None,aspiration={0:'non-turbo',1:'turbo'}.get(a),engine_layout=None,stock_tyre_class=None,tyre_field_count=core.count(b'\x05\0\0\0tires'),
  tyre_rows=tyres or None,native_car_lists=membership.get(key),derived_tags=derived,hand_tags=hand,theme_racecar='racecar' in tags if key in themes else None,theme_rally='rally' in tags if key in themes else None,
  body_hints=sorted(set(tags)&{'wagon','open','hothatch'}) or None,pickup_event_ids=pickup.get(key),body_style=None,
  file=p.as_posix(),sha256=sha(p.read_bytes())))
 return rows
def tracks():
 data=[]
 for p in sorted([Path('content',g,g,'catalog/catalog.ovf') for g in GAMES]):
  v=next(records(p))[2]
  for tr in sorted((p.parent.parent/'courses').glob('*.ovf')):
   if '~' in tr.stem:continue
   key=tr.stem; b=struct.pack('<I',len(key))+key.encode()
   ids=[m.end() for m in re.finditer(re.escape(b),v)]
   for pos in ids:
    try:
     r=R(v,pos);names=r.loc();length=r.opt()
     if names:break
    except Exception:continue
   else:names={};length=None
   data.append(dict(id=key,name=names.get('en-US') or names.get('en-GB') or names.get('en') or next(iter(names.values()),key),meters=round(length) if length and 0<length<200000 else None))
 assert len(data)==sum('/courses/' in k and k.endswith('.ovf') for k in ASSETS)
 return data

def fresh():
 licences={}
 for g in ('gt2','gt3','gt4'):
  if g not in GAMES:continue
  for k,t,q in records(Path('content')/g/g/'career.ovf'):
   if t!=b'veVO' or not re.fullmatch(r'(gt2-event-l(?:i[abcs]|j[ab])\d{2}|gt3-event-l(?:0[abrs]|i[ab])\d{4}|gt4-event-usl(?:0[abs]|i[ab])\d{4})',k):continue
   i=q.index(b'native_id')-8-(8 if g=='gt2' else 0)
   a,b=struct.unpack_from('<QQ',q,i-16)
   licences[k]=(a+b)//2 if g!='gt2' else sum(x//10000*60000+x%10000*10 for x in (a,b))//2
 assert 0<len(licences)<=188
 def string(s):return struct.pack('<H',len(s))+s.encode()
 chunks={
 b'GARG':struct.pack('<II',2,0)+b''.join(string(c)+b'\0\0\x13'+bytes(26)+b'\x03' for c in ['gt2-n280n','gt2-brmcn']),
 b'PROG':struct.pack('<IQ',1,100000),b'PART':bytes(8),
 b'LICN':struct.pack('<I',len(licences))+b''.join(string(k)+struct.pack('<HQ',2,tm) for k,tm in sorted(licences.items())),b'NAME':string('Debug')}
 body=b''.join(k+struct.pack('<I',len(v))+v for k,v in chunks.items())
 return b'GTLS'+struct.pack('<II',17,zlib.crc32(body))+body

def install(raw,pf,pr,rt):
 global EXE
 EXE=raw
 with contextlib.chdir(GAME):
  import bench
  plan=bench.instructions(APP,GAMES,note)
  cmd=plan['instructions']
  print('Reading local cars, courses and theme records...',flush=True)
  rows=extract({cid:c[6] for cid,c in cmd.items()})
  bar('Car records',len(rows),len(rows),str(len(rows)))
  cars={r['car_id']:r for r in rows}
  write(rt/'data/cars.jsonl',b''.join(json.dumps(r,ensure_ascii=False).encode()+b'\n' for r in rows))
  courses=tracks();put(rt/'data/tracks.json',courses)
  classes={cid:'factory' if r['source_class_code']==1 or cid in {'gt1-car-084','gt4-bltz0001','gt4-hks-0001','gt4-mrao0001','gt4-toyt0030'} else 'rally' if r['source_class_code']==2 else 'road' for cid,r in cars.items()if cid in cmd}
  def catalogue(name,obj):
   write(rt/name,(json.dumps(obj,sort_keys=True,ensure_ascii=False,indent=1)+'\n').encode())
  catalogue('rival-classes.json',classes)
  body_builder.BASE=rt
  catalogue('body-styles-v1.json',body_builder.build())
  print('Extracting stock league, building fresh career and custom menus...',flush=True)
  i,n,h=pr['table'];stock=raw[i:i+n];assert sha(stock)==h
  write(rt/'stock/league-events.tsv',stock)
  if 'gt2' in GAMES:write(rt/'fresh.gtls',fresh())
  layout=json.loads(next(v for k,t,v in records(Path('content/game/game.ovf')) if t==b'rsVO'))
  tiles=layout['pages'][1]['tiles']
  assert len(tiles)==6 and len(layout['pages'])==12
  for i,tile in enumerate(tiles):tile['rect']=[0,118*i,1400,110]
  tiles.append(dict(tiles[0],id='custom-events',name='Custom Events',rect=[0,708,1400,110],title=['Custom Events'],sub=['Sprints'],opens='Custom Events'))
  tiles[-1].pop('screen',None)
  layout['pages'].append(dict(name='Custom Events',parent='Leagues',ghost='CUSTOM',tiles=[dict(tiles[0],id='custom-sprints',name='Sprints',title=['Sprints'],sub=['Midnight'])]))
  put(rt/'custom.json',layout)
  work=rt/'grid-evaluator-private-input'
  for page in layout['pages']:
   for tile in page.get('tiles',[]):tile.pop('pictures',None)
  put(work/'menu.json',layout)
  write(work/'league-events.tsv',stock+(APP/'studio/fixture.tsv').read_bytes())
  write(work/'script.txt',(APP/'studio/worker.txt').read_bytes())
  cfg=b'physics = master\nleague-physics = own\nunits = km/h\ndifficulty = hard\ndebug-grid = standard\nmixed-fields = on\n'
  write(rt/'game.cfg',cfg);write(work/'game.cfg',cfg);(rt/'MODS').mkdir(exist_ok=True)
  def checksum(c):return cars[c]['sha256']
  put(rt/'tyre-cars.json',{k:dict(grades=g,hash=checksum(k))for k,g in plan['compounds'].items() if k in cars})
  note('Reading local paint choices')
  put(rt/'paints.json',{k:dict(options=colors(next(records(Path(cars[k]['file'])))[2],k),hash=checksum(k))for k in plan['paintTargets'] if k in cars})
  paints=read(rt/'paints.json')
  pairs=[]
  for cid in plan['paintOrder']:
   body=cmd[cid][0]
   choices=paints.get(body,{}).get('options',[])
   if len(choices)==2:
    codes=bytes(ord(x[1]) for x in choices) if cid.startswith('gt2') else bytes([0,1])
    pairs.append((cid,body,codes))
  for i,name in enumerate(pr['images'],1):
   write(rt/name,patch(raw,pr,name,pairs))
   bar('Templates',i,2,name)
  print('Indexing prior measurements. New simulations skipped.',flush=True)
  seed=dict(id=pr['id'],models={},masses={},motors={},serials=plan['serials'],rows=[])
  ext={};rm={};templates={};count=0;total=sum(len(v[5]) for v in cmd.values());mark=-1
  for idx,(cid,(body,tune,grip,masses,motors,matrix,stats,fee)) in enumerate(cmd.items()):
   template=bench.selector(tune)
   if body:
    rm[cid]=dict(body=body,fee=fee,hash=checksum(cid),body_hash=checksum(body))
    templates[cid]=template
   model=dict(name=cars[cid]['name'],body=body,rm_template=template)
   core=cid in plan['seed']
   if core:
    seed['models'][cid]=model;seed['masses'][cid]=masses;seed['motors'][cid]=motors
   else:ext[cid]=dict(model,hash=checksum(cid),motors=motors,masses=masses,grip=grip,rows=[])
   for a,b,p,w,af,ar in matrix:
    r,m=masses[a];s=motors[b];parts=[plan['serials'][z]for z in (m+' '+s+' hard').split()]
    key=sha(json.dumps([cid,r,parts,body if r else cid,'default'],separators=(',',':')).encode())[:24]
    if core:seed['rows'].append([cid,r,m,s,p,w,[af,ar],None,key,None])
    else:ext[cid]['rows'].append([r,m,s,p,w,[af,ar],key])
    count+=1
   if count*20//total!=mark or idx+1==len(cmd):
    mark=count*20//total;bar('Tune index',count,total,f'{count:,}/{total:,} reused')
  assert count==total and (len(GAMES)<4 or len(cmd)==1862 and len(rm)==518 and count==155291)
  print(len(cmd),'models',len(rm),'RM',count,'recipes',len(courses),'courses',flush=True)
  put(rt/'rm.json',rm);put(rt/'kits.json',[k for k in plan['legacy'] if k['car'] in cars])
  put(rt/'rm-setups.json',[dict(k,setup=templates[k['car']])for k in plan['converted'] if k['car'] in templates])
  def compress(name,obj):
   write(rt/name,gzip.compress(json.dumps(obj,separators=(',',':')).encode(),compresslevel=5,mtime=0))
  compress('measured.gz',seed)
  compress('catalogue-v2.gz',dict(models=ext,source=dict(format=2,seed=hashfile(rt/'measured.gz'),worker={'source':hashfile(rt/'grid-worker.exe')})))
  names=['slot-template.exe','grid-worker.exe','measured.gz','catalogue-v2.gz','rm-setups.json','paints.json','kits.json','rm.json','tyre-cars.json']+[f.relative_to(rt).as_posix()for f in work.iterdir()if f.is_file()]
  pins={k:hashfile(rt/k)for k in names}
  put(rt/'grid-proof.json',pins)
  pins.update({k:hashfile(rt/k) for k in ['stock/league-events.tsv','custom.json','body-styles-v1.json','rival-classes.json']+(['fresh.gtls'] if 'gt2' in GAMES else [])})
  pins.update({'content/'+k:h for k,h in pr['anchors'].items() if active(k) and k.endswith('catalog.ovf')})
  put(rt/'proof.json',dict(recipeVersion=pr['recipeVersion'],expansionVersion=pr['expansionVersion'],files=pins,cars={c:checksum(c)for c in cars},installed=sorted(cars),tracks=sorted(r['id']for r in courses)))

