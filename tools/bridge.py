"""Rebuild only our own x64 helpers with the local VS x64 Developer Tools."""
import json, tempfile, struct, subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1]
base=0x3673000
events={1:0x12a67c6,2:0x12aa6e1,3:0x12ab97b,4:0x12a6872,5:0x12aa830,
 6:0x131439c,7:0x1314e49,8:0x1329a88,9:0x130f53d,10:0x13158b9,11:0x1315c14,12:0x1315ce5}
def assemble(ml,name,addr,targets):
 with tempfile.TemporaryDirectory() as tmp:
  subprocess.run([ml,'/nologo','/c',str(root/'native'/(name+'.asm'))],cwd=tmp,check=True)
  obj=(Path(tmp)/(name+'.obj')).read_bytes()
 n,j=struct.unpack_from('<II',obj,36)
 if obj[20:25]!=b'.text' or obj[52:54]!=bytes(2):raise ValueError('Object layout')
 data=bytearray(obj[j:j+n])
 for tag,target in targets.items():
  needle=bytes([tag])*4
  if needle not in data:raise ValueError('Unresolved symbol')
  while needle in data:
   i=data.index(needle)
   struct.pack_into('<i',data,i,target-addr-i-4)
 return data.hex()
def build(ml):
 channel=assemble(ml,'channel',base+0x3000,{161:0x3648748,162:0x3648458,165:0x3648428})
 player=assemble(ml,'player',base+0x1000,{163:0x168d080,164:base+0x4000+42*32,166:base+0x2000,167:base+0x2100})
 return json.dumps(dict(events=events,channel=channel,player=player),separators=(',',':')).encode()
