"""Per-car Stage 2 reconciliation. Installation data never supplies executable code."""
import json,lzma,re,struct,subprocess,threading,tempfile,zlib,time
from pathlib import Path
import portable as p
from portable import insist as need
import inventory as inv,bench
from pins import IMAGES,SIGNATURES
from collections import defaultdict

def reference():
 raw=lzma.decompress((p.APP/'benchmarks/signatures.xz').read_bytes(),memlimit=64<<20)
 need(p.sha(raw)==SIGNATURES,'Changed reference signature table')
 ref=json.loads(raw)
 need(ref['format']==1 and ref['original']==p.ORIGINAL and ref['worker']==IMAGES['worker'][0],'Wrong evaluator profile')
 return ref

def garage(car):
 raw=(p.RT/'fresh.gtls').read_bytes()
 need(raw[:8]==b'GTLS\x11\0\0\0' and zlib.crc32(raw[12:])==struct.unpack_from('<I',raw,8)[0],'Invalid temporary career')
 chunks=sections(raw)
 chunks[b'GARG']=struct.pack('<IIH',1,0,len(car))+car.encode()+b'\0\0\x13'+bytes(26)+b'\3'
 chunks[b'PROG']=struct.pack('<IQ',1,5000000)
 data=b''.join(k+struct.pack('<I',len(v))+v for k,v in chunks.items())
 return raw[:8]+struct.pack('<I',zlib.crc32(data))+data

def sections(raw):
 need(12<len(raw)<2000000 and raw[:4]==b'GTLS' and struct.unpack_from('<I',raw,4)[0] in (16,17) and zlib.crc32(raw[12:])==struct.unpack_from('<I',raw,8)[0],'Shop save failed checksum')
 i=12;chunks={}
 while i<len(raw):
  tag,size=struct.unpack_from('<4sI',raw,i);i+=8
  need(tag not in chunks and i+size<=len(raw),'Invalid shop record')
  chunks[tag]=raw[i:i+size];i+=size
 return chunks

def buy(car,body,content):
 # Replay the ordinary GT Auto purchase against a generated single-car career.
 with tempfile.TemporaryDirectory(dir=p.USER/'data',prefix='shop-') as td:
  d=Path(td);(d/'saves').mkdir()
  save=d/'saves/career.gtls';save.write_bytes(garage(car))
  exe=d/'shop.exe'
  data=p.original(p.GAME).read_bytes()
  need(p.sha(data)==p.ORIGINAL,'Game changed during setup')
  exe.write_bytes(data);del data
  (d/'game.cfg').write_bytes((p.RT/'game.cfg').read_bytes())
  args=[exe,'--game',content/'game','--saves',d/'saves','--headless',d,'--size','320x180','--script',p.APP/'studio/order.txt']
  for title in ('gt2','gt1','gt3','gt4'):
   if title in p.GAMES:args+=['--ovol-root',content/title]
  logfile=d/'log'
  with logfile.open('wb') as log:
   proc=subprocess.Popen(args,cwd=d,stdout=log,stderr=log,creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS|subprocess.CREATE_NO_WINDOW)
   begin=time.monotonic()
   try:
    while proc.poll() is None:
     p.check_import(logfile)
     need(time.monotonic()-begin<95,'Shop purchase timed out')
     time.sleep(.5)
   finally:
    if proc.poll() is None:proc.terminate();proc.wait()
  p.check_import(logfile)
  need(proc.returncode==0 and b'racing_modification 1 bought' in logfile.read_bytes(),'GT Auto purchase not confirmed')
  saved=save.read_bytes()
  need(struct.unpack_from('<I',saved,4)[0]==16,'Unknown GT Auto output layout')
  g=sections(saved).get(b'GARG',b'')
  prefix=struct.pack('<IIH',1,0,len(car))+car.encode()+struct.pack('<H',len(body))+body.encode()
  need(g.startswith(prefix) and len(g)==len(prefix)+160 and g[len(prefix)]==23 and g[-1]==3,'Unexpected RM body or purchased entry')
  setup=g[-147:-15]
  return [struct.unpack_from('<H',setup,28)[0],setup[82],setup[83]]

def valid_selector(car,values):
 return (isinstance(values,list) and len(values)==3 and all(type(n)==int for n in values)
         and (values[0]==1 if car.startswith('gt1') else 2<=values[0]<=1049)
         and all(0<=v<=255 for v in values[1:]))

def design(offers,racing):
 # Small independent first pass for changed models. Only nominate installed
 # tiers. Refine can then measure further mass/power combinations on demand.
 masses=[[0,'']]
 for t,m in [('1','w1'),('2','w2'),('3','wr')]:
  if t in offers.get('weight_reduction',{}):masses.append([0,m])
 if racing:masses.append([1,'wr'])
 motors=['']
 for name,slug,limit in [('na_tune','na',3),('turbo','tb',4),('muffler','m',3)]:
  motors.extend(slug+str(i) for i in range(1,limit+1) if str(i) in offers.get(name,{}))
 for name,slug in [('computer','cp'),('port_polish','pp'),('engine_balance','eb')]:
  if '1' in offers.get(name,{}):motors.append(slug)
 picks=[(r,m,'') for r,m in masses]+[(0,'',s) for s in motors[1:]]
 if motors[1:]:
  picks.extend((r,m,motors[1]) for r,m in masses[1:])
 return masses,motors,picks

def measure(car,body,inputs,serials,content,cache,report):
 from evaluator import evaluate
 row=inputs[car];offers=row['offers'];grip=row['expectedGrip']
 fee=offers.get('racing_modification',{}).get('1')
 selector=None
 if body:
  try:
   p.note(car+' | Checking GT Auto RM purchase in a temporary career')
   selector=load(cache/'purchase.json')
   if not valid_selector(car,selector):
    selector=buy(car,body,content)
    need(valid_selector(car,selector),'RM selector outside the verified 0.9.3 range')
    save(cache/'purchase.json',selector)
   p.note(f'{car} -> {body} | verified RM selector {selector[0]} and aero {selector[1:]}')
  except (ValueError,OSError,struct.error,subprocess.TimeoutExpired) as exc:
   report['limited'][car]='Road only. '+str(exc);body=None
 masses,motors,picks=design(offers,body)
 db=dict(models={car:dict(body=body,rm_template=bench.selector(selector),grip=grip)},
         masses={car:masses},motors={car:motors},serials=serials)
 ratings=[];last=[-10]
 def progress(msg,n):
  now=time.monotonic()
  if now-last[0]>=8:last[0]=now;p.note(car+' | '+msg)
 for offset in range(0,len(picks),15):
  batch=picks[offset:offset+15]
  path=cache/('batch-'+str(offset)+'-'+inv.digest([batch,selector])+'.json')
  def valid(vals):
   return len(vals)==len(batch) and all(
    item[:2]==[masses.index([r,m]),motors.index(s)] and len(item)==6 and
    all(type(x)==int for x in item) and 0<item[2]<2200 and 0<item[3]<4500
    and all(0<=x<=255 for x in item[4:]) for item,(r,m,s) in zip(vals,batch))
  vals=load(path)
  if vals is None or not valid(vals):
   raw=evaluate(db,{car:batch},threading.Event(),progress,content=content)
   vals=[[masses.index([r,m]),motors.index(s),ps,kg,*aero] for _,r,m,s,ps,kg,aero,*_ in raw]
   need(valid(vals),'Invalid measured tuning rows')
   save(path,vals)
  ratings.extend(vals)
 return [body,selector,grip,masses,motors,ratings,[None,None,None],fee if body else None]

def load(path):
 if not path.is_file():return None
 need(path.resolve()==path and path.stat().st_nlink==1 and path.stat().st_size<500000,'Invalid measurement checkpoint')
 try:
  obj=p.read(path)
  if obj['proof']==inv.digest([path.parent.name,path.name,obj['value']]):return obj['value']
 except (ValueError,KeyError,TypeError):pass
 return None

def save(path,value):
 p.put(path,dict(value=value,proof=inv.digest([path.parent.name,path.name,value])))

def valid_model(val,body,row,cache):
 # Cached records cannot introduce a new combination, selector or serial.
 try:
  name,ctrl,grip,masses,motors,ratings,stock,fee=val
  if name!=body or grip!=row['expectedGrip'] or stock!=[None,None,None]:return False
  if body and (not valid_selector(row['car_id'],ctrl) or ctrl!=load(cache/'purchase.json') or fee!=row['offers']['racing_modification']['1']):return False
  if not body and (ctrl is not None or fee is not None):return False
  expected_m,expected_s,picks=design(row['offers'],body)
  if masses!=expected_m or motors!=expected_s or len(picks)!=len(ratings):return False
  for i,(r,m,s) in enumerate(picks):
   x=ratings[i]
   if not (len(x)==6 and all(type(v)==int for v in x) and x[:2]==[masses.index([r,m]),motors.index(s)]
           and 0<x[2]<2200 and 0<x[3]<4500 and all(0<=v<=255 for v in x[4:])):return False
   if r and x[4:]!=ctrl[1:]:return False
  for i in range(0,len(picks),15):
   path=cache/('batch-'+str(i)+'-'+inv.digest([picks[i:i+15],ctrl])+'.json')
   if load(path)!=ratings[i:i+15]:return False
  return True
 except (ValueError,TypeError,KeyError,IndexError):return False

def reconcile(plan,cars,courses,ref,classic,paints):
 commands=plan['instructions'];standard=ref['cars']
 shared=classic is None or classic==ref['classic']
 report=dict(installed=p.GAMES,profiles=p.CONTENT_HASHES,worker=ref['worker'],missing=sorted(set(commands)-cars.keys()),
             excluded={},limited={},source={},cached=0,measured=0,reference=0,models={})
 if not shared:report['limited']['gt2']='Unknown shared GT2 physics table. GT2 fitting and calibrated swaps excluded.'
 links=defaultdict(list)
 for c,row in cars.items():
  row['calibrated']=standard.get(c)==row['signature'] and (not c.startswith('gt2') or shared)
  if row['related_id'] and c[:3] in ('gt1','gt2') and row['source_class_code']==1:links[row['related_id']].append(c)
  if not row['calibrated']:
   row.update(stock_ps=None,stock_kg=None,aspiration=None,aspiration_code=None,rating_status='local-unmeasured')
 ready={};intact=set();pending=[]
 paint_map={road:(body,codes) for road,body,codes in ref['paint']}
 for c,row in cars.items():
  orig=commands.get(c)
  if not orig and c in standard and row['calibrated']:continue
  if not orig and row['related_id']:continue
  part=row['offers']
  bodies=links[c]
  body=bodies[0] if len(bodies)==1 else None
  if orig and row['calibrated'] and (not orig[0] or (orig[0]==body and cars[body]['calibrated'])):
   ready[c]=orig;intact.add(c);report['reference']+=1;report['source'][c]='reference'
   continue
  if orig and row['calibrated'] and orig[0] and not body:
   # A missing RM variant does not invalidate measured road configurations.
   copy=list(orig);copy[0]=copy[1]=copy[7]=None
   copy[3]=[x for x in orig[3] if not x[0]]
   copy[5]=[[copy[3].index(orig[3][r[0]]),*r[1:]] for r in orig[5] if not orig[3][r[0]][0]]
   ready[c]=copy;report['source'][c]='road-only reference';report['limited'][c]='No unique installed conversion'
   continue
  reason=None
  if 'gt2' not in p.GAMES:reason='Native verification requires GT2'
  elif not shared:reason='Unsupported GT2 worker physics source'
  elif not re.fullmatch({'gt1':r'gt1-car-\d{3}','gt2':r'gt2-[a-z0-9-]{5}','gt3':r'gt3-[a-z0-9-]{6}','gt4':r'gt4-[a-z0-9-]{8}'}[c[:3]],c):reason='Unsupported native car ID'
  elif not part.get('tires') or '2' not in part['tires']:reason='No decoded Racing Hard offer'
  elif not row.get('mass_kg') or not row.get('rated_power_w'):reason='No usable stock rating'
  elif not row.get('geometryOK'):reason='Unsupported vehicle layout'
  if reason:report['excluded'][c]=reason;continue
  if body:
   if not (re.fullmatch(r'gt1-car-[0-9]{3}|gt2-[a-z0-9-]{5}',body) and '3' in part.get('weight_reduction',{}) and '1' in part.get('racing_modification',{}) and len(c)==len(body) and
     ((c.startswith('gt2') and c[:-1]+'r'==body) or (c.startswith('gt1') and int(body[-3:])==int(c[-3:])+1))):
    report['limited'][c]='No verified RM link and purchase tiers';body=None
   elif c in paint_map:
    target,codes=paint_map[c]
    opts=paints.get(body,{}).get('options',[])
    actual=[ord(x[1]) for x in opts] if c.startswith('gt2') else list(range(len(opts)))
    if target!=body or codes!=actual:
     report['limited'][c]='RM paint selectors changed';body=None
  row['expectedGrip']=orig[2] if orig else 160
  key=inv.digest([2,ref['original'],ref['worker'],p.PROFILE_HASH,classic,plan['serials'],c,row['signature'],
                  body,cars[body]['signature'] if body else None,row['expectedGrip']])
  cache=p.path(p.GEN,'Measurements/'+key);cache.mkdir(parents=True,exist_ok=True)
  val=load(cache/'complete.json')
  if valid_model(val,body,row,cache):
   report['cached']+=1;ready[c]=val;report['source'][c]='local cache'
  else:pending.append((c,body,cache))
  report['models'][c]=key
 p.note(f"Fitted models | {report['reference']} reference | {report['cached']} cached | {len(pending)} need measurement | {len(report['excluded'])} excluded")
 if pending:
  # Called under the setup lock. First native use materializes an independent snapshot.
  content=p.native_content(preparing=True)
  for i,(c,body,cache) in enumerate(pending,1):
   try:
    result=measure(c,body,cars,plan['serials'],content,cache,report)
    ready[c]=result;report['measured']+=1;report['source'][c]='local native'
    if result[0]==body:save(cache/'complete.json',result)
   except (ValueError,subprocess.TimeoutExpired,struct.error) as exc:
    report['excluded'][c]=str(exc);p.note(c+' excluded: '+str(exc))
   p.bar('Native models',i,len(pending),f'{i}/{len(pending)}')
 for k in ('legacy','converted'):plan[k]=[r for r in plan[k] if r['car'] in intact]
 plan['seed']=[k for k in plan['seed'] if k in intact]
 plan['compounds']={k:v for k,v in plan['compounds'].items() if k in intact}
 commands.clear();commands.update(ready)
 report['tracks']=[r['id'] for r in courses]
 report['nativeAllowed']=shared and 'gt2' in p.GAMES and bool(ready)
 report['builds']=sum(len(v[5]) for v in ready.values())
 report['rm']=sum(bool(v[0]) for v in ready.values())
 report['vehicles']={k:dict(signature=r['signature'],offers=r['offers'],related=r['related_id'],calibrated=r['calibrated']) for k,r in cars.items()}
 p.put(p.RT/'inventory.json',report)
 if not ready:p.note('No eligible fitted models. Read-only catalogue and pack editing only.')
 return report

