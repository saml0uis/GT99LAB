"""One standalone, data-only compiled pack. No setup bytes or paths on the wire."""
import adaptive,engine as e,portable as p,struct,json
from contract import must,checkfile
from compounds import fitted

def compile_player(pack):
    p.assert_current()
    _,table,_,grids=e.combine([pack])
    e.verify_paints(grids)
    slots=[k for rows in grids.values() for k in rows]
    e.measured.validate_sources(slots)
    native=e.measured.native
    # Reuse the playtest's strict slot limits and checked template.
    native.build(grids,e.measured.DB)
    must('gt2' in p.GAMES,'Player requires installed GT2 career content.')
    playback=dict(version=1,target="gt99-windows-0.9.3",indexes={},cars={},courses={},events=[])
    tsv=table[len(e.STOCK):].decode('ascii').splitlines()
    # Persist expanded allowlists and native-only rules alongside editable source.
    rules={}
    ids=set()
    for line in tsv:
        cols=line.split('\t')
        if cols[0]=='event':
            current=rules['gtl-event-'+cols[1]]=[]
        if cols[0]=='rule' and cols[1] not in ('requires_win','requires_place'):
            current.append(dict(key=cols[1],values=cols[2:]))
        if cols[:2]==['rule','cars']:
            ids.update(cols[2:])
            if any(x=='rule\trm_converted\t1' for x in tsv):
                ids.update(e.RM[c]['body'] for c in cols[2:] if c in e.RM)
        if cols[0] in ('race','prize'):ids.add(cols[-1])
    paint={a:(b,codes) for a,b,codes in adaptive.reference()['paint']}
    for ev in pack['events']:
        rows=grids[ev['id']]
        event=dict(id=ev['id'],rules=rules[ev['id']],mode='fitted' if rows else 'native',slots=[])
        playback['events'].append(event)
        for k in rows:
            c=k['car']
            body=k.get('body',c)
            ids.update([c,body])
            selector=front=rear=0
            if k.get('rm_fitted'):
                raw=bytes.fromhex(e.measured.DB['models'][c]['rm_template'] if k.get('measured') else native.LEGACY[c]['setup'])
                selector=struct.unpack_from('<H',raw,28)[0]
                front,rear=raw[82:84]
                paints=paint.get(c,(None,[]))[1]
            else:
                opts=native.PAINTS.get(c,{}).get('options',[])
                paints=[ord(x[1]) for x in opts] if c.startswith('gt2-') else list(range(len(opts)))
            event['slots'].append(dict(car=c,body=body,ps=k['ps'],kg=k['kg'],aero=k.get('aero',[0,0]),
                 conversion=dict(selector=selector,front=front,rear=rear),paints=paints,tyres=fitted(k),parts=k['parts']))
    for game in sorted({'gt2'}|{c[:3] for c in ids}):
        key=f'{game}/{game}/index.ovi'
        checkfile('content/'+key,p.ASSETS[key][1])
        playback['indexes'][game]=p.ASSETS[key][1]
    for c in sorted(ids):
        for group in ('cars','courses'):
            key=f'{c[:3]}/{c[:3]}/{group}/{c}.ovf'
            if key in p.ASSETS:
                checkfile('content/'+key,p.ASSETS[key][1])
                playback[group][c]=p.ASSETS[key][1]
    result=dict(pack,playback=playback)
    canonical=json.dumps(result,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
    playback['sha256']=p.sha(canonical.encode('ascii'))
    data=json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    must(len(data.encode('utf8'))<=2000000,'Pack exceeds 2 MB. Split it into smaller packs.')
    return dict(text=data)
