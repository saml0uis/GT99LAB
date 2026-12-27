from portable import USER
"""Bounded data-only slot and evaluator images for GTL 0.9.3."""
import hashlib,json,os,re,struct,subprocess,tempfile,time
from pathlib import Path
from contract import checkfile,read,must,ROOT as RT,RM
from compounds import fitted
from settings import launch_files
PINS=read("grid-proof.json")
PAINTS=read("paints.json")
LEGACY={x['car']:x for x in read('rm-setups.json')}
def sha(b):return hashlib.sha256(b).hexdigest()
def packed(s):
    must(type(s)==str and re.fullmatch('[A-Za-z0-9_-]{1,100}',s),'Bad native part or model')
    return bytes([len(s)])+s.encode()
def image(name,sections):
    b=bytearray((RT/name).read_bytes())
    must(sha(b)==PINS[name],'Changed grid template. Restore the matching runtime.')
    for label,size,raw in sections:
        i=b.find(label)
        must(0<i and b.find(label,i+1)<0 and len(raw)<=size and b[i:i+size]==label.ljust(size,b'\0'),'Invalid grid data segment')
        b[i:i+len(raw)]=raw
    return b
def build(grids,db):
    field=[k for rows in grids.values() for k in rows]
    if not field:return image('slot-template.exe',[])
    must(0<len(field)<=180,'Invalid number of measured slots')
    kits=bytearray(struct.pack('<I',len(field))+bytes(4*len(field)))
    records=bytearray()
    for i,k in enumerate(field):
        c=k['car'];rm=bool(k.get('rm_fitted'))
        body=k.get('body',c)
        must(9<=len(c)<=12 and (not rm or RM[c]['body']==body),'Invalid car mapping')
        if rm:
            setup=db['models'][c]['rm_template'] if k.get('measured') else LEGACY[c]['setup']
        else:setup='00'*132
        front,rear=k.get('aero',[0,0])
        rec=struct.pack('<BB2x12s12sIIII132s',rm,len(c),c.encode(),body.encode(),k['ps'],k['kg'],front,rear,bytes.fromhex(setup))
        records.extend(rec.ljust(192,b'\0'))
        opts=[] if rm else PAINTS.get(c,{}).get('options',[])
        paints=bytes(ord(x[1])for x in opts)if c.startswith('gt2-')else bytes(range(len(opts)))
        must(len(paints)<=32 and 1<=len(k['parts'])<=16,'Unsupported native kit')
        tag='GTXGRID1'+chr(65+i//16)+chr(65+i%16)
        parts=k['parts']+[tag]
        struct.pack_into('<I',kits,4+i*4,len(kits))
        kits+=packed(c)+bytes([len(paints)])+paints+bytes([len(parts)])+b''.join(map(packed,parts))
    return image('slot-template.exe',[(b'GT99-SLOT-V1',180*192,records),(b'GT99-FIELD-V1',131072,kits)])

def evaluate(db,plans,stop,progress):
    must(0<len(plans)<=15,'Empty or oversized measurement plan')
    work=bytearray();cases=[];ids=[]
    for j,(c,items) in enumerate(plans.items()):
        must(c in db['models'] and 0<len(items)<=15,'Invalid job size')
        ids.append(j)
        template=db['models'][c]['rm_template'] or '00'*132
        group=struct.pack('<BBH12s',len(c),j+1==len(plans),len(items),c.encode())+bytes.fromhex(template)
        for n,(r,m,s) in enumerate(items):
            must([r,m] in db['masses'][c] and s in db['motors'][c],'Unknown engine or weight package')
            parts=[db['serials'][z] for z in (m+' '+s+' hard').split()]
            must(len(parts)<=16,'Too many parts')
            group+=bytes([r,len(parts)])+b''.join(map(packed,parts))
            cases.append((c,n,r,m,s,parts))
        work+=struct.pack('<I',len(group)+4)+group
    work+=bytes(4)
    progress('Preparing '+str(len(cases))+' native checks',20)
    data=image('grid-worker.exe',[(b'GT99-WORK-V1',65536,work)])
    # The signed-off worker has a legacy 880-entry selector. Reuse its data
    # area for this batch's 1-15 IDs. No live file or instruction is changed.
    index=struct.pack('<II',880,3524)
    offset=data.find(index)
    must(offset==57076281 and data.count(index)==1,'Unexpected worker table')
    router=bytearray(struct.pack('<I',len(plans))+bytes(4*len(plans)))
    for i,c in enumerate(plans):
        struct.pack_into('<I',router,4+4*i,len(router))
        router+=packed(c)+bytes([0,1])+packed(db['serials']['hard'])
    must(len(router)<3524,'Oversize evaluator table')
    data[offset:offset+len(router)]=router
    assets=RT/'grid-evaluator-private-input'
    with tempfile.TemporaryDirectory(dir=USER/'data',prefix='measure-')as td:
        d=Path(td); (d/'saves').mkdir()
        for f in ('menu.json','game.cfg','league-events.tsv'):(d/f).write_bytes((assets/f).read_bytes())
        (d/'saves/career.gtls').write_bytes((RT/'fresh.gtls').read_bytes())
        (d/'career.exe').write_bytes(data)
        del data
        args=launch_files(d,RT)+['--headless',str(d),'--script',str(assets/'script.txt'),'--size','320x180']
        env={k:v for k,v in os.environ.items()if not k.lower().startswith('gtl-event-custom-')}
        size=next(n for n in (5,7,9,11,15) if n>=len(ids))
        env['GT99_PAGES']='gtl-event-custom-midnight'.ljust(64)
        env['gtl-event-custom-midnight']=''.join('%03d'%n for n in ([ids[0]]*(size-len(ids))+ids[::-1]))
        if stop.is_set():raise ValueError('Cancelled')
        start=time.monotonic()
        with (d/'native.log').open('wb')as log:
            proc=subprocess.Popen(args,env=env,cwd=d,stdout=log,stderr=log,creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS|subprocess.CREATE_NO_WINDOW)
            try:
                while proc.poll() is None:
                    if stop.wait(.12):raise ValueError('Cancelled')
                    elapsed=time.monotonic()-start
                    must(elapsed<100,'Native verification timed out')
                    progress(f'Checking {len(cases)} builds in GT99 · {elapsed:.0f} s',45)
            finally:
                if proc.poll() is None:proc.terminate();proc.wait()
        outputs=(d/'native.log').read_bytes().split(b'99TRAGT1')[1:]
        must(proc.returncode==0 and len(outputs)==len(cases),f'Native measurement incomplete ({proc.returncode}, {len(outputs)}/{len(cases)}). No results applied.')
    result=[]
    for (c,n,r,m,s,parts),buf in zip(cases,outputs):
        must(len(buf)>=1160 and struct.unpack_from('<I',buf)[0]==n and buf[4]==len(c) and buf[6]==len(plans[c]),'Invalid evaluator response')
        x=buf[184:];rec=x[244:976]
        ps,kg=struct.unpack_from('<II',x,232)
        def val(i):return struct.unpack_from('<I',rec,i)[0]
        aero=[val(356),val(360)]
        must(x[0]==int(not c.startswith('gt2')) and 0<ps<2200 and 0<kg==val(388)<4500 and rec[210]==rec[294]==db['models'][c].get('grip',160),'Invalid native PS, kg or tyres')
        if not c.startswith('gt2'):must(struct.unpack_from('<HH',buf,40+22)==(2,2),'Expected Racing Hard on both axles')
        if c.startswith('gt2'):must(val(12)==val(0)+4*r,'Wrong GT2 body')
        if r and c.startswith('gt1'):must(aero==LEGACY[c]['aero'],'Wrong GT1 aero')
        key=sha(json.dumps([c,r,parts,RM[c]['body']if r else c,'default'],separators=(',',':')).encode())[:24]
        result.append([c,r,m,s,ps,kg,aero,hex(val(12)),key,buf[40:172].hex()])
    return result

