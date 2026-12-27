"""Build a frozen inference layer from the measured GT99 stock catalogue. Python 3.10+."""
from pathlib import Path
import collections,csv,json,re,hashlib,unicodedata
BASE=Path(__file__).resolve().parent
styles=dict(s='Saloon / sedan',h='Hatchback',c='Coupe',w='Wagon / estate',v='Convertible',r='Roadster',u='SUV',p='Pickup',m='Van / MPV',o='Other')
# Known trim and dimension references. These are supporting sources, not manufacturer approval of game records.
sources={
 'Civic':'https://global.honda/en/newsroom/worldnews/1997/4970822b.html',
 'Accord':'https://global.honda/en/newsroom/news/2002/4021010-accord-eng.html',
 'Integra':'https://global.honda/jp/news/1995/4950824.html',
 'Autech':'https://www.nissan-global.com/EN/HERITAGE_COLLECTION/342_skyline_gt-r_autech.html',
 'GTS4':'https://www.nissan-global.com/EN/HERITAGE_COLLECTION/459_skyline_autech_version.html',
 'TypeM':'https://www.nissan-global.com/EN/HERITAGE_COLLECTION/Skyline_GTS-t_TypeM.html',
 'E36':'https://www.bmwgroup-classic.com/en/models/bmw-classics/product-description-page.ad-464-10.bmw-328i-e36.html',
 '328i':'https://bmwpost.ru/forum/manuals/E46_202000Manual-3Sedan.pdf#page=173',
 'R34':'https://toyota.jp/ucar/catalog/brand-NISSAN/car-SKYLINE/199805/1501417/',
 'Viper':'https://www.motortrend.com/features/dodge-viper-history-generations-models',
 '328Ci':'https://www.bmwgroup-classic.com/en/models/bmw-classics/product-description-page.ad-627-1.bmw-328ci-coupe-e46.html',
 'Prius':'https://global.toyota/en/prius20th/evolution/',
 'Impreza':'https://www.subaru.co.jp/news/archives/99_7_9/09_06.htm/',
 'RA':'https://www.type-ra.com/timeline.htm',
}
def norm(s):
 return ' '.join(unicodedata.normalize('NFKD',s or '').encode('ascii','ignore').decode().lower().split())
# Rules are scoped to this content version. Earlier trim rules take priority over broader lines.
rules=[]
def add(makers,**kw):
 for style,rx in kw.items():rules.append((makers.split('|'),style,re.compile(rx)))
add('Honda|Acura|Spoon|Mugen',r=r'beat|s2000|s[568]00\b|del[ -]?sol',c=r'nsx|cr-?x|prelude|rsx|cl 3\.2|hsc',s=r'accord (sir-t|euro-r|type r)|dn-x',h=r'civic (3 ?door|sir-ii|type[ -]?r|1500 3door)|city turbo|fit\b|logo ts|today g|insight|z act',m=r'odyssey|life step van',u=r'element|z turbo')
add('Nissan|NISMO|Mine\'s',s=r'bluebird 1600|primera|sunny|g20|skyline (1500deluxe|2000gt-b)|blitz er34',v='varietta',h=r'march|micra|mm-r cup|pulsar|gti-r|pao',w=r'stagea',c=r'gt-?r|skyline (gt\b|jgtc|\(jgtc\)|gts-r|hard top|turbo rs-x|280 type mr)|(?:32|33)gts25|gts25|gts-t|240rs|240zg|sileighty|silvia|[12][084]0sx|r33 gt\b|270r|400r|r390|fairlady|300zx|350z|240z|carbonr|pitwork z|stream z|\bz (2by2|2seater|ver\.s|concept)|r30 silhouette',m=r'cube',o=r'r89c|r92cp')
add('Toyota|TRD|TOM\'S|Lexus',p='tacoma',w='caldina|sport cross',o=r'88c-v|7 race car|motor triathlon',h='corolla rally|runx|starlet|vitz|yaris|voltz|will vs',u=r'\brsc\b',r='mr spider|mr-s|mr2 spyder',v='sc430',c=r'2000gt|supra|celica|mr2|levin|trueno|soarer|gt-one|sports 800|sera|t020|t111|xyr|\bsc ?[34]00',s=r'altezza|exiv|aristo|carina ed|chaser|mark ii|\bgs ?[34]00|is ?[23]00|lexus is\b')
add('Mazda',r='mx-?5|miata|roadster',c='rx-?[78]|cosmo|110s|az-1',s=r'mazdaspeed 6|mazda6 touring|protege$',h=r'demio|mazda6 5-door|kusabi',u='mx-crossport',o='787b')
add('Mitsubishi|Mine\'s',c=r'gto|3000gt|fto|eclipse|mirage asti|starion|hsr-ii|lancer 1600',w='legnum',s=r'lancer|galant',h=r'colt|minica|mirage cyborg|cz-3|mitsubishi i\b',u='airtrek|pajero')
add('Subaru',c=r'svx|22b|impreza.*(?:type ?r\b|wrx-r)',w=r'legacy.*wg|impreza.*wg',s=r'legacy (b4|sd)|impreza.*(?:type ?ra|sd |sedan|prodrive|wrx|super touring)',u='forester',h='vivio|pleo')
add('BMW',c=r'\dci|m3\b|mclaren',h='120i|120d|323ti',s=r'320i|330i|528i|740i|m5\b|2002 turbo',r='z4',o='v12 lmr')
add('Audi',w='avant|rs 4',s=r'\ba4\b|rs 6|\bs4\b',h=r'\ba[23]\b|\bs3\b',u='pikes peak',o='auto union|r8 race',c='tt|quattro')
add('Mercedes-Benz',h=r'a ?160',s=r'190 e|c 43|e 55',r=r'sl ?[56]|slk',c=r'clk|cl ?600|slr',o='sauber')
add('Volkswagen',h='golf|lupo|polo|new beetle|hpa motorsports',s='bora',c='w12 nardo')
add('Alfa Romeo',h='145|147',s='155|156|166',r='spider',c=r'gtv|giulia sprint|\bgt 3')
add('Fiat',h='panda|punto|500 .*98',r='barchetta')
add('Lancia',h=r'delta|\by 1',c='stratos')
add('Peugeot',v='206cc',h=r'106|205|206|306|307',o='905 race|pescarolo')
add('Renault',h=r'clio|5 .*turbo|laguna',m='espace|avantime')
add('Citroen',h=r'c3|c5|saxo|xantia|xsara')
add('Opel|Vauxhall',c=r'ca[lr]ibra|tigra|astra touring',h=r'astra sri|corsa',r='speedster|vx220')
add('Dodge|Chrysler',r=r'viper (rt/10|srt10)|prowler',p='ram 1500',c=r'viper gt|avenger|challenger|charger|crossfire',s='intrepid|stratus|srt4|300c')
add('Chevrolet',p='silverado|ssr',c='camaro|corvette|chevelle')
add('Ford|Ford Australia|Tickford',p='f-150',h=r'focus|escort rally|\bka\b',s='taurus|falcon',c=r'cougar|mustang|puma|rs200|saleen|\bgt(?:40|90)?\b',v='model t tourer')
add('Lotus',s='carlton',c=r'elise gt1|esprit|europa',r='elan|elise')
add('TVR',r='griffith|chimaera|tamora|v8s|tuscan',c='cerbera|speed 12|t350c')
add('Shelby',c=r'gt350|gt500|mustang',r='cobra|series 1')
add('MG Rover',r=r'mgf|mg tf')
add('Suzuki',r=r'capcino|cappuccino',h=r'alto|kei |selvo|wagon r|mr wagon|cultus',u='escudo',o='gsx-r')
add('Daihatsu',r='copen',p='midget',h='cuore|mira|move|sirion|storia',u='terios')
add('Jaguar',c='xj220|xjr15|xkr|xk8|e-type',s='xj sport|xjr vehicle|s-type',o='xjr-9')
add('Tommykaira',c=r'zzii|tommy kaira r\b',r=r'zz-?s\b',h='m13')
add('Aston Martin',v='volante',c='db6|db7|db9|vantage|vanquish')
add('Infiniti',u='fx45',s='g20')
add('RUF',r='3400s',c='btr|ctr|rct|rgt|turbo-r')
add('Volvo|Holden|FPV',s='s60|commodore|typhoon|fpv gt',c='monaro')
add('Hyundai',h='accent',c='tiburon',r='hcd6')
add('Scion',h='xa',m='xb')
add('Pontiac',c='sunfire|tempest',h='vibe')
add('Plymouth',r='spyder',c='cuda|gtx|super ?bird')
add('Isuzu',c='piazza|bellett')
add('MG Rover',s='rover mini')
add('Honda',m='life t')
add('Daihatsu',s='opti aero',h='opti c')
add('Buick',c='gnx')
add('Renault',h='megane.*03')
add('Mitsubishi',h='mirage 1400')
add('Subaru',s='legacy touring sports')
add('Tommykaira',c='m30 .*gts-r')
add('Mini|SEAT|Autobianchi',h='.+')
add('Polyphony Digital|Bentley|Chaparral|Jay Leno',o='.+')
add('Caterham|Triumph|AC|Ginetta',r='.+')
add('Land Rover',u='stormer')
add('Lister|Vector|Saleen|Dome|Venturi|Spyker|Gillet|Proto Motors|Pagani|Jensen|Marcos|ASL|DMC|Alpine|Panoz|Eagle|Mercury|Cizeta|Cadillac|Callaway',c='.+')
def infer(x):
 n=norm(x['name']);m=norm(x['maker']);l=x['length_mm'];y=x['year'];cid=x['car_id']
 def hit(k,v,why,ref=None):return dict(style=styles.get(k),confidence=v,evidence=why,reference=ref)
 def ref(k,why,source):return hit(k,'high',why,source)
 def unknown(why):return hit(None,'unknown',why)
 if not n:return unknown('Missing display name')
 if 'viper' in n:
  if 'rt/10' in n or ('srt10' in n and y==2003):return ref('r','Open RT/10 or 2003 SRT10','Viper')
  if 'gts' in n:return hit('c','medium','GTS / GTS-R silhouette','Viper')
 if cid=='gt2-n234n' and (l,x['height_mm'])==(4580,1340):return ref('c','1998 25GT Turbo 4580 × 1340 two-door','R34')
 if cid=='gt2-tsonn':return hit('c','medium','Supra in model field')
 if m=='honda' and ('civic (racer)' in n or 'civic race' in n or 'motul civic' in n):return hit('h','medium','Civic race silhouette with short shell')
 if m=='mazda' and re.search('protege gt-[rx]',n):return hit('h','medium','BG GT-R / GT-X')
 if m=='mazda' and 'protege' in n and l==4380:return hit('s','medium','4380 mm Protege saloon')
 if m=='toyota' and 'trd' in n and '3000gt' in n:return hit('c','medium','TRD Supra')
 if m=='bmw' and '323ti' in n:return hit('h','medium','E36 Compact three-door')
 if m=='subaru' and 'type' in n and 'impreza' in n and 'typer ' in n:return hit('c','medium','Type R two-door','Impreza')
 if re.search(r'\bintegra\b',n):
  if l==4525:return ref('s','Integra 4525 mm four-door hardtop','Integra')
  if l in (4379,4380):return ref('c','Integra 4379–4380 mm three-door coupe','Integra')
  if 'dc5' in n or 'touring car' in n:return hit('c','medium','DC5 / touring silhouette')
  return unknown('Integra body unresolved')
 if 'civic' in n and 'ferio' in n:return ref('s','Civic Ferio four-door','Civic')
 if 'civic' in n and 'type' in n and l in (4180,4185):return ref('h','EK-size Civic Type R','Civic')
 if 'accord euro-r' in n and y==2002:return ref('s','Accord Euro R trim','Accord')
 if 'gt-r autech' in n or 'gt-r 4door' in n:return ref('s','R33 GT-R four-door Autech, 4755 mm','Autech')
 if 'gts4' in n and l==4580 and x['height_mm']==1360:return hit('s','medium','R32 GTS4 dimensions 4580 × 1360 match four-door','GTS4')
 if 'gts-t' in n or 'gts25' in n:
  if l==4530:return hit('c','medium','R32 short 4530 mm shell','TypeM')
  if l==4640:return hit('c','medium','R33 short 4640 mm shell')
  return unknown('GTS offered in two body styles')
 if cid=='gt2-gb28n':return hit('s','medium','328i 4471 mm sedan specification','328i')
 if '328ci' in n:return ref('c','328Ci coupe','328Ci')
 if 'prius' in n:
  if l in (4275,4310):return ref('s','First-generation Prius','Prius')
  if l==4445:return ref('h','Second-generation Prius','Prius')
 if 'impreza' in n:
  if 'typera' in n:return ref('s','WRX Type RA four-door','RA')
  if 'rally' in n or 'rly' in n or 'cusco' in n:
   if y and y>=2001:return hit('s','medium','GD-era Impreza competition silhouette')
   if y==1999:return hit('c','medium','1999 Impreza two-door competition silhouette')
   return unknown('Impreza competition generation uncertain')
 if m=='toyota' and ('superautobacs' in n or 'super autobacs' in n) and 'mr-s' in n:return unknown('Closed competition body on open road model')
 if cid=='gt3-ty1084':return hit('r','medium','3885 mm W30 MR2')
 if m=='mazda' and ('lantis' in n or '323f' in n) and l==4245:return hit('h','medium','BA five-door fastback, marketed as a coupe')
 if m=='suzuki' and 'wagon' in n:return hit('h','medium','Wagon R / MR Wagon tall kei hatch')
 if m=='suzuki' and 'escudo' in n:return unknown('Pikes Peak special, ambiguous silhouette')
 if m=='nissan' and 'blitz er34' in n:return unknown('D1 car, verify actual door configuration')
 if m=='lotus' and 'motor' in n:return unknown('Motorsport Elise roof configuration')
 for pattern,k in [(r'\bsedan\b|\bsaloon\b','s'),(r'\bwagon\b|\bwgn\b|\bestate\b','w'),(r'\bcoupe\b','c'),(r'\bconvertible\b|\bvarietta\b','v'),(r'\broadster\b','r'),(r'\bspyder\b','r' if 'mr2' in n or 'pt spyder' in n else 'v')]:
  t=re.search(pattern,n)
  if t:return hit(k,'high','Explicit name / trim: '+t[0])
 for makers,k,rx in rules:
  if m in map(norm,makers) and (t:=rx.search(n)):
   return hit(k,'medium','Model / trim: '+m+' · '+t[0])
 return unknown('Review variant or body shape')
def build():
 index=json.loads((BASE/'rival-classes.json').read_bytes())
 rows=[r for r in map(json.loads,(BASE/'data/cars.jsonl').read_bytes().splitlines())if r['car_id']in index]
 assert len(rows)==len(index)>0
 data={r['car_id']:dict(infer(r),name=r['name'],source=r['source'],sha256=r['sha256']) for r in rows}
 return dict(version=1,game='GTL 0.9.2',references=sources,models=data)
