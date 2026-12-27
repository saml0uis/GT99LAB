"""Version 1 authoring contract. No game or save writes in this module."""
from pathlib import Path
from collections import Counter
import hashlib,json,re
from fractions import Fraction
from compounds import GRADES,replace_tires,fitted
from portable import RT as ROOT
def must(test,message):
 if not test:raise ValueError(message)
def unique(pairs):
 obj={}
 for key,value in pairs:
  must(key not in obj,'Duplicate JSON key '+key)
  obj[key]=value
 return obj
def read(name):
 try:return json.loads((ROOT/name).read_text(encoding='utf-8-sig'),object_pairs_hook=unique)
 except ValueError as e:raise ValueError(f'{name} — {e}') from e
def checkfile(name,digest):
 must(hashlib.sha256(reference(name).read_bytes()).hexdigest()==digest,'Missing or changed reference '+name)
def fields(obj,required,optional='',where='configuration'):
 must(type(obj)==dict,where+' must be an object')
 needed=set(required.split())
 missing=needed-set(obj)
 extra=set(obj)-needed-set(optional.split())
 must(not missing and not extra,f'{where} — missing {sorted(missing)}, unknown {sorted(extra)}')
def integer(n,lo,hi,name):
 must(type(n)==int and lo<=n<=hi,f'{name} must be an integer in {lo}..{hi}')
def known_list(items,allowed,where):
 must(type(items)==list and len(items)>0,where+' needs at least one value')
 for value in items:must(type(value)==str and value in allowed,f'{where} — unknown value {value!r}')
 must(len(set(items))==len(items),where+' contains duplicates')
TYRE_CARS=read("tyre-cars.json")
def supports(k,grade):
 if k.get("measured"):return grade=="hard"
 return grade in TYRE_CARS.get(k['car'],{}).get('grades',[])
def exact_grade(obj,scope):
 if 'tires_exact' not in obj:return None
 grade=obj['tires_exact']
 must(type(grade)==str and grade in GRADES,scope+' — select a supported exact tyre compound')
 must('tires_max' not in obj,scope+' — clear the tyre cap or sports filter before choosing exact tyres')
 return grade
# Frozen GT99 0.9.3 base classes. Only an actual fitted recipe changes a road base into a racer.
from portable import reference,GAMES
CLASS_SHA,BODY_SHA={'gt1': ['1dd69f08e504c12c80ef7cee4049d2b3ee1bcc9b4ff0e0064e11dca9f03e0845', '0960d314a8a71424577882fa1c356a06725ed696ed7ac5879c6f57e141a74ac7'], 'gt2': ['6d5361b7a9de3124be27090a5d79af9f3a1219ddccec49da107f24f0eb130e3a', '88004922feca3bd0309d4dd3be13a39d06ea91a7a478ca1836ad92367200436e'], 'gt3': ['e15b664f0d5cd57167d8d3ecb33f00f75bf904d06bdb52f40452bd90072b0fe8', 'aaa3b8ce605c7da824101ae04b8e0e36bb10557d60f8875780376bc88486a3c4'], 'gt4': ['241ed1dc683db2e31145046260b155e3055b060de16df28c2a7b1c6b3e90e196', '2f14be61d7fea52ba81d5f1f37ccbb626e9da3de6e58d870fb3208045fb21540'], 'gt1-gt2': ['6665c183c944cb893384ff28afaac695d706d00ebac5dcbfa9a1a9cfd36c4740', '86943339d5578d940f52be940091b4f97c3413fec9e1e8f85f46a70582c165bd'], 'gt1-gt3': ['96f5c633a63bc36e0e07a26c68e903bc2e6480053d31fa5dacd0e7d974630298', '82fa14be169295942a9ca6bcec9f1ce60eb259bb55573ef8ed0ca622fdf08ad8'], 'gt1-gt4': ['8ef813276ad858c36b0b6af5f97da4ba7dd58cb3ae67966b08568bd19169a619', '478ddcc3bb4fc482a11b2257006d4f1ac269850920334ebbb70969471f9f4896'], 'gt2-gt3': ['6874a59905bedd6bedaaed5cd452e836c1816d2851d9e70e9ade1f149a631a60', '930da6b119d5a164fb05ec13dfbfe3e45d0483967567acff3f78ffa4886e210f'], 'gt2-gt4': ['35d1820773864ae5c00d13a2f524e6f42d90158344cf720a7cb408734cd22308', '08b0e636f0025957eccc747e2d92a59d7dc47fe500f59cc17c54bcdba972d6a9'], 'gt3-gt4': ['c3e44c2d69df30d0466b252d19857f73b19f339d60b8f7c010b9fdf44b8c591b', '98a055ba6e0909f4db4ed79d841d2ce57c1dd1022ca3c15057ccb1be56f421bc'], 'gt1-gt2-gt3': ['e46079885c1bfb9852a16c5a61ede5c74afb7c86db4b4cd4ef2e540dec2bace7', '1a84647435927d064899e31b55a518a50c194826f3a07e831324f1c63f28cc10'], 'gt1-gt2-gt4': ['87c6f170fd89fc6e3871ce904934c6d08eb77a92f0ae4b306252a15210b59d3b', '7e4904825ef67c928e2093a9d7f828c3df2bcee0accb2c0a17f0acfad8dfa794'], 'gt1-gt3-gt4': ['6af3d0fe6cfcae802757ac46a73165ae68b0636d5fae2cda89f9c76760b97fd6', '2e7f722bbe01b43f727aab729b37f41b26e4128ee35ffc77a8f286e0ecee1d98'], 'gt2-gt3-gt4': ['b3f2e413b7c42cb74c8d89044a84af13301d2700191047cc76039d655c996b48', 'abfa300ebf02210d9e72d458aa7f4102b0561aca230e625141fefebda5412158'], 'gt1-gt2-gt3-gt4': ['1ccfffb6053a3b77ef96c043b0ae99136b306cb7c27f22b956ee383ea9476ae3', 'dfe1f026332ac00390c1e152e7a3337f184cfea61b9f633e9565807c0192a420']}['-'.join(GAMES)]
from portable import CONTENT_HASHES
from pins import GT2_CLEAN,GT2_CLEAN_BODY
if CONTENT_HASHES.get('gt2')==GT2_CLEAN:
 BODY_SHA=GT2_CLEAN_BODY['-'.join(GAMES)]
from portable import ADAPTIVE
if ADAPTIVE:
 pins=read('proof.json')['files']
 CLASS_SHA=pins['rival-classes.json']
 BODY_SHA=pins['body-styles-v1.json']
checkfile('rival-classes.json',CLASS_SHA)
CLASSES=read('rival-classes.json')
checkfile('body-styles-v1.json',BODY_SHA)
BODY=read('body-styles-v1.json')['models']
must(set(BODY)==set(CLASSES),'Body catalogue does not match the measured models.')
BODY_SETS={s:frozenset(c for c,v in BODY.items() if v['style']==s) for s in {r['style'] for r in BODY.values()} if s}
BODY_SETS['Open top']=BODY_SETS.get('Convertible',frozenset())|BODY_SETS.get('Roadster',frozenset())
def body_ids(rule):
 # User-reviewed corrections travel with the filter. Never use a mutable local draft at race time.
 if 'body_v1' not in rule:
  must(not ('body_add' in rule or 'body_remove' in rule),'Body corrections require a style.')
  return None
 style=rule['body_v1']
 must(type(style)==str and style in BODY_SETS,'Choose a known body style.')
 ids=BODY_SETS[style]
 if 'body_add' in rule:
  known_list(rule['body_add'],BODY.keys()-ids,'Explicit reviewed body additions')
  ids=ids.union(rule['body_add'])
 if 'body_remove' in rule:
  known_list(rule['body_remove'],BODY_SETS[style],'Reviewed body exclusions')
  ids=ids.difference(rule['body_remove'])
 must(ids,'No models left for this body style.')
 if 'cars' in rule:known_list(rule['cars'],ids,'Clear incompatible car IDs for '+style)
 return ids
def body_ok(c,rule):
 if 'body_v1' not in rule:return True
 return (c in BODY_SETS.get(rule['body_v1'],()) or c in rule.get('body_add',())) and c not in rule.get('body_remove',())
def player_for_game(rule):
 ids=body_ids(rule)
 if ids is None:return rule
 if 'cars' in rule:ids=rule['cars']
 if rule.get('tuning')=='racing_modification':
  if 'cars' in rule:known_list(ids,RM,'RM requires supported road bases')
  ids=set(ids).intersection(RM)
 if rule.get('car_kind')=='road':
  must(any(CLASSES[c]=='road' for c in ids),'No Road models match this body.')
 if rule.get('car_kind')=='race':
  must(any(CLASSES[c]=='factory' or (c in RM and rule.get('tuning')!='none') for c in ids),'No Racing models match this body.')
 must(ids,'No supported RM model matches this body.')
 return dict({k:v for k,v in rule.items() if k not in ('body_v1','body_add','body_remove')},cars=sorted(ids))
def rival_state(car,fitted,ai):
 mode=ai.get('rival_class')
 if mode:
  if fitted:return mode=='race' and car in RM
  return CLASSES.get(car)==('factory' if mode=='race' else mode)
 if bool(fitted)!=bool(ai.get('rm_fitted')):return False
 if fitted and ai.get('rm_source','gt2') not in ('mixed',car[:3]):return False
 return not ai.get('rm_base_only') or car in RM
def kit_legal(k,ai):
  if 'tires_exact' in ai and not supports(k,ai['tires_exact']):return False
  if not body_ok(k['car'],ai) or not rival_state(k['car'],k.get('rm_fitted'),ai):return False
  if 'cars' in ai and k['car'] not in ai['cars']:return False
  if 'tires_max' in ai:
   tyres=[p.split('-')[1] for p in k['parts'] if p.split('-')[1] in ('TSP','THD','TMD','TSF','TSS','TSM','TDT')]
   if tyres!=['TSP']:return False
  return all(ai[u][0]<=k[u]<=ai[u][1] for u in ('ps','kg') if u in ai)
GRID_SIZES=(6,8,10,12,16)
def choose(ai,kits,grid=6,*,rank=None,validate_only=False,check_pins=False):
 must(type(grid)==int and grid in GRID_SIZES,'Grid must be one of '+', '.join(map(str,GRID_SIZES))+' total starters')
 count=grid-1
 if ai=={'override':False} and ai['override'] is False:return [],'V' if grid==6 else f'V{count:02d}'
 must(type(ai)==dict,'ai must be an object')
 must('tuning' not in ai and 'rm_required' not in ai,'Use ai.rm_fitted = true for converted GT1 or GT2 rivals.')
 fields(ai,'override target slots','ps kg cars tires_max tires_exact allow_duplicates rm_base_only rm_fitted rm_source rival_class body_v1 body_add body_remove','ai')
 body_ids(ai)
 if 'rival_class' in ai:
  must(ai['rival_class'] in ('race','factory','road'),'Choose Racing, Factory or Road for ai.rival_class.')
  must(not ai.get('rm_fitted') and not ai.get('rm_base_only') and 'rm_source' not in ai,'Choose one opponent class. Clear the separate RM filters.')
 grade=exact_grade(ai,'Opponents')
 must(type(ai.get('rm_fitted',False))==bool,'ai.rm_fitted must be true or false')
 must('rm_source' not in ai or ai.get('rm_fitted'),'ai.rm_source requires fitted RM')
 source=ai.get('rm_source','gt2')
 must(source in ('gt1','gt2','mixed'),'ai.rm_source must be gt1, gt2 or mixed')
 if ai.get('rm_fitted'):
  must(not ai.get('rm_base_only'),'Choose either fitted RM or road models only.')
  must('tires_max' not in ai,'Fitted RM setups have no verified TSP tyres. Clear the AI sports tyre requirement.')
  if 'cars' in ai:known_list(ai['cars'],{k['car'] for k in kits if k.get('rm_fitted') and source in ('mixed',k['car'][:3])},'ai.cars needs measured RM setups from the selected source')
 must(type(ai.get('rm_base_only',False))==bool,'ai.rm_base_only must be true or false')
 must(ai['override'] is True,'Use exactly {"override":false} for vanilla AI')
 active=[u for u in ('ps','kg') if u in ai]
 must(active,'Choose a power limit, a weight limit or both for opponents')
 fields(ai['target'],' '.join(active),where='ai.target')
 for u in active:
  bounds=ai[u]
  must(type(bounds)==list and len(bounds)==2,'ai.'+u+' requires [minimum,maximum]')
  lo,hi=bounds
  integer(lo,1,99999,'AI '+u+' minimum')
  integer(hi,lo,99999,'AI '+u+' maximum')
  integer(ai['target'][u],lo,hi,'AI preferred '+u)
 slots=ai['slots']
 must(type(slots)==list and len(slots)==count,f'Grid of {grid} needs {count} AI slots, each a kit ID or null')
 if 'cars' in ai:known_list(ai['cars'],{k['car'] for k in kits if rival_state(k['car'],k.get('rm_fitted'),ai)},'ai.cars (measured cars in selected class)')
 if ai.get('rm_base_only') and 'cars' in ai:known_list(ai['cars'],RM,'Select supported GT1/GT2 road bases in ai.cars')
 if 'tires_max' in ai:must(ai['tires_max']=='sports','AI tyre filter only verifies explicit sports kits')
 def legal(k):return kit_legal(k,ai)
 def distance(k):
  return sum(Fraction(abs(k[u]-ai['target'][u]),ai['target'][u]) for u in ('ps','kg') if u in ai),k['id']
 ids={k['id']:idx for idx,k in enumerate(kits)}
 repeat=ai.get('allow_duplicates',False)
 must(type(repeat)==bool,'ai.allow_duplicates must be true or false')
 used=Counter()
 for i,key in enumerate(slots,1):
  if key is None:continue
  must(type(key)==str and key in ids,f'Unknown kit in AI slot {i} — {key!r}')
  k=kits[ids[key]]
  must(body_ok(k['car'],ai),f'AI slot {i} conflicts with the selected body style. Unpin {key} or change style.')
  if grade:must(supports(k,grade),f'AI slot {i} — no matching {GRADES[grade][0]} tyres for {key}')
  if ai.get("rival_class"):must(rival_state(k["car"],k.get("rm_fitted"),ai),f"AI slot {i} is outside the selected class. Unpin {key} or change class.")
  must(legal(k),f'AI slot {i} violates limits — {key}, {k["ps"]} PS, {k["kg"]} kg')
  must(repeat or k['car'] not in used,f"AI slot {i} repeats pinned car {k['car']}. Unpin it or enable Allow duplicate opponents.")
  used[k['car']]+=1
 if validate_only:return
 if check_pins:
  result=[kits[ids[key]]for key in slots]
  if grade:result=[replace_tires(k,grade) for k in result]
  return [dict(k,front=fitted(k),rear=fitted(k)) for k in result],''
 pool=sorted((k for k in kits if legal(k) and (repeat or k['car'] not in used)),key=rank or distance)
 if grade and None in slots and not pool:
  must(any(legal(k) for k in kits),'No legal measured rival with '+GRADES[grade][0]+' tyres inside the selected limits.')
 result=[]
 for key in slots:
  if key is not None:k=kits[ids[key]]
  else:
   # The stable target sort breaks ties among the least represented models.
   if repeat:
    must(pool,'No legal measured rival. Allowing duplicates never relaxes AI limits.')
    k=min(pool,key=lambda row:used[row['car']])
   else:k=next((row for row in pool if row['car'] not in used),None)
   must(k is not None,f'Cannot fill {count} distinct rivals for {grid} starters. Only {len(used)} eligible cars. Reduce the grid, broaden the AI filters or enable Allow duplicate opponents if any car qualifies.')
   used[k['car']]+=1
  result.append(k)
 prefix=''
 if grade:
  prefix=chr(65+list(GRADES).index(grade))
  result=[dict(replace_tires(k,grade),front=grade,rear=grade) for k in result]
 return result,prefix+''.join(f'{ids[k["id"]]:03d}' for k in result)
RM = read("rm.json")
KIT_COUNT = len(read("kits.json")) + len(read("rm-setups.json"))
def player_rules(obj,known,tags,countries):
 must(type(obj)==dict,'player must be an object')
 grade=exact_grade(obj,'Player')
 if grade:
  yield 'rule\ttyres_fitted\t'+str(list(GRADES).index(grade)+1)
  obj={k:v for k,v in obj.items() if k!='tires_exact'}
 enums={'car_kind':('road','race'),'drivetrain':('FF','FR','MR','4WD'),'aspiration':('na','turbo'),'tires_max':('normal','sports'),'tuning':('none','racing_modification')}
 lists={'cars':known,'tags':tags,'not_tags':tags,'countries':countries}
 if obj.get('tuning')=='racing_modification':
  must('car_kind' not in obj,'Racing Modification Required uses converted road cars. Set Car class to Any.')
  if 'cars' in obj:known_list(obj['cars'],RM,'RM requires supported GT1/GT2 road bases in player.cars')
  obj=dict(obj,cars=obj.get('cars',list(RM)))
  yield 'rule\trm_converted\t1'
 for key in sorted(obj):
  v=obj[key]
  if key in lists:
   known_list(v,lists[key],'player.'+key)
   v='\t'.join(v)
  elif key in ('power_min','power_max','weight_min_kg','weight_max_kg','length_max_mm','year_min','year_max'):
   integer(v,1,99999,'player.'+key)
  else:must(key in enums and v in enums[key],f'Unsupported player rule {key} = {v!r}')
  yield f'rule\t{key}\t{v}'
 for lo,hi in [('power_min','power_max'),('weight_min_kg','weight_max_kg'),('year_min','year_max')]:
  must(obj.get(lo,1)<=obj.get(hi,99999),'Contradictory player limits '+lo+' / '+hi)
 must(not set(obj.get('tags',[])).intersection(obj.get('not_tags',[])),'Conflicting player theme tags')
def compile_pack(pack,proof,kits,pages=None,chooser=choose):
 fields(pack,'version events')
 integer(pack['version'],1,1,'version')
 events=pack['events']
 must(type(events)==list and 1<=len(events)<=12,'Use 1–12 events in this proof')
 stock=(ROOT/'stock/league-events.tsv').read_bytes()
 checkfile('stock/league-events.tsv',proof['files']['stock/league-events.tsv'])
 lines=stock.decode().splitlines()
 tags={l.split('\t')[1] for l in lines if l.startswith('tag\t')}
 countries={s for l in lines if l.startswith('rule\tcountries\t') for s in l.split('\t')[2:]}
 known=set(proof['installed'])
 courses=set(proof['tracks'])
 must(len(kits)==KIT_COUNT and len({k['id'] for k in kits})==len(kits),'Wrong measured kit library')
 rows=[];routes={};fields_by_id={};sizes={};cars=set();tracks=set()
 for i,e in enumerate(events,1):
  fields(e,'id name player ai rounds pays prize','requires_win bonus level pace part_tier grid',f'event {i}')
  key=e['id']
  must(type(key)==str and re.fullmatch('gtl-event-custom-[a-z0-9-]{1,47}',key),f'Invalid custom ID in event {i}')
  must(key not in routes,'Duplicate event '+key)
  try:
   name=e['name']
   must(type(name)==str and re.fullmatch('[ -~]{1,48}',name) and name==name.strip(),'Use a printable ASCII name with no outer whitespace, 1–48 characters')
   rows.append('\nevent\t'+key[10:]+'\t'+name+'\topen\t'+(pages[key] if pages else 'Sprints'))
   rounds=e['rounds']
   must(type(rounds)==list and 1<=len(rounds)<=10,'Require 1–10 rounds')
   if 'requires_win' in e:
    prev=e['requires_win']
    must(type(prev)==str and prev in sizes,'requires_win must name an earlier event in this pack')
    must(sizes[prev]==1 and len(rounds)==1,'Only a single race may gate another single race in v1')
    rows+=['rule\trequires_win\t'+prev,'rule\trequires_place\t1']
   sizes[key]=len(rounds)
   player=player_for_game(e['player'])
   rows.extend(player_rules(player,known,tags,countries))
   if e['player'].get('tuning')=='racing_modification':
    for base in e['player'].get('cars',RM):
     for cid in (base,RM[base]['body']):
      must(cid in known,'Missing conversion ID '+cid)

   cars.update(player.get('cars',[]))
   level=e.get('level','b');tier=e.get('part_tier',0);pace=e.get('pace',[113,124])
   must(level in ('b','a','ic','ib','ia','s'),'Unsupported AI level')
   if e['prize'] is not None or 'part_tier' in e:
    integer(tier,0,5,'part_tier')
    rows.append(f'part-tier\t{tier}')
   must(type(pace)==list and len(pace)==2 and all(type(x) in (int,float) and 1<=x<=999 and round(x,2)==x for x in pace) and pace[0]<=pace[1],'pace requires [fast, slow] seconds')
   grid=e.get('grid',6)
   rows.extend([f'grid\t{grid}','level\t'+level,'apart','pace\t'+str(pace[0])+'\t'+str(pace[1])])
   for r in rounds:
    fields(r,'track laps',where='round')
    track=r['track']
    must(type(track)==str and track in courses,'Unknown track '+str(track))
    tracks.add(track)
    integer(r['laps'],1,255,'laps')
    rows.append(f'race\t{r["laps"]}\t{track}')
   pays=e['pays']
   must(type(pays)==list and len(pays)==6,'pays needs places 1 to 6')
   for n in pays:integer(n,0,500000,'payout')
   rows.append('pays\t'+'\t'.join(map(str,pays)))
   if len(rounds)>1:
    integer(e.get('bonus'),1,500000,'multi-round championship bonus')
    rows.append('title\t'+str(e['bonus']))
   else:must('bonus' not in e,'bonus requires multiple rounds')
   if e['prize'] is not None:
    must(type(e['prize'])==str and e['prize'] in known,'Unknown prize '+str(e['prize']))
    cars.add(e['prize'])
    rows.append('prize\t'+e['prize'])
   picked,routes[key]=chooser(e['ai'],kits,grid)
   fields_by_id[key]=picked
   cars.update(k['car'] for k in picked)
  except ValueError as err:raise ValueError(key+' — '+str(err)) from err
 for car in sorted(cars):
  p=f'content/{car[:3]}/{car[:3]}/cars/{car}.ovf'
  must(reference(p).is_file(),'Missing car '+car)
  if car in proof['cars']:checkfile(p,proof['cars'][car])
 for track in tracks:must(reference(f'content/{track[:3]}/{track[:3]}/courses/{track}.ovf').is_file(),'Missing course '+track)
 return stock+('\n'.join(rows)+'\n').encode('ascii'),routes,fields_by_id

