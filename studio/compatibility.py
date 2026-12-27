"""Explicit local pack adaptation. Never edit an imported document or infer a part swap."""
from portable import APP,GAMES,read
import engine as e, measured as m, json,copy
from contract import must,kit_legal,unique
groups=read(APP/'studio/labels.json')
cars=e.BYID
tracks={t['id']:t for t in e.TRACKS}
def refs(pack):
 for i,event in enumerate(pack['events']):
  for j,r in enumerate(event['rounds']):yield i,'rounds',j,'track','track',r['track']
  if event.get('prize') is not None:yield i,'prize',None,None,'car',event['prize']
  for parent in ('player','ai'):
   for k in ['cars','body_add','body_remove']+(['slots'] if parent=='ai' else []):
    for j,id in enumerate(event[parent].get(k,[])):
     if id is not None:yield i,parent,k,j,('kit' if k=='slots' else 'car'),id
def problems(pack):
 kits={k['id'] for k in e.KITS+m.library()}
 for i,a,b,c,t,v in refs(pack):
  must(type(v)==str,'Invalid ID in event '+str(i+1))
  if (v in tracks if t=='track' else v in cars if t=='car' else v in kits or v in m.ext.BY_ID):continue
  path='/'.join(str(s) for s in [i,a,b,c] if s is not None)
  yield path,(i,a,b,c,t,v)
def unavailable(pack):
 return sorted({r.get('car') for ev in pack['events'] for r in ev['ai'].get('resolved',{}).get('slots',[]) if r.get('car') not in cars})
def strict(pack):
 missing=[x[-1] for _,x in problems(pack) if x[4]!='kit']+unavailable(pack)
 # Unknown fitted IDs may be portable measurements and still require native verification.
 if missing:raise ValueError('Missing content: '+', '.join(dict.fromkeys(missing))[:600]+'. Use Review missing IDs to make a separate copy.')
 for ev in pack['events']:
  for key in ev['ai'].get('slots',[]):
   if key and key[:3] in ['gt1','gt2','gt3','gt4'] and key[:3] not in GAMES:
    raise ValueError('Missing pinned opponent '+key+'. Use Review missing IDs.')
def choices(t,v,event,slot):
 if t=='kit':
  ai=event['ai']
  snap=ai.get('resolved',{}).get('slots',[])
  hint=snap[slot].get('car') if slot<len(snap) else None
  if not hint and v.startswith('gt'):hint=v.rsplit('-',1)[0]
  matches=next((set(g) for g in groups['car'] if hint in g),set())
  try:
   raw=m.core(ai)
   kits=e.KITS+m.library()+m.ext.candidates(raw,m.score,lambda k:k)
   opts=[k for k in kits if kit_legal(k,raw)]
   opts.sort(key=lambda k:(k['car'] not in matches,m.score(raw,k['ps'],k['kg']),k['id']))
   return [[k['id'],(cars[k['car']]['name'] or k['car'])+f" / {k['ps']} PS / {k['kg']} kg",k['car'] in matches] for k in opts]
  except (KeyError,ValueError,TypeError):return []
 pool=tracks if t=='track' else cars
 matches=next((set(g) for g in groups[t] if v in g),set())
 def label(k):
  r=pool[k]
  return str(r['name'] or k)+(' / '+str(r['meters'])+' m' if t=='track' and r.get('meters') else '')
 return [[k,label(k),k in matches] for k in sorted(pool,key=lambda k:(k not in matches,label(k),k)) if t=='track' or (pool[k].get('stock_ps') or pool[k].get('rated_ps') or 0)>0]
def review(d,finish):
 pack=json.loads(d['text'].lstrip('\ufeff'),object_pairs_hook=unique)
 e.shape(pack)
 missing=dict(problems(pack))
 must(len(missing)<=100,'Review at most 100 missing references per pack.')
 selected=d.get('choices',{})
 must(type(selected)==dict and set(selected)<=set(missing),'Unexpected replacement path')
 frozen=unavailable(pack)
 if finish:must(set(selected)==set(missing) and d.get('confirm') is True,'Confirm all missing IDs and grid recalculation.')
 changes=[];lists={}
 # Allowlist replacements affect which opponents can be offered.
 for path,(i,a,b,c,t,v) in sorted(missing.items(),key=lambda pair:pair[1][4]=='kit'):
  ev=pack['events'][i]
  group=path if t=='kit' else t+'/'+v
  if group not in lists:lists[group]=choices(t,v,ev,c)
  if path in selected:
   value=selected[path]
   must(any(row[0]==value for row in lists[group]),'Ineligible replacement for '+path+'. Review the updated choices.')
   if b is None:ev[a]=value
   else:ev[a][b][c]=value
  changes.append(dict(path=path,label=ev['name']+' / '+path,old=v,group=group))
 if not finish:return dict(changes=changes,lists=lists,frozen=frozen,games=GAMES)
 for event in pack['events']:
  ai=event['ai']
  if ai.get('override'):
   ai.pop('resolved',None)
   ai['solver']=1
   ai['resolved']=m.calculate(ai,event.get('grid',6),e.KITS)['resolved']
 result=e.combine([pack])
 e.verify_paints(result[3])
 e.verify_rm([pack])
 return pack

