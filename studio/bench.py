"""Rebuild fitted kit indices from project observations for installed titles only."""
import json,lzma,hashlib,struct
from pins import TABLES
def table(root,name):
    file=root/'benchmarks'/(name+'.xz')
    raw=lzma.decompress(file.read_bytes(),memlimit=64*2**20)
    if hashlib.sha256(raw).hexdigest()!=TABLES[name]:
        raise ValueError('Changed benchmark table '+name)
    return list(map(json.loads,raw.splitlines()))

def instructions(root,games,note):
    index,=table(root,'index')
    if index['format']!=1:raise ValueError('Unknown measurement format')
    commands=[];fixed=[];compounds={};targets=[];order=[]
    for g in games:
        head,*rows=table(root,g)
        commands.extend(rows)
        fixed.extend(head['fixed'])
        compounds.update(head['compounds'])
        targets.extend(head['paintTargets'])
        order.extend(head['paintOrder'])
        note(f"{g.upper()}  {len(rows):,} reference models / {sum(len(row[7]) for row in rows):,} reference builds")
    return dict(instructions={key:rec for _,key,*rec in sorted(commands)},seed=index['seed'],
        serials=index['serials'],legacy=[item for i,item in sorted(fixed) if i<703],
        converted=[item for i,item in sorted(fixed) if i>=703],compounds=compounds,
        paintTargets=targets,paintOrder=[k for i,k in sorted(order)])

def selector(values):
    if not values:return None
    # Neither native helper sees the other fields. The game's constructor
    # supplies the actual setup from the base car and selected serials.
    component,front,rear=values
    data=bytearray(132)
    struct.pack_into('<H',data,28,component)
    data[82:84]=bytes([front,rear])
    return data.hex()

