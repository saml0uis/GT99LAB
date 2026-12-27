"""Validate local OVol indexes and identify decoded vehicle inputs for the 0.9.3 worker."""
import hashlib,json,re,struct
from pathlib import Path
from portable import insist,sha

def digest(value):
 return sha(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def validate_index(root,title,files):
 prefix=f'{title}/{title}/'
 index=prefix+'index.ovi'
 insist(index in files and files[index][0]<=64*1024**2,'Missing or oversized '+index)
 b=(root/index).read_bytes()
 insist(len(b)>=64 and b[:8]==b'OVOLIDX2' and sha(b)==files[index][1],'Invalid '+index)
 version,n,entries,count,layers,_,keybase,start,end=struct.unpack_from('<6I3Q',b,8)
 insist(version==2 and 0<n<=100000 and 0<count<=100000 and 1<=layers<=2 and
        keybase==64 and keybase+n*8<=start<end==start+88*entries<=len(b),'Invalid index bounds '+title)
 for i in range(n):
  pos,length=struct.unpack_from('<II',b,64+i*8)
  insist(0<length<=2048 and 64+n*8+pos+length<=start,'Invalid key range in '+index)
 cursor=end
 volumes=[];seen=set()
 for i in range(count):
  insist(cursor+2<=len(b),'Truncated file list in '+index)
  length=struct.unpack_from('<H',b,cursor)[0];cursor+=2
  insist(0<length<=512 and cursor+length+48<=len(b),'Invalid volume length in '+index)
  key=b[cursor:cursor+length].decode('utf8');cursor+=length
  size,layer=struct.unpack_from('<QQ',b,cursor)
  h=b[cursor+16:cursor+48].hex();cursor+=48
  insist(re.fullmatch(r'[a-zA-Z0-9_./~-]+\.ovf',key) and not set(key.split('/'))&{'','..','.'}
         and key.lower() not in seen and 1<=layer<=layers,'Invalid indexed path in '+index)
  seen.add(key.lower())
  volumes.append(size)
  if '~' in key:continue
  insist(files.get(prefix+key)==[size,h],'Missing or changed indexed volume '+title+'/'+key+'. Finish or repair this title in GT99.')
 insist(cursor==len(b) and {k[len(prefix):] for k in files if k.startswith(prefix) and k.endswith('.ovf')}==
        {k for k in seen if '~' not in k},'Unindexed volumes in '+title)
 for key,t,sub,slot,flags,offset,stored,decoded,h in struct.iter_unpack('<I4sIII4xQQQ40s',b[start:end]):
  insist(key<n and slot<count and offset>=128 and offset+stored<=volumes[slot] and decoded<2**32,
         'Invalid indexed object in '+title)
 for k in ('catalog/catalog.ovf','career.ovf','menu.ovf'):
  insist(prefix+k in files,'Missing '+prefix+k)
 insist(title+'/meta/defs.ovf' in files,'Missing maker definitions in '+title)

# Offers are stored as a length-prefixed name, a one-byte tier, availability
# and the price. Never infer a purchasable upgrade from a name alone.
TYPES=set('asc brakes brake_controller clutch computer displacement engine_balance flywheel transmission intercooler weight_reduction lsd muffler na_tune port_polish driveshaft racing_modification suspension tcs tires turbo camshafts torque_camshafts ballast rev_limiter air_intake light_wheels exhaust_manifold'.split())
def signature(data,offset,head,ratings,tail):
 end=4+struct.unpack_from('<I',data)[0]
 insist(offset<end<=len(data),'Invalid vehicle descriptor')
 # Include all decoded structural data after the localized header. This covers
 # the power curve, native row references, offers, geometry and paint descriptors.
 # External texture, mesh buffers, container offsets and translation text are omitted.
 return digest([head[0],head[4:],ratings,tail,sha(data[offset:end])])

def offers(data):
 end=min(4+struct.unpack_from('<I',data)[0],32768)
 result={}
 for key in re.finditer(rb'[a-z_]{3,30}',data[:end]):
  name=key[0].decode()
  if name not in TYPES or data[key.start()-4:key.start()]!=struct.pack('<I',len(name)):continue
  i=key.end()
  if i+6>end:continue
  tier,valid,cost=struct.unpack_from('<BBI',data,i)
  if valid==1 and 1<=tier<=7:result.setdefault(name,{})[str(tier)]=cost
 return result

def physics(title,records):
 if title!='gt2':return None
 result={k:sha(data) for k,t,data in records(Path('content/gt2/gt2/classic.ovf'))
         if t==b'2gVO' and k in ('gt2-classic','gt2-classic-cars')}
 insist(len(result)==2,'Missing GT2 physics tables')
 return digest(result)

