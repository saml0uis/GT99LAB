'use strict';
const {cars,stats,proof}=window.WORKSHOP;
const $=s=>document.querySelector(s), html=(s,v)=>$(s).innerHTML=v;
const esc=s=>String(s??'—').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const fmt=(n,d=0)=>Number.isFinite(n)?n.toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d}):'—';
const delta=(a,b,d=0)=>Number.isFinite(a)&&Number.isFinite(b)?(b>a?'+':'')+fmt(b-a,d):'—';
const nsx='gt2-hnsrn',castrol='gt2-h2cnr',peugeot='gt4-peug0014',lancer='gt2-mlnnn';
const index=new Map(cars.map(c=>[c.id,c]));
const title=c=>((c.maker&&!c.name?.toLowerCase().includes(c.maker.toLowerCase())?c.maker+' ':'')+(c.name||c.id)).replaceAll(String.fromCharCode(96),"'");
const label=c=>c.source.replace(/^gt/,'GT');
const origin=c=>c.sample?'Garage measurement':c.native?'Race measurement':'Source record';
const sides=['Recipient','Donor'], colors=['a','b'];
const tabs=['Gearbox','Engine','Drivetrain','Suspension & brakes','Tyres','Aero','Source data'];
const examples={box:[peugeot,0],motor:[castrol,1],curve:[peugeot,1],drive:[lancer,2]};
let pair,tab,side,source,shift=7500;
const both=f=>pair.map(f).join('');
const valid=v=>v>.01&&v<65.535;
function box(c){
 const n=c.native;
 const raw=n?n.reverse_and_seven_raw.slice(1,n.count+1).map(v=>v/1000):c.ratios;
 const ratios=raw?.length&&raw.every(valid)?raw:[];
 const f=n?n.final_raw/1000:c.final,r=n?n.reverse_and_seven_raw[0]/1000:c.reverse;
 return {ratios,final:valid(f)?f:null,reverse:valid(r)?r:null};
}
function engine(c){
 const n=c.native;
 const pts=n?n.rpm.map((r,i)=>[r,n.torque_raw[i]*.098]):c.curve||[];
 const irregular=pts.some(([r],i)=>i&&r<=pts[i-1][0]);
 return {pts,irregular,limiter:(n||c).limiter,redline:(n||c).redline,idle:(n||c).idle};
}
function selectExample(){
 const key=$('#pair').value;
 if(key==='local'){
  const fitted=cars.filter(c=>c.curve&&box(c).ratios.length);
  pair=[index.get(nsx)||fitted[0],index.get(castrol)||fitted[1]];tab=0;render();return;
 }
 const [id,t]=examples[key];
 pair=[index.get(nsx),index.get(id)];tab=t;render();
}
$('#count').textContent=fmt(stats.all.cars)+' records';
$('#pair').onchange=selectExample;
function render(){
 html('#vehicles',both((c,i)=>'<button class="card '+colors[i]+'" data-side="'+i+'"><span class="line"><span class="label">'+sides[i]+' · '+(c.sample?'Garage sample':'Stock')+'</span><span class="change">Change vehicle  ▾</span></span><strong>'+esc(title(c))+'</strong><span class="line"><span class="tag">'+esc(label(c))+'</span><small>'+esc(c.id)+'</small><small>· '+esc(c.drive)+' · '+fmt(c.native?.kg??c.mass_kg)+' kg</small><small>· '+origin(c)+'</small></span></button>')+
 (pair[0].sample?'':'<button id="swap" title="Swap vehicles" aria-label="Swap vehicles">⇄</button>'));
 document.querySelectorAll('[data-side]').forEach(b=>b.onclick=()=>choose(+b.dataset.side));
 if($('#swap'))$('#swap').onclick=()=>{pair.reverse();$('#pair').value='custom';render()};
 html('nav',tabs.map((t,i)=>'<button aria-pressed="'+(i===tab)+'">'+t+'</button>').join(''));
 document.querySelectorAll('nav button').forEach((b,i)=>b.onclick=()=>{tab=i;render()});
 if(!tab)gears();else if(tab===1)engines();else if(tab===6)raw();else components();
 evidence();
}
const heading=(name,info,controls='')=>'<div class="line heading"><div><h2>'+name+'</h2><p class="note">'+info+'</p></div><span class="space"></span>'+controls+'</div>';
const foot=t=>'<p class="note foot">'+t+'</p>';
const legend=()=>both((c,i)=>'<th class="'+colors[i]+'">'+sides[i]+' · '+origin(c)+'</th>');
function compare(rows,headers=legend()){
 return '<div class="scroll"><table><thead><tr><th>Parameter</th>'+headers+'<th>Δ Donor − recipient</th></tr></thead><tbody>'+rows.map(([name,v,d=0,display])=>'<tr><td>'+name+'</td>'+v.map((n,i)=>'<td class="'+colors[i]+'">'+esc(display?display[i]:typeof n==='string'?n:fmt(n,d))+'</td>').join('')+'<td>'+delta(...v,d)+'</td></tr>').join('')+'</tbody></table></div>';
}
function gears(){
 const boxes=pair.map(box);
 html('#view',heading('Gear ratios','Compare both gearboxes at a common shift point.',
 '<label for="rpm">Shift RPM</label><input id="slide" type="range" min="100" max="20000" step="50" aria-label="Shift RPM slider" value="'+shift+'"><input type="number" id="rpm" min="100" max="20000" step="1" value="'+shift+'">')+
 '<div id="ratios"></div>'+foot('Effective ratio = gear × final drive. RPM after upshift = shift RPM × next ratio ÷ current ratio, assuming constant wheel speed and no slip. Engine limits are independent.') );
 function update(){
  let body='';
  const count=Math.max(...boxes.map(b=>b.ratios.length));
  for(let i=0;i<count;i++){
   const vals=boxes.map(b=>b.ratios[i]);
   body+='<tr><td>'+String(i+1).padStart(2,'0')+'</td>'+boxes.map(({ratios:r,final:f},j)=>'<td class="'+colors[j]+'">'+fmt(r[i],3)+'</td><td>'+fmt(f?r[i]*f:null,3)+'</td><td>'+fmt(shift*r[i+1]/r[i])+'</td>').join('')+'<td class="sep">'+delta(...vals,3)+'</td></tr>';
  }
  for(const [text,get,d] of [['Forward gears',b=>b.ratios.length||null,0],['Final drive',b=>b.final,3],['Reverse |R|',b=>b.reverse,3]]){
   const values=boxes.map(get);
   body+='<tr class="summary"><td>'+text+'</td>'+values.map((v,j)=>'<td class="'+colors[j]+'">'+fmt(v,d)+'</td><td colspan="2"></td>').join('')+'<td class="sep">'+delta(...values,d)+'</td></tr>';
  }
  const sub='<th>Ratio</th><th>Effective</th><th>Next RPM</th>';
  const notes=pair.map((c,i)=>!boxes[i].ratios.length?sides[i]+' has no resolved forward ratios.':engine(c).limiter&&shift>engine(c).limiter?sides[i]+' exceeds its '+fmt(engine(c).limiter)+' RPM limiter.':'').filter(Boolean);
  html('#ratios','<div class="scroll"><table class="gears"><thead><tr><th rowspan="2">Gear</th>'+both((c,i)=>'<th colspan="3" class="'+colors[i]+'">'+sides[i]+' · '+origin(c)+'</th>')+'<th rowspan="2" title="Donor minus recipient">Δ Ratio</th></tr><tr>'+sub+sub+'</tr></thead><tbody>'+body+'</tbody></table></div>'+(notes.length?foot(notes.join(' ')):''));
 }
 for(const id of ['#rpm','#slide']){
  $(id).oninput=e=>{if(!e.target.validity.valid||!e.target.value)return;shift=+e.target.value;$(id==='#rpm'?'#slide':'#rpm').value=shift;update()};
  $(id).onchange=e=>e.target.value=shift;
 }
 update();
}
function plot(data){
 const pts=data.flatMap(e=>e.pts);
 if(!pts.length)return foot('No torque samples available for this pair.');
 const maxR=Math.ceil(Math.max(1,...pts.map(p=>p[0]),...data.map(e=>e.limiter||0))/1000)*1000;
 const maxT=Math.ceil(Math.max(1,...pts.map(p=>p[1]))/100)*100;
 const x=v=>65+1080*v/maxR,y=v=>236-206*v/maxT;
 let svg='<div class="scroll"><svg role="img" aria-label="Torque in newton metres by engine RPM" class="chart" viewBox="0 0 1190 275" fill="#596c7f">';
 for(let i=0;i<=4;i++){
  const t=i*maxT/4;
  svg+='<path stroke="#dce3ea" d="M65 '+y(t)+'H1145"/><text text-anchor="end" x="52" y="'+(y(t)+4)+'">'+t+'</text>';
 }
 for(let r=0;r<=maxR;r+=maxR>12000?2000:1000)svg+='<text text-anchor="middle" x="'+x(r)+'" y="259">'+fmt(r)+'</text>';
 svg+='<text x="21" y="16">N·m</text><text x="1184" text-anchor="end" y="236">RPM</text>';
 data.forEach(({pts,irregular,limiter},i)=>{
  const c=i?'#bd4822':'#1162c4';
  if(limiter>0)svg+='<path stroke="'+c+'" stroke-dasharray="5 5" d="M'+x(limiter)+' 22V236"/>';
  if(!irregular&&pts.length)svg+='<polyline fill="none" stroke="'+c+'" stroke-width="3" points="'+pts.map(([r,t])=>x(r)+','+y(t)).join(' ')+'"/>';
  const maxTorque=Math.max(...pts.map(p=>p[1])),maxPower=Math.max(...pts.map(([r,t])=>r*t));
  for(const [r,t] of pts){
   svg+='<g transform="translate('+x(r)+' '+y(t)+')"><title>'+sides[i]+' · '+fmt(r)+' RPM · '+fmt(t,3)+' N·m · '+fmt(r*t*Math.PI/30000,1)+' kW</title>';
   if(t===maxTorque)svg+='<circle r="7" stroke="'+c+'" stroke-width="2" fill="white"/>';
   if(r*t===maxPower)svg+='<path d="M0 -10L10 0 0 10 -10 0Z" stroke="'+c+'" stroke-width="2" fill="none"/>';
   svg+='<circle fill="'+c+'" stroke="white" r="4.5"/></g>';
  }
 });
 return svg+'</svg></div>';
}
function engines(){
 const data=pair.map(engine);
 const peak=(name,fn,d)=>{
  const pts=data.map(e=>e.pts.map(([r,t])=>[r,fn(r,t)]));
  const max=pts.map(p=>Math.max(...p.map(x=>x[1])));
  return [name,max,d,pts.map((p,i)=>p.length?fmt(max[i],d)+' @ '+[...new Set(p.filter(v=>v[1]===max[i]).map(v=>fmt(v[0])))].join(' / ')+' RPM':'—')];
 };
 const rows=[peak('Peak sample · N·m',(r,t)=>t,3),peak('Peak sample · kW',(r,t)=>r*t*Math.PI/30000,1),
 ...['idle','redline','limiter'].map(k=>[k[0].toUpperCase()+k.slice(1)+' · RPM',data.map(e=>e[k]||null)]),
 ['Torque samples',data.map(e=>e.pts.length||null)]];
 const rpm=[...new Set(data.flatMap(e=>e.pts.map(p=>p[0])))].sort((a,b)=>a-b);
 html('#view',heading('Torque curves','● Sample &nbsp;&nbsp; ◉ Peak torque &nbsp;&nbsp; ◇ Peak power &nbsp;&nbsp; ┊ RPM limiter',
 '<div class="legend">'+both((c,i)=>'<span class="color '+colors[i]+'">'+esc(c.id)+'</span>')+'</div>')+
 plot(data)+both((c,i)=>!data[i].pts.length?foot(sides[i]+' has no torque samples.'):data[i].irregular?foot(sides[i]+' has repeated or unordered RPM samples. Points only. See Source data for the original sequence.'):'')+
 compare(rows)+foot('Peak power is calculated at sampled RPM from torque × RPM × 2π ÷ 60,000. Lines connect samples only. No extrapolation.')+
 '<details><summary>Torque samples by RPM · N·m</summary>'+compare(rpm.map(r=>[fmt(r)+' RPM',data.map(e=>{const pts=e.pts.filter(p=>p[0]===r);return pts.length<2?pts[0]?.[1]:pts.map(p=>fmt(p[1],3)).join(' / ')}),3]))+'</details>');
}

