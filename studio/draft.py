from portable import RT,APP,insist as need,write
import json,secrets
import gzip
blob=gzip.decompress((RT/'workshop.js.gz').read_bytes()).decode('utf8')
cars={x['id']:x for x in json.loads(blob.split('=',1)[1].strip().removesuffix(';'))['cars']}
def gears(host,a):
    count={630:6,818:5}[host]
    need(len(a)==9 and all(type(x)==int for x in a),'Invalid ratio list')
    need(all(200<=g<=8000 for g in a[:count+1]),'Invalid ratio')
    need(all(g==65535 for g in a[count+1:8]) and 1000<=a[8]<=8000,'Invalid unused slot or final drive')
    need(all(x>y for x,y in zip(a[1:count],a[2:count+1])),'Gear order')
    return count
NSX='gt2-hnsrn'
CAST='gt2-h2cnr'
PEU='gt4-peug0014'
slots=('engine','gearbox','drivetrain','suspension','brakes','aero','tyres')
cases={(NSX,NSX):'road',(CAST,NSX):'motor',(NSX,CAST):'boxsame',(NSX,PEU):'boxcross',(CAST,PEU):'end2'}
def ref(key):
    c=cars[key]
    return dict(id=key,source=c['source'],sha256=c['sha256'])
def exact(x,keys):
    need(type(x)==dict and set(x)==set(keys),'Unexpected or missing recipe fields')
def same(a,b):
    return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)
def record(v):
    exact(v,['id','source','sha256'])
    k=v['id']
    need(type(k)==str and k in cars and same(v,ref(k)),'Missing or changed donor/recipient: '+str(k)+'. Choose a new donor in a separate draft.')
    return k
def checked(a,lo,hi):
    need(type(a)==int and lo<=a<=hi,'Parameter outside accepted range')
    return a
def compile_plan(r,verify=True,*,legacy=True):
    exact(r,['schema','build','name','recipient','owner','components','widthsMm','calibration','plan'])
    need(r['schema']=='gt99-plus-draft/1' and r['build']=='0.9.3','Unknown recipe or game version')
    need(type(r['name'])==str and 0<len(r['name'].strip())<=70 and r['name'].isprintable(),'Use a printable name of 1–70 characters')
    model=record(r['recipient'])
    need(r['owner'] is None,'Owned-car recipes are unavailable in this draft build')
    # RC1 signed off on this exact warning in its exported plan.
    problems=['Draft only. No game or garage changes are available in Hybrid Workshop.'] if legacy else []
    exact(r['components'],slots)
    chosen={}
    for k,v in r['components'].items():
        if v in ('keep','stock'):
            chosen[k]=model
        else:
            chosen[k]=record(v)
            if k not in ('engine','gearbox'):
                problems.append(k.capitalize()+': no approved donor operation in the Workshop runner.')
    engine,gear=chosen['engine'],chosen['gearbox']
    curve=engine==PEU and model==NSX
    motor=CAST if curve else engine
    case=cases.get((motor,gear)) if model==NSX else None
    if not case:problems.append('No verified native engine and gearbox combination for these IDs.')
    widths=r['widthsMm']
    wide=False
    if widths is not None:
        need(model==NSX and type(widths)==list and len(widths)==2 and r['components']['tyres'] in ('keep','stock'),'Width override requires NSX recipient tyres')
        for i,w in enumerate(widths):
            need(checked(w,215+30*i,235+30*i)%10==5,'Widths use 10 mm increments')
        wide=widths==[235,265]
        if not wide and widths!=[215,245]:problems.append('Only the measured 235/265 mm pair or stock 215/245 mm is supported.')
    if (wide or curve) and case!='end2':problems.append('The experimental configuration requires Castrol row 177 and the 905 calibration on GT2 host 630.')
    gearbox=cars[gear].get('native')
    host=({NSX:818,CAST:630,PEU:630}.get(gear) if model==NSX else None)
    expected=None
    if case and any(not cars.get(k,{}).get('native') for k in (model,motor,gear,engine)):
        problems.append('The installed car or donor lacks its verified native calibration. Draft only.')
    if not gearbox:host=None
    if host:
        expected=gearbox['reverse_and_seven_raw']+[gearbox['final_raw']]
        need(gears(host,expected)==gearbox['count'],'Catalogue gear count')
    calibration=r['calibration']
    if calibration is not None:
        need(host and type(calibration)==list and len(calibration)==9 and all(type(x)==int for x in calibration),'Invalid calibration')
        gears(host,calibration)
        if calibration!=expected:problems.append('Custom ratios are draft only. Only the measured calibration has previous evidence.')
    ratios=expected if calibration is None else calibration
    if not host:problems.append('No verified gearbox host row for this pairing.')
    plan=dict(resolved=chosen,nativeEngineRow=({NSX:228,CAST:177}.get(motor) if model==NSX else None),
        gearboxHostRow=host,activeGears=gearbox['count'] if host else None,reverseForward7FinalMilli=ratios,
        runtimeCurve=PEU if curve else None,runtimeWidthsMm=widths if wide else None,blocked=problems)
    if verify:need(same(plan,r['plan']),'Plan differs from validated recipe. Check row, gear count, ratios, source and runtime settings.')
    return plan,case

