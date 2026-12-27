from pathlib import Path
import hashlib,json,struct,math,re
from collections import Counter
import gzip
from portable import GAME,GAMES,ASSETS,bar
from materialize import R,desc,records
from portable import write,read,hashfile,insist
def generate(rt,pf):
 global lab,native
 lab=GAME
 from observed import READINGS
 import copy
 measurements=copy.deepcopy(READINGS)
 native={k:v for k,v in measurements['factory'].items() if k[:3] in GAMES}
 items=[json.loads(s) for s in (rt/'data/cars.jsonl').read_text('utf8').splitlines()]
 eligible={r['car_id'] for r in items if r.get('calibrated')}
 native={k:v for k,v in native.items() if k in eligible}
 cars=[]
 for i,x in enumerate(items,1):
  try:cars.append(read_car(x))
  except (AssertionError,struct.error,UnicodeError,ValueError) as error:
   if x['car_id'] in native:raise
   # Keep the identity visible and withhold unsupported decoded parameters.
   cars.append(dict(x,id=x['car_id'],curve=None,native=None,ratios=None,tyres=None))
   print('Workshop | unrecognized layout, stock fields only: '+x['car_id'],flush=True)
  if i%250==0 or i==len(items):bar('Workshop',i,len(items),f'{i}/{len(items)}')
 stats={g:coverage([x for x in cars if x['game']==g or g=='all']) for g in ['gt1','gt2','gt3','gt4','all']}
 insist(len(cars)==sum('/cars/' in k for k in ASSETS) and stats['all']['native']==len(native),'Workshop catalogue mismatch')
 print('  Workshop |',len(cars),'IDs |',stats['all']['curve'],'curves |',stats['all']['usable'],'gearsets',flush=True)
 proof=measurements['proof']
 for name in ['curve905','motor']:
  key='gt4-peug0014' if name=='curve905' else 'gt2-h2cnr'
  if key in native:proof[name]['samples']=len(native[key]['rpm'])
 data=dict(stats=stats,cars=cars,proof=proof)
 write(rt/'workshop.js.gz',gzip.compress(('window.WORKSHOP='+json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':'))+';\n').encode(),compresslevel=4,mtime=0))
 write(rt/'coverage.json',json.dumps(stats,indent=2).encode())
def drivetrain(data,at,layout):
 r=R(data,at)
 for _ in range(4):r.opt()
 if r.get('B'):
  r.opt();n=r.get('I');assert n<16;r.i+=24*n
 # The optional sections before nominal power vary. Accept a unique structural decode only.
 picks=[]
 for off in range(r.i,r.i+7):
  q=R(data,off)
  try:
   def series():
    n=q.get('I');assert 0<n<=10
    return [q.get('d') for _ in range(n)]
   rating=[q.opt() for _ in range(5)]
   ratios=q.opt(series);reverse=q.opt();final=q.opt()
   mode=q.opt('B');q.opt();q.opt(lambda:[q.get('d') for _ in range(3)])
   for _ in range(5):q.opt()
   drive=q.opt('B');axle=q.opt('B');bias=q.opt()
   assert drive==layout and drive is not None
   for _ in range(4):q.opt()
   q.opt('I');q.opt('I')
   brakes=[q.opt() for _ in range(3)]
   assert all(x is None or math.isfinite(x) and 0<=x<=100 for x in (ratios or [])+[reverse,final])
   assert all(x is None or 0<=x<=1000000 for x in brakes)
   assert bias is None or 0<=bias<=1
   pick=dict(ratios=ratios,reverse=reverse,final=final,mode=mode,driveMode=axle,split=bias,brakes=brakes)
   if pick not in picks:picks.append(pick)
  except (AssertionError,struct.error):pass
 return picks[0] if len(picks)==1 else {}
def geometry(data):
 # Require two unambiguous tagged width / aspect / inch-rim triples, in axle order.
 found=[]
 for m in re.finditer(rb'(?=\x01.{8}\x01.{8}\x01.{8})',data,re.S):
  w,h,d=struct.unpack_from('<xdxdxd',data,m.start())
  if .08<=w<=.5 and .15<=h<=1 and .19<=d<=.7 and abs(d/.0254-round(d/.0254))<.0001 and abs(w*1000-round(w*1000))<.0001 and abs(h*100-round(h*100))<.0001:
   found.append([w,h,d])
 return found if len(found)==2 else None
def read_car(x):
 key=x['car_id'];f=lab/x['file']
 assert hashlib.sha256(f.read_bytes()).hexdigest()==x['sha256'],key
 raw=next(records(f))[2]
 r=R(raw);assert desc(r)[0]==key
 vals=[r.opt() for _ in range(24)]
 def samples():
  n=r.get('I');assert n<=512
  return [[r.get('d'),r.get('d')] for _ in range(n)]
 pts=r.opt(samples)
 obj={k:x[k] for k in 'name game source year maker drive drive_raw mass_kg rated_ps stock_ps stock_kg aspiration displacement_cc front_track_mm rear_track_mm wheelbase_mm sha256 version'.split()}
 obj.update(id=key,curve=pts,idle=vals[21],redline=vals[22],limiter=vals[23],ride=vals[12:14],aero=vals[18:20],balance=vals[7])
 try:obj.update(drivetrain(raw,r.i,x['drive_raw']))
 except (AssertionError,struct.error):pass
 obj['tyres']=geometry(raw[r.i+180:r.i+2350])
 if key in native:
  n=native[key]
  a=[round(r) for r,t in pts];b=[round(t/.098) for r,t in pts]
  insist(sha256_samples(a,b)==n.pop('sampleDigest'),'Curve verification failed for '+key)
  n.update(rpm=a,torque_raw=b)
  obj['native']=n
 return obj
def sha256_samples(a,b):return hashlib.sha256(json.dumps([a,b]).encode()).hexdigest()
def valid(v):return v is not None and .01<v<65.535
def coverage(c):
 counts=Counter()
 for x in c:
  counts['cars']+=1
  for k in ['curve','idle','redline','limiter','tyres','native','ratios','drive']:
   if x.get(k):counts[k]+=1
  for k in ['ride','aero','brakes']:
   if x.get(k) and all(v is not None for v in x[k][:2]):counts[k]+=1
  if x.get('split') is not None and x['drive']=='4WD':counts['split']+=1
  if valid(x.get('final')):counts['final']+=1
  if x.get('ratios') and all(map(valid,x['ratios'])) and valid(x['final']):counts['gears']+=1
  if x.get('native') or x.get('ratios') and all(map(valid,x['ratios'])) and valid(x['final']):counts['usable']+=1
 return dict(counts)
