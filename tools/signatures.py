"""Maintainer only. Export identity hashes from a verified reference installation.
Run with the packaged interpreter and the matching extracted Programs directory.
No volume bytes, vehicle names or garage records are exported.
"""
import sys,os,json,struct,argparse
from pathlib import Path
def main():
 parser=argparse.ArgumentParser()
 parser.add_argument('programs',type=Path)
 parser.add_argument('game',type=Path)
 parser.add_argument('output',type=Path)
 args=parser.parse_args()
 checkout=Path(__file__).resolve().parents[1]
 sys.path.insert(0,str(checkout/'studio'))
 import portable as p,inventory as inv
 game,_,_=p.check_source(args.game)
 p.GAMES=['gt1','gt2','gt3','gt4']
 import materialize as m
 out=args.output.resolve()
 root=args.programs.resolve()
 import bench
 plan=bench.instructions(root,p.GAMES,print)
 os.chdir(game)
 cars={};paint=[]
 for title in p.GAMES:
  files={f.relative_to(game/'content').as_posix():[f.stat().st_size,p.hashfile(f)]
         for f in (game/'content'/title).rglob('*') if f.suffix in ('.ovi','.ovf') and '~' not in f.name}
  if p.matching_profile(title,files)[0]=='local inventory':raise ValueError('Only approved references can be indexed')
  inv.validate_index(game/'content',title,files)
 for h,n,t,file in m.cars():
  k,ty,v=next(m.records(file))
  r=m.R(v)
  assert k==h[0] and ty==b'acVO' and m.desc(r)==h
  cars[k]=inv.signature(v,r.i,h,n,t)
 for key in plan['paintOrder']:
  body=plan['instructions'][key][0]
  if body not in plan['paintTargets']:continue
  options=m.colors(next(m.records(Path('content',body[:3],body[:3],'cars',body+'.ovf')))[2],body)
  if len(options)==2:
   paint.append([key,body,[ord(x[1]) for x in options] if key.startswith('gt2') else [0,1]])
 assert len(paint)==173 and set(plan['instructions'])<=cars.keys()
 data=dict(format=1,original=p.ORIGINAL,worker=p.IMAGES['worker'][0],cars=cars,paint=paint,
           classic=inv.physics('gt2',m.records))
 raw=(json.dumps(data,sort_keys=True,indent=1)+'\n').encode()
 out.write_bytes(raw)
 print(len(cars),p.sha(raw))
if __name__=='__main__':main()
