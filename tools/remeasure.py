"""Maintainer experiment. Replay the nominated Stage 2 inputs with the local worker.

Run using Programs/python/python.exe -I -B after setup. Never updates the active
cache. Only use a trusted matching build. Resume only previously verified chunks.
"""
import argparse
from pathlib import Path
import json, sys, threading

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('programs',type=Path)
    choice=cli.add_mutually_exclusive_group(required=True)
    choice.add_argument('--models',nargs='+')
    choice.add_argument('--all-installed',action='store_true',help='Large, slow benchmark')
    cli.add_argument('--plan-only',action='store_true')
    args=cli.parse_args()
    root=args.programs.resolve()
    if Path(sys.executable).resolve()!=root/'python/python.exe':
        cli.error('Run with the extracted Programs/python/python.exe')
    sys.path.insert(0,str(root/'studio'))
    import portable as p
    p.setup(p.mounted()[0])
    import measured as m, bench
    if 'gt2' not in p.GAMES:cli.error('Native worker needs GT2')
    # Replay the active subset, including locally regenerated models.
    commands={}
    grouped={}
    for c,r,mass,motor,ps,kg,aero,*_ in m.SEED:
        grouped.setdefault(c,[]).append([r,mass,motor,ps,kg,aero])
    for c,model in m.DB['models'].items():
        masses=m.DB['masses'][c]
        motors=m.DB['motors'][c]
        rows=grouped[c] if c in grouped else m.ext.MODELS[c]['rows']
        ratings=[[masses.index([r,mass]),motors.index(motor),ps,kg,*aero]
                 for r,mass,motor,ps,kg,aero,*_ in rows]
        commands[c]=[None,None,None,masses,motors,ratings,None,None]
    selected=set(args.models or commands)
    if selected-commands.keys():cli.error('Unknown or absent model')
    batches=[]
    for car in sorted(selected):
        _,_,_,masses,motors,ratings,_,_=commands[car]
        for offset in range(0,len(ratings),15):
            chunk=ratings[offset:offset+15]
            slot=offset//15
            while len(batches)<=slot:batches.append({})
            batches[slot][car]=[(i,j,(*masses[i],motors[j]),values) for i,j,*values in chunk]
    jobs=[]
    for slot,group in enumerate(batches):
        cars=list(group)
        for start in range(0,len(cars),15):
            jobs.append((slot,{k:group[k] for k in cars[start:start+15]}))
    total=sum(len(chunk) for _,job in jobs for chunk in job.values())
    print(f'{len(selected)} models, {total:,} readings, {len(jobs)} worker launches before resume')
    if args.plan_only:return
    dest=p.path(p.USER,'test-artifacts/remeasure-'+p.KEY[:16]+'-'+p.PROFILE_HASH[:16])
    dest.mkdir(parents=True,exist_ok=True)
    done=0
    for slot,job in jobs:
        plan={c:[item[2] for item in group] for c,group in job.items()}
        expected=[[c,slot*15+n,i,j,*values] for c,group in job.items()
                  for n,(i,j,_,values) in enumerate(group)]
        file=p.path(dest,m.digest([plan,expected])+'.json')
        if file.is_file() and p.read(file)==expected:
            mode='reused'
        else:
            rows=m.native.evaluate(m.DB,plan,threading.Event(),lambda *_:None)
            result=[]
            for row,ref in zip(rows,expected,strict=True):
                c,r,mass,motor,ps,kg,aero=row[:7]
                if c!=ref[0] or (r,mass,motor)!=plan[c][ref[1]%15]:
                    raise ValueError('Worker order mismatch')
                result.append([*ref[:4],ps,kg,*aero])
            if result!=expected:
                p.put(file.with_suffix('.mismatch.json'),result)
                raise ValueError('Measurement mismatch. Review '+file.stem)
            p.put(file,result)
            mode='measured'
        done+=len(expected)
        p.bar('Measurements',done,total,f'{done:,}/{total:,} {mode}')
    print('Verified',done,'readings in',dest)

if __name__=='__main__':
    main()
