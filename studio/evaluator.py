"""Bounded 0.9.3 evaluator shared by setup and Refine Grid."""
import struct,subprocess,json,os,time,tempfile,re
from pathlib import Path
from portable import USER,RT,check_import,insist as must,sha
from pins import IMAGES
from settings import launch_files

def packed(s):
    must(type(s)==str and re.fullmatch('[A-Za-z0-9_-]{1,100}',s),'Invalid evaluator field')
    return bytes([len(s)])+s.encode()

def image(name,sections):
    b=bytearray((RT/name).read_bytes())
    must(name=='grid-worker.exe' and sha(b)==IMAGES['worker'][0],'Unexpected native evaluator')
    for label,size,raw in sections:
        i=b.find(label)
        must(0<i and b.count(label)==1 and len(raw)<=size and b[i:i+size]==label.ljust(size,b'\0'),'Invalid evaluator segment')
        b[i:i+len(raw)]=raw
    return b

def evaluate(db,plans,stop,progress,content=None):
    must(0<len(plans)<=15,'Empty or oversized measurement plan')
    work=bytearray();cases=[];ids=[]
    for j,(c,items) in enumerate(plans.items()):
        must(re.fullmatch(r"gt[1-4]-[a-z0-9_-]{5,8}",c) and c in db['models'] and 0<len(items)<=15,'Invalid job size')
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
        args=launch_files(d,RT,content=content)+['--headless',str(d),'--script',str(assets/'script.txt'),'--size','320x180']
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
                    check_import(d/'native.log')
                    must(elapsed<100,'Native verification timed out')
                    progress(f'Checking {len(cases)} builds in GT99 Â· {elapsed:.0f} s',45)
            finally:
                if proc.poll() is None:proc.terminate();proc.wait()
        check_import(d/'native.log')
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
        if r:
            ctrl=bytes.fromhex(db['models'][c]['rm_template'])
            must(aero==list(ctrl[82:84]) and buf[68:70]==ctrl[28:30],'Wrong RM aero or selector')
        key=sha(json.dumps([c,r,parts,db['models'][c]['body']if r else c,'default'],separators=(',',':')).encode())[:24]
        result.append([c,r,m,s,ps,kg,aero,hex(val(12)),key,buf[40:172].hex()])
    return result

