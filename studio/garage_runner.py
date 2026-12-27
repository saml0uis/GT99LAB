"""One isolated drive from a validated, immutable receipt. No game-folder writes."""
import subprocess,os,struct,threading,json,uuid
import portable as p, vehicle as v
from portable import insist as need,sha
from vehicle import u
BASE=0x3673000
def rel(target,after):return struct.pack('<i',target-after)
def decoded(x):
 # One known 630 configuration. Do not generalise this reorder to other setups.
 y=x[:76]+x[100:108]+x[76:78]+x[80:100]+x[108:116]+x[78:80]+x[116:118]+bytes(4)+x[118:120]+bytes(4)+x[120:124]
 need(sha(y)=='ba9d5e1d8fc33fbaae5a07b4a1927453e7ea5f0d555d16026fe4bdf96518f601','Decoded setup mismatch')
 return y
def donor():
 from materialize import records
 name='gt2/gt2/classic.ovf'
 f=p.reference('content/'+name)
 need(p.hashfile(f)==p.ASSETS[name][1],'GT2 source changed')
 src=next(b for k,t,b in records(f) if k=='gt2-classic-cars' and t==b'2gVO')
 row=bytearray(src[97021:97021+78])
 need(sha(row)=='03726b42e9fe0cc3a0e30d980e927bffa75c244cd22c25e3e457de039c85d3c7','Castrol record mismatch')
 n=v.cars[v.PEU]['native']
 need(len(n['rpm'])==16 and n['limiter']==12500,'Donor samples')
 struct.pack_into('<16H',row,12,*n['torque_raw'])
 row[56:61]=bytes([n['mult'],250,n['idle']//10,n['limiter']//100,n['redline']//100])
 row[61:77]=bytes(r//100 for r in n['rpm'])
 row[77]=len(n['rpm'])
 return bytes(row)+bytes(2)
def image(active):
 game,pf,pr=p.mounted()
 raw=(game/'game.exe').read_bytes()
 need(sha(raw)==pr['sha256'] and len(raw)==57074688 and u(raw,208)==BASE and not any(raw[752:792]),'Pristine Windows 0.9.3 required')
 if not active:return raw
 pf=p.APP/'studio/bridge.json'
 need(p.hashfile(pf)=='03538cc957d4302a4801db14aa27edf853a402ea9e89973199b5470390ca3143','Adapter definition changed')
 spec=p.read(pf)
 data=bytearray(raw)+bytes(0x5000)
 struct.pack_into('<H',data,134,10)
 struct.pack_into('<I',data,208,BASE+0x5000)
 struct.pack_into('<8sIIII12xI',data,752,b'.lab',0x5000,BASE,0x5000,len(raw),0x60000020)
 def put(offset,b):
  i=len(raw)+offset
  need(0<=offset and offset+len(b)<=0x5000 and not any(data[i:i+len(b)]),'Overlapping definitions')
  data[i:i+len(b)]=b
 put(0x1000,bytes.fromhex(spec['player']))
 put(0x2000,decoded(v.setup('end2')))
 put(0x2100,donor())
 put(0x3000,bytes.fromhex(spec['channel']))
 for k,a in {**spec['events'],'42':0}.items():
  tag=int(k);stub=BASE+0x4000+32*tag
  code=bytes((106,tag,232))+rel(BASE+0x3000,stub+7)+bytes.fromhex('4883c408')
  if a:
   pos=a-3072;orig=raw[pos:pos+7]
   need(orig[:3]==bytes.fromhex('488d05'),'Event precondition')
   dest=a+7+struct.unpack_from('<i',orig,3)[0]
   code+=orig[:3]+rel(dest,stub+len(code)+7)
   data[pos:pos+7]=b'\xe8'+rel(stub,a+5)+b'\x90\x90'
  put(stub-BASE,code+b'\xc3')
 a=0x16826ae
 need(raw[a-3072:a-3067]==b'\xe8'+rel(0x168d080,a+5),'Unexpected player constructor')
 data[a-3072:a-3067]=b'\xe8'+rel(BASE+0x1000,a+5)
 need(sha(data)=='5ec1bdfff11b39bd622b886c043cbb7fe722fed873761c8a6b5e826bc3e79a54','Adapter output mismatch')
 return data
def stamp(f):
 s=f.stat()
 need(f.resolve()==f and s.st_nlink==1,'Unexpected file alias')
 return s.st_ino,s.st_size,s.st_mtime_ns
class Gate:
 def __init__(self,key,receipt,seed,f,mask):
  self.key=key;self.receipt=receipt;self.expected=seed;self.stamp=stamp(f);self.file=f
  self.mask=mask;self.reason='';self.grants=0;self.saves=0
 def respond(self,event):
  if self.reason:return 0
  try:
   need(event in (2,42),'Selection, garage action or failed save disarmed this session.')
   meta,r,s=v.read_copy(self.key)
   need(meta==self.receipt,'Identity changed')
   f=self.file
   need(list(f.parent.glob('*.gtls'))==[f],'Unexpected profile')
   st=stamp(f);b=f.read_bytes()
   need(st==stamp(f),'Unsettled file')
   version,c,rows,i=v.parse(b)
   need(i==len(rows)-1 and meta['target']==meta['ids'][i] and rows[-1]==v.entry('end2'),'Wrong selected owner')
   log=(f.parent.parent/'session.log').read_bytes()
   need(log.count(b'careers: 1 in ')==1 and b'career.gtls is played' in log,'Unverified career')
   if event==2:
    need(not self.saves and b'Entered("PreRace")' in log and log.count(b'game: Save(SaveBytes(')==1,'Only one race start is authorized.')
    _,prev,_,_=v.parse(self.expected)
    prev[b'PROG']=struct.pack('<I',u(prev[b'PROG'])+1)+prev[b'PROG'][4:]
    # First native serialization can normalize the fresh v17 empty inventory to v13.
    if version==13 and prev.get(b'PART')==bytes(8):del prev[b'PART']
    need(b==v.pack(version,prev),'Unexpected race-start change')
    self.expected=b;self.stamp=st;self.saves=1
    return 0
   need(st==self.stamp and b==self.expected and log.count(b'game: Save(SaveBytes(')==self.saves,'External or uncommitted edit')
   self.grants+=1
   return self.mask
  except Exception as e:
   self.reason=str(e) or 'Session changed'
   print('Runtime stopped:',self.reason,flush=True)
   return 0
def play(key):
 v.closed()
 meta,r,out=v.read_copy(key)
 plan,case=v.calculate(r)
 v.check_sources(plan)
 mask=int(bool(plan['runtimeCurve']))+2*int(bool(plan['runtimeWidthsMm']))
 need(not mask or case=='end2','Unsupported runtime host')
 content=p.native_content()
 p.space(75*2**20,'Workshop session')
 d=v.protected(p.APP/'WorkshopData/Sessions'/uuid.uuid4().hex)
 (d/'saves').mkdir(parents=True)
 f=d/'saves/career.gtls';seed=v.for_test(out)
 f.write_bytes(seed)
 (d/'game.cfg').write_bytes((p.RT/'game.cfg').read_bytes())
 app=d/'game.exe'
 data=image(mask)
 digest=sha(data)
 app.write_bytes(data);del data
 gate=Gate(key,meta,seed,f,mask)
 args=[str(app),'--game',str(content/'game'),'--saves',str(d/'saves')]
 for g in ('gt2','gt1','gt3','gt4'):
  if g in p.GAMES:args+=['--ovol-root',str(content/g)]
 env={k:v for k,v in os.environ.items() if not k.lower().startswith(('gtl-event-','gt99_'))}
 try:
  need(p.hashfile(app)==digest and v.read_copy(key)==(meta,r,out),'Test changed before launch')
  with (d/'session.log').open('wb') as log:
   proc=subprocess.Popen(args,cwd=d,stdin=subprocess.PIPE,stdout=subprocess.PIPE if mask else subprocess.DEVNULL,stderr=log,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
   try:
    if mask:
     while True:
      packet=proc.stdout.read(32)
      if not packet:break
      need(len(packet)==32 and packet[:8]==b'ASTRA4io','Unknown supervisor message')
      reply=gate.respond(struct.unpack_from('<Q',packet,8)[0])
      proc.stdin.write(bytes([reply]));proc.stdin.flush()
    need(proc.wait()==0,'Game stopped abnormally')
   finally:
    if proc.poll() is None:proc.kill();proc.wait()
 finally:
  if app.exists() and p.hashfile(app)==digest:app.unlink()
  p.put(d/'summary.json',dict(receipt=key,image=digest,grants=gate.grants,disabled=gate.reason))
 return 'Session closed. Receipt unchanged.'+(' Runtime grants: '+str(gate.grants)+'. '+gate.reason if mask else '')

