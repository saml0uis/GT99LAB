"""Maintainer import for the project's benchmark run. Not a release build input.

Recreates the reviewable observation source from an independent Stage 1/2
measurement run. Normal builds use only checked-in tables. Never read saves,
workers, game images, ROMs, player refinements, display names or paint labels.
"""
import gzip,hashlib,json,struct,argparse
from pathlib import Path
from collections import defaultdict

def require(value,reason):
    if not value:raise ValueError(reason)

def load(file):
    data=file.read_bytes()
    return json.loads(gzip.decompress(data) if file.suffix=='.gz' else data)

def export(run,output):
    rt=run/'runtime'
    inputs=['runtime/measured.gz','catalogue-v2.gz','runtime/rm.json','runtime/kits.json',
            'runtime/rm-setups.json','runtime/tyre-cars.json','runtime/paints.json']
    pins={name:hashlib.sha256((run/name).read_bytes()).hexdigest() for name in inputs}
    seed,extra,conversions,fixed,purchased,tyres,paints=[load(run/k) for k in inputs]
    models={**seed['models'],**extra['models']}
    prior=defaultdict(list)
    for row in seed['rows']:prior[row[0]].append(row[1:7])
    runs={}
    for row in map(json.loads,(run/'data/cars.jsonl').read_bytes().splitlines()):
        key=row['car_id']
        if key not in models:continue
        m=models[key]
        require('~' not in key and key not in runs,'Invalid ID')
        origin=seed if key in seed['models'] else m
        masses,engines=[origin[t][key] if origin is seed else origin[t] for t in ('masses','motors')]
        results=prior[key] if origin is seed else [v[:6] for v in m['rows']]
        ratings=[[masses.index([race,weight]),engines.index(motor),ps,kg,*aero]
                  for race,weight,motor,ps,kg,aero in results]
        rm=None
        if m['body']:
            require(m['body']==conversions[key]['body'],'Body mismatch')
            data=bytes.fromhex(m['rm_template'])
            require(len(data)==132,'Constructor length')
            # Both native consumers read only selector and factory RM aero.
            rm=[struct.unpack_from('<H',data,28)[0],data[82],data[83]]
        runs[key]=[m['body'],rm,m.get('grip',160),masses,engines,ratings,
                   [row['stock_ps'],row['stock_kg'],row['aspiration_code']],
                   conversions[key]['fee'] if rm else None]
    for k in purchased:
        require(k.pop('setup')==models[k['car']]['rm_template'],'Legacy RM mismatch')
        fixed.append(k)
    for k in fixed:
        require(set(k)<={'id','car','body','ps','kg','base','source','parts','rm_fitted','aero'},'Unexpected kit field')
    require(len(runs)==1862 and len(fixed)==880 and len(conversions)==518,'Incomplete run')
    require(sum(len(v[5])for v in runs.values())==155291,'Incomplete measurements')
    output.mkdir(parents=True,exist_ok=True)
    def put(k,data):
        (output/(k+'.ndjson')).write_bytes(b''.join((json.dumps(row,separators=(',',':'))+'\n').encode() for row in data))
    put('index',[dict(format=1,inputs=pins,seed=list(seed['models']),serials=seed['serials'])])
    for g in ['gt1','gt2','gt3','gt4']:
        group=lambda k:k.startswith(g+'-')
        head=dict(fixed=[[i,k] for i,k in enumerate(fixed) if group(k['car'])],
                  compounds={k:v['grades'] for k,v in tyres.items() if group(k)},
                  paintTargets=[k for k in paints if group(k)],
                  paintOrder=[[i,k]for i,k in enumerate(conversions) if group(k)])
        put(g,[head]+[[i,k,*v] for i,(k,v) in enumerate(runs.items()) if group(k)])
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('run',type=Path)
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    export(args.run,args.output)

