"""Event-independent measurements, portable slot recipes and explicit grid jobs."""
import functools, gzip, hashlib, json, os, secrets, threading, time, tempfile, msvcrt
from collections import defaultdict
from pathlib import Path
from contract import ROOT, CLASS_SHA, CLASSES, rival_state, RM, GRADES, choose, checkfile, fields, integer, kit_legal, must, read, unique
from compounds import fitted
import grid_native as native
from contract import BODY_SHA,body_ok

def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

checkfile('measured.gz', native.PINS['measured.gz'])
DB=json.loads(gzip.decompress((ROOT/'measured.gz').read_bytes()))
SEED=DB.pop('rows')
from portable import USER,KEY,reference
VERSION=read('proof.json')['recipeVersion']
import expansion as ext
SEED_MODELS=tuple(DB['models'])
ext.install(DB,native.PINS['measured.gz'],native.PINS['grid-worker.exe'])
must(set(CLASSES)==set(DB['models']) and all(CLASSES.get(c)=='road' for c in RM),'Rival classes require matching Stage 2 catalogue.')
REVISION=digest([VERSION,read('proof.json')['expansionVersion']])
CACHE=USER/'data'/('recipes-'+KEY+'-'+VERSION[:16]+'.json')
lock=threading.RLock()
extra=[]
done=set()
stamp=None

def make(row):
    c,r,m,s,p,w,a,body,sid,setup=row
    assert c in DB['models'] and [r,m] in DB['masses'][c] and s in DB['motors'][c]
    serials=[DB['serials'][z]for z in (m+' '+s+' hard').split()]
    model=RM[c]['body'] if r else c
    must(sid==digest([c,r,serials,model,'default'])[:24],'Changed recipe identity')
    k=dict(id='fit-'+sid,car=c,parts=serials,ps=p,kg=w,aero=a,source='Measured',measured=True,package=[m,s])
    if r:k.update(body=model,rm_fitted=True)
    return k

initial=[make(v)for v in SEED]
added=[]
def refresh():
    global stamp,extra,done,added
    with lock:
        if not CACHE.exists():
            stamp=None;extra=[];added=[];done=set()
            return
        st=CACHE.stat()
        if stamp==(st.st_mtime_ns,st.st_size):return
        doc=json.loads(CACHE.read_bytes(),object_pairs_hook=unique)
        must(doc['version']==VERSION and doc['checksum']==digest(doc['rows']),'Changed tuning cache. Restore its matching version.')
        added=[make(x)for x in doc['rows']]
        extra=doc['rows'];done=set(doc['done']);stamp=(st.st_mtime_ns,st.st_size)

def publish(rows,job):
    global stamp
    with lock:
        refresh()
        merged={x[-2]:x for x in extra+rows}
        saved=list(merged.values())
        doc=dict(version=VERSION,rows=saved,checksum=digest(saved),done=sorted(done|{job}))
        with tempfile.NamedTemporaryFile(dir=CACHE.parent,delete=False) as f:
            f.write(json.dumps(doc,separators=(',',':')).encode())
        os.replace(f.name,CACHE)
        stamp=None;refresh()

def library():
    refresh()
    return initial+added

def core(ai):
    return {k:v for k,v in ai.items()if k not in ('solver','resolved','seed')}

def signature(ai,size,revision=REVISION):
    must(type(ai.get('solver'))==int and ai['solver']==1 and ai.get('override') is True,'Expected measured solver v1')
    integer(ai.get('seed',0),0,2147483647,'Grid seed')
    if 'body_v1' in ai:revision=digest([revision,BODY_SHA])
    if 'rival_class' in ai:
        checkfile('rival-classes.json',CLASS_SHA)
        revision=digest([revision,'rival-class/1',CLASS_SHA])
    return digest([revision,size,ai.get('seed',0),core(ai)])

def pack_slots(ai,size,rows):
    key=signature(ai,size)
    return dict(version=1,inputs=key,slots=rows,recipes=digest([key,rows]))

def resolve(ai,legacy,size):
    if not any(f in ai for f in ('solver','resolved','seed')):
        must('rival_class' not in ai and 'body_v1' not in ai,'Calculate Grid before exporting a class-filtered field.')
        return choose(ai,legacy,size)
    key=signature(ai,size)
    result=ai.get('resolved')
    if result and result.get('inputs')==signature(ai,size,VERSION):key=result['inputs']
    must(result,'Calculate Grid before exporting or testing this event.')
    fields(result,'version inputs slots recipes',where='Calculated grid')
    must(result['version']==1 and result['inputs']==key,'Grid settings or content changed. Calculate Grid again.')
    rows=result['slots']
    must(type(rows)==list and len(rows)==size-1 and result['recipes']==digest([key,rows]),'Grid recipes changed. Calculate Grid again.')
    ids=[r['id']for r in rows]
    must(all(type(x)==str for x in ids),'Invalid recipe key')
    check_inputs()
    raw=core(ai)
    pins=raw.get('slots')
    must(type(pins)==list and len(pins)==len(ids) and all(p is None or p==k for p,k in zip(pins,ids)),'Grid pins changed. Calculate Grid again.')
    by={k['id']:k for k in legacy+library()+ext.attached(dict(raw,slots=ids))}
    must(all(i in by for i in ids),'Imported recipe needs native verification. Refine Grid first.')
    # Lock every slot while checking rules. Never reselect an existing snapshot.
    chosen=[by[i] for i in dict.fromkeys(ids)]
    # Preserve the full allowlist for validation even if only a subset was picked.
    if 'cars' in raw:
        allow=set(raw['cars'])
        chosen.extend(k for k in by.values()if k['car']in allow and k['id'] not in ids)
    actual,_=choose(dict(raw,slots=ids),chosen,size,check_pins=True)
    must(digest(actual)==digest(rows),'Measured kit differs from saved grid. Calculate Grid again.')
    check_selected(actual)
    return actual,''

def validate_sources(rows=()):
    for f,h in native.PINS.items():checkfile(f,h)
    for c in set(SEED_MODELS)|{k['car'] for k in rows}:
        if c in RM:
            for car,sha in [(c,RM[c]['hash']),(RM[c]['body'],RM[c]['body_hash'])]:
                checkfile(f'content/{car[:3]}/{car[:3]}/cars/{car}.ovf',sha)
        else:
            from contract import TYRE_CARS
            checkfile(f'content/{c[:3]}/{c[:3]}/cars/{c}.ovf',ext.MODELS[c]['hash'] if c in ext.MODELS else TYRE_CARS[c]['hash'])

@functools.lru_cache(maxsize=4096)
def check_selected_file(filename,expected,stamp,size):
    checkfile(filename,expected)

def check_selected(rows):
    for c in {k['car']for k in rows if k['car'] in ext.MODELS}:
        refs=[(c,ext.MODELS[c]['hash'])]
        if c in RM:refs.append((RM[c]['body'],RM[c]['body_hash']))
        for car,expected in refs:
            filename=f'content/{car[:3]}/{car[:3]}/cars/{car}.ovf'
            st=reference(filename).stat()
            check_selected_file(filename,expected,st.st_mtime_ns,st.st_size)

verified_stamp=None
def check_inputs():
    global verified_stamp
    paths=list(native.PINS)+['grid-proof.json']
    for c in SEED_MODELS:
        m=DB['models'][c]
        for car in [c,m['body']]:
            if car:paths.append(f'content/{car[:3]}/{car[:3]}/cars/{car}.ovf')
    st=tuple((x.st_mtime_ns,x.st_size) for x in (reference(p).stat() for p in paths))
    fs=ext.PATH.stat();st+=(fs.st_size,fs.st_mtime_ns)
    if st!=verified_stamp:
        must(native.sha(ext.PATH.read_bytes())==ext.SHA256,'Catalogue changed. Restart the editor.')
        must(native.PINS==read('grid-proof.json'),'Grid build changed. Restart the editor.')
        validate_sources()
        verified_stamp=st

def score(ai,p,w):
    return sum(((val-ai['target'][u])/max(1,(ai[u][1]-ai[u][0])/2))**2 for val,u in ((p,'ps'),(w,'kg')) if u in ai)

def propose(ai,kits):
    must(ai.get('tires_exact','hard')=='hard' and 'tires_max' not in ai,'Native refinement supports Racing Hard only. Choose Keep kit tyres or Racing Hard.')
    rows=defaultdict(dict)
    for c,r,m,s,p,w,*_ in SEED+extra:rows[c,r][m,s]=(p,w)
    states=ext.states(ai)
    used={k['car']for k in kits if k['id'] in ai['slots']}
    out={}
    for c in DB['models']:
        if not ai.get('allow_duplicates') and c in used:continue
        if not body_ok(c,ai) or 'cars' in ai and c not in ai['cars']:continue
        # A measured RM base and a factory racer are disjoint. Pick the legal physical state.
        r=next((v for v in states if rival_state(c,v,ai)),None)
        if r is None:continue
        if c in ext.MODELS:
            for state in {0,r}:rows[c,state].update(ext.component_rows(c,state))
        if not rows[c,r]:continue
        road=rows[c,0];ref=road['',''][1];eligible=[]
        unbounded=(-float('inf'),float('inf'))
        pmin,pmax=ai.get('ps',unbounded);wmin,wmax=ai.get('kg',unbounded)
        best=min((score(ai,p,w)for p,w in rows[c,r].values() if pmin<=p<=pmax and wmin<=w<=wmax),default=float('inf'))
        for (m,en),(_,kg0) in rows[c,r].items():
            if not m or en:continue
            for (ch,s),(p,kg) in road.items():
                if ch or (m,s)in rows[c,r]or not pmin<=p<=pmax:continue
                estimate=kg0+kg-ref
                if not wmin-1<=estimate<=wmax+1:continue
                low=min(score(ai,p,estimate+i)for i in (-1,0,1))
                if low<best:eligible.append((low,score(ai,p,estimate),m,s))
        if eligible:
            out[c]=(best,min(eligible)[0],[(r,m,s)for _,_,m,s in sorted(eligible)[:3]])
    # A single bounded native job. Prefer an unrepresented model first.
    order=sorted(out,key=lambda c:(out[c][0]!=float('inf'),out[c][1],c))
    return {c:out[c][2] for c in order[:15]}

def calculate(ai,size,legacy,improve=False,stop=None,progress=lambda *x:None):
    stop=stop or threading.Event()
    ai=dict(ai,solver=1)
    key=signature(ai,size)
    raw=core(ai)
    progress('Checking pins and limits',8)
    check_inputs()
    kits=legacy+library()+ext.attached(raw)
    choose(raw,kits,size,validate_only=True)
    fresh=[]
    if improve and key not in done:
        validate_sources()
        plan=propose(raw,kits)
        if plan:
            validate_sources([dict(car=c)for c in plan])
            fresh=native.evaluate(DB,plan,stop,progress)
            must(not stop.is_set(),'Cancelled')
            validate_sources([dict(car=c)for c in plan])
            publish(fresh,key)
            kits=legacy+library()+ext.attached(raw)
    must(not stop.is_set(),'Cancelled')
    progress('Ranking verified builds',90)
    seed=ai.get('seed',0)
    def tie(key):return digest([seed,key]) if seed else key
    def rank(k):return score(raw,k['ps'],k['kg']),tie(k['id'])
    candidates=ext.candidates(raw,score,tie)
    kits=list({k['id']:k for k in kits+candidates}.values())
    legal=[k for k in kits if kit_legal(k,raw)]
    models=len({k['car']for k in legal})
    if not models or models<size-1 and not raw.get('allow_duplicates'):
        raise ValueError(f'{models} distinct eligible cars for {size-1} rivals. Refine Grid, reduce grid size or allow repeats. All hard limits were kept.')
    picked,_=choose(raw,kits,size,rank=rank)
    ready=[dict(k,front=fitted(k),rear=fitted(k))for k in picked]
    check_selected(ready)
    return dict(resolved=pack_slots(ai,size,ready),models=models,kits=len(ext.legal(raw))+sum(k['id']not in ext.BY_ID for k in legal),new=len(fresh),added=[make(x)for x in fresh])

jobs={}
def job_api(path,d,legacy):
    with lock:
        if path=='grid-start':
            must(not any(j['state']=='running' for j in jobs.values()),'A grid is already running. Wait or cancel it first.')
            token=secrets.token_hex(12)
            stop=threading.Event()
            job=dict(state='running',message='Starting',percent=0,stop=stop)
            while len(jobs)>24:jobs.pop(next(iter(jobs)))
            jobs[token]=job
            def progress(message,percent):
                with lock:job.update(message=message,percent=percent)
            def work():
                start=time.perf_counter()
                try:
                    with (CACHE.parent/'grid.lock').open('a+b') as f:
                        f.seek(0)
                        try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
                        except OSError:raise ValueError('Another editor is calculating a grid.')
                        result=calculate(d['ai'],d['grid'],legacy,d.get('improve')is True,stop,progress)
                    with lock:
                        must(not stop.is_set(),'Cancelled')
                        job.update(state='ready',result=result,elapsed=round(time.perf_counter()-start,3))
                except Exception as exc:
                    with lock:job.update(state='cancelled'if stop.is_set()else 'failed',message=str(exc)or 'Grid calculation failed')
            threading.Thread(target=work,daemon=False).start()
            return dict(token=token)
        job=jobs.get(d.get('token'))
        must(job,'Unknown grid job. Calculate again.')
        if path=='grid-cancel':
            job['stop'].set()
            if job['state']=='ready':job.update(state='cancelled',message='Cancelled')
        return {k:v for k,v in job.items() if k!='stop'}


def portable(pack,legacy,allow=False):
    """Only local IDs or locally verified combinations may reach a native payload."""
    known={k['id']for k in legacy+library()}
    requests={}
    for event in pack['events']:
        ai=event['ai'];snap=ai.get('resolved')
        if not snap:continue
        key=signature(ai,event.get('grid',6))
        if snap['inputs']==signature(ai,event.get('grid',6),VERSION):key=snap['inputs']
        must(snap['inputs']==key and snap['recipes']==digest([key,snap['slots']]),'Stale imported grid. Recalculate in the authoring editor.')
        must(1<=len(snap['slots'])<=15,'Invalid number of portable slots')
        for k in snap['slots']:
            if k['id'] in known or k['id'] in ext.BY_ID:continue
            c=k['car'];r=int(bool(k.get('rm_fitted')))
            m,s=k.get('package',['',''])
            must(c in DB['models'] and [r,m] in DB['masses'][c] and s in DB['motors'][c],'Unknown portable combination')
            parts=[DB['serials'][t]for t in (m+' '+s+' hard').split()]
            sid=digest([c,r,parts,RM[c]['body']if r else c,'default'])[:24]
            must(k['id']=='fit-'+sid and parts==k['parts'],'Unexpected portable parts')
            requests.setdefault(c,{})[r,m,s]=k
    if not requests:return []
    must(allow,'Verification needed for new portable recipes')
    validate_sources([dict(car=c)for c in requests])
    with (CACHE.parent/'grid.lock').open('a+b')as f:
        f.seek(0)
        msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        refresh()
        results=[]
        for i in range(0,max(map(len,requests.values())),15):
            jobs={c:list(keys)[i:i+15]for c,keys in requests.items() if len(keys)>i}
            batch=native.evaluate(DB,jobs,threading.Event(),lambda *args:None)
            for row in batch:
                k=make(row)
                c,r,m,s=row[:4]
                must(digest(dict(k,front='hard',rear='hard'))==digest(requests[c][r,m,s]),'Imported recipe differs from GT99 measurement')
            results.extend(batch)
        publish(results,'import-'+digest(results))
    return [make(x) for x in results]


