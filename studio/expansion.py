"""Read-only, event-agnostic native measurement index. No runtime writes."""
import gzip,json,hashlib,bisect,functools
from pathlib import Path
from contract import ROOT,read
SHA256=read('grid-proof.json')['catalogue-v2.gz']
from contract import must,rival_state,body_ids

PATH=ROOT/'catalogue-v2.gz'
def load():
    b=PATH.read_bytes()
    must(hashlib.sha256(b).hexdigest()==SHA256,'Stage 2 measurements changed. Restore the matching catalogue.')
    return json.loads(gzip.decompress(b))
DATA=load()
MODELS=DATA['models']
BY_ID={}
ORDER={0:[],1:[]}
GROUPS={}
def install(db,seed,worker):
    source=DATA['source']
    must(source['seed']==seed and source['worker']['source']==worker and source['format']==2,'Catalogue requires its matching GT99 worker.')
    for c,m in MODELS.items():
        must(c not in db['models'] and c[:3] in ('gt1','gt2','gt3','gt4') and '~' not in c,'Invalid or duplicate catalogue model')
        db['models'][c]={k:m[k]for k in ['name','body','rm_template']}
        db['models'][c]['grip']=m.get('grip',160)
        for name in ('masses','motors'):db[name][c]=m[name]
        for row in m['rows']:
            r,mass,motor,p,w,a,serial=row
            key='fit-'+serial
            must(key not in BY_ID,'Duplicate recipe')
            BY_ID[key]=(c,row)
            ORDER[r].append((p,w,key))
            GROUPS.setdefault((r,c),[]).append(key)
    for v in ORDER.values():v.sort()

@functools.lru_cache(maxsize=8192)
def kit(key):
    c,(r,m,en,p,w,a,serial)=BY_ID[key]
    import measured
    return measured.make([c,r,m,en,p,w,a,None,serial,None])

@functools.lru_cache(maxsize=24)
def query(r,source,base,mode,allowed,lo,hi,minimum,maximum):
    criteria=dict(rm_fitted=r,rm_source=source,rm_base_only=base,rival_class=mode)
    group=ORDER[r]
    first=bisect.bisect_left(group,(lo,))
    end=bisect.bisect_left(group,(hi+1,))
    out=[]
    for i in range(first,end):
        p,w,key=group[i]
        if minimum<=w<=maximum:
            c=BY_ID[key][0]
            if allowed is not None and c not in allowed:continue
            if not rival_state(c,r,criteria):continue
            out.append(key)
    return tuple(out)

def states(ai):
    return (0,1) if ai.get('rival_class')=='race' else (int(bool(ai.get('rm_fitted'))),)

def legal(ai):
    if not ai.get('override') or ai.get('tires_max') or ai.get('tires_exact','hard')!='hard':return ()
    try:
        allowed=frozenset(ai['cars']) if 'cars' in ai else None
        body=body_ids(ai)
        if body is not None and allowed is None:allowed=body
        unbounded=(-float('inf'),float('inf'))
        result=()
        for r in states(ai):
            result+=query(r,ai.get('rm_source','gt2'),ai.get('rm_base_only',False),ai.get('rival_class'),
                          allowed,*ai.get('ps',unbounded),*ai.get('kg',unbounded))
        return result
    except (TypeError,ValueError,KeyError):return ()

def attached(ai):
    """Only materialize explicit pins and allowlist representatives for rule validation."""
    ids={k for k in ai.get('slots',[]) if k in BY_ID}
    for c in ai.get('cars',[]):
        for r in states(ai):
            if (r,c) in GROUPS:ids.add(GROUPS[r,c][0])
    return [kit(k)for k in sorted(ids)]

def candidates(ai,score,tie):
    best={}
    for k in legal(ai):
        c,row=BY_ID[k]
        value=score(ai,row[3],row[4])
        if c not in best or value<best[c][0] or (value==best[c][0] and tie(k)<tie(best[c][1])):
            best[c]=value,k
    return [kit(k)for _,k in best.values()]

def wire():
    # Dictionary-code repeated part lists once for the kit browser.
    parts={};models=[]
    for c,m in MODELS.items():
        rows=[]
        for r,a,b,p,w,_,key in m['rows']:
            ix=parts.setdefault((a,b),len(parts))
            rows.append([r,p,w,ix,'fit-'+key])
        models.append([c,m['body'],rows])
    import measured
    return dict(parts=[[measured.DB['serials'][t] for t in (a+' '+b+' hard').split()] for a,b in parts],models=models)

@functools.lru_cache(maxsize=512)
def component_rows(c,r):
    return {(m,en):(p,w) for state,m,en,p,w,*_ in MODELS[c]['rows'] if state==r}

