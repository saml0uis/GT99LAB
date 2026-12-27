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

from evaluator import evaluate
