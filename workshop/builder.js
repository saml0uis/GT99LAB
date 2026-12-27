'use strict';
(()=>{
 const names={engine:'Engine',gearbox:'Gearbox',drivetrain:'Drivetrain',suspension:'Suspension',brakes:'Brakes',aero:'Aero',tyres:'Tyres'};
 const ids=Object.keys(names);
 const ref=id=>{const {source,sha256}=index.get(id);return {id,source,sha256}};
 const defaults=(i=2)=>({schema:'gt99-plus-vehicle/2',build:'0.9.3',name:'NSX · 905 proposal',recipient:ref(index.has(nsx)?nsx:cars[0].id),owner:null,components:Object.fromEntries(ids.map(k=>[k,'keep'])),widthsMm:null,calibration:null,plan:null});
 let recipe,sequence=0,ready=false,dirty=false;
 const token=$('meta[name=workshop]').content;
 const message=t=>$('#message').textContent=t;
 async function api(action,obj={}){
  const res=await fetch('/'+action,{method:'POST',headers:{'Content-Type':'application/json','X-Workshop':token},body:JSON.stringify(obj)});
  const out=await res.json();
  if(!res.ok)throw Error(out.error||'Request rejected');
  return out;
 }
 const option=(k,name,selected=false)=>'<option value="'+esc(k)+'"'+(selected?' selected':'')+'>'+esc(name)+'</option>';
 const initial=()=>index.get(recipe.recipient.id);
 const baseline=()=>recipe.recipient.id;
 const describe=c=>esc(label(c)+' · '+title(c));
 const sourceText=c=>c.native?'measured':'extracted';
 function library(list){html('#library',option('','Open saved recipe…')+list.map(([id,name])=>option(id,name+' · '+id.slice(0,5))).join(''))}
 function browse(text,done){choose(done);$('#choose').textContent=text}
 function useRecipient(i,id=nsx){
  recipe.owner=null;recipe.recipient=ref(id);
  recipe.widthsMm=null;recipe.calibration=null;
  refresh();
 }
 function part(k,v){
  recipe.components[k]=v;
  if(k==='tyres')recipe.widthsMm=null;
  if(k==='gearbox')recipe.calibration=null;
  refresh();
 }
 function form(){
  $('#name').value=recipe.name;
  html('#owner',option(-1,title(initial())+' · Stock',true));
  html('#parts',ids.map(k=>{
   const v=recipe.components[k],c=index.get(v.id|| (v==='stock'?recipe.recipient.id:baseline(k)));
   return '<section class="part"><div class="line"><b>'+names[k]+'</b><span class="space"></span><select aria-label="'+names[k]+' operation" data-mode="'+k+'">'+
    option('keep','Keep current',v==='keep')+option('stock','Restore stock',v==='stock')+option('donor','Donor',!!v.id)+'</select></div>'+
    '<button data-pick="'+k+'" title="Choose '+names[k]+' donor">'+describe(c)+'<small>'+esc(c.id)+' · '+sourceText(c)+' &nbsp; ▾</small></button></section>';
  }).join(''));
  document.querySelectorAll('[data-pick]').forEach(b=>b.onclick=()=>{const k=b.dataset.pick;browse('Choose '+k+' donor',id=>part(k,ref(id)))});
  document.querySelectorAll('[data-mode]').forEach(s=>s.onchange=()=>{
   const k=s.dataset.mode;
   if(s.value==='donor'){s.value=recipe.components[k].id?'donor':recipe.components[k];$('[data-pick="'+k+'"]').click()}
   else part(k,s.value);
  });
 }
 const peak=c=>{
  const pts=engine(c).pts;
  if(!pts.length)return '—';
  const [r,t]=pts.reduce((a,b)=>a[1]>=b[1]?a:b);
  return fmt(t,3)+' N·m @ '+fmt(r);
 };
 function summary(){
  const p=recipe.plan,c=initial(),blocked=p.blocked;
  html('#summary','<div class="line"><h2>'+describe(c)+'</h2><span class="space"></span><span class="badge '+(blocked.length?'draft':'')+'">'+
   (blocked.length?'Draft only':p.provenance.requiresPlus?'Managed · experimental':'Native setup')+'</span></div><p>'+esc(c.id)+' · Stock recipient</p>'+
   '<ul>'+blocked.map(t=>'<li>'+esc(t)+'</li>').join('')+'</ul>'+
   '<div class="line metrics"><div>Native engine<b>'+(p.nativeEngineRow??'—')+'</b></div><div>Gearbox host<b>'+(p.gearboxHostRow??'—')+'</b></div><div>Active gears<b>'+(p.activeGears??'—')+'</b></div><div>Lab effect<b>'+([p.runtimeCurve?'Curve':'',p.runtimeWidthsMm?'Width':''].filter(Boolean).join(' + ')||'Off')+'</b></div></div>'+
   origins(p.provenance));
  if(!blocked.length)injector(recipe,api);
 }
 function effects(){
  const p=recipe.plan;
  function pairText(arr,scale=1,d=0){return arr?.slice(0,2).map(x=>fmt(x==null?null:x*scale,d)).join(' / ')||'—'}
  function value(k,c,after){
   const n=c.native;
   if(k==='engine')return peak(c);
   if(k==='gearbox'){
    const b=box(c);return (b.ratios.length||'—')+' gears · '+fmt(after&&p.reverseForward7FinalMilli?p.reverseForward7FinalMilli[8]/1000:b.final,3)+' final';
   }
   if(k==='drivetrain')return (c.drive||'—')+(c.drive==='4WD'&&c.split!=null?' · '+fmt(100*c.split,1)+'% split':'');
   if(k==='suspension')return pairText(n?.ride||c.ride,n?1:1000)+' mm ride';
   if(k==='brakes')return pairText(n?.brake||c.brakes)+(n?' codes':' candidate');
   if(k==='aero')return n?pairText(n.aero)+' codes':pairText(c.aero,1,3)+' raw';
   return (after&&recipe.widthsMm?pairText(recipe.widthsMm):pairText(c.tyres?.map(a=>a[0]),1000))+' mm wide';
  }
  const w=recipe.widthsMm||[215,245];
  html('#effects','<h2>Combined proposal</h2><div class="scroll"><table><tr><th>Component</th><th>Current</th><th>Proposed</th><th>Basis</th></tr>'+
   ids.map(k=>{
    const from=index.get(baseline(k)),to=index.get(p.resolved[k]),field=k==='tyres'&&recipe.widthsMm||k==='gearbox'&&recipe.calibration;
    const basis=field?'Edited':k==='tyres'?'Source estimate':sourceText(to);
    return '<tr><td>'+names[k]+'</td><td>'+esc(value(k,from,false))+'</td><td class="b">'+esc(value(k,to,true))+'</td><td>'+basis+'</td></tr>';
   }).join('')+'</table></div>'+
   (recipe.recipient.id===nsx&&!recipe.components.tyres.id?'<div class="line edit"><b>Tyre width</b>'+['Front','Rear'].map((s,i)=>'<label>'+s+' mm <select data-width="'+i+'">'+[215,225,235].map(n=>option(n+i*30,n+i*30,n+i*30===w[i])).join('')+'</select></label>').join('')+'<button id="clearWidth">Reset</button></div><p>Only 235/265 mm has a measured wider setting. Other edits stay in draft. The earlier NSX test retained compound and aspect.</p>':'<p>Tyre geometry is a source estimate. A donor tyre selection stays in draft.</p>'));
  document.querySelectorAll('[data-width]').forEach(el=>el.onchange=()=>{w[+el.dataset.width]=+el.value;recipe.widthsMm=w;refresh()});
  if($('#clearWidth'))$('#clearWidth').onclick=()=>{recipe.widthsMm=null;refresh()};
 }
 function curve(){
  const a=initial(),b=index.get(recipe.plan.resolved.engine);
  const data=[engine(a),engine(b)];
  html('#enginePreview','<h2>Torque · current and proposed</h2><div class="legend">'+
   [a,b].map((c,i)=>'<span class="color '+colors[i]+'">'+esc(i?c.id:baseline('engine'))+' · '+fmt(data[i].limiter||null)+' RPM limit</span>').join('')+'</div>'+
   plot(data)+'<p>◉ Peak torque &nbsp; ◇ Peak power &nbsp; ┊ Limiter · Measured or extracted samples only. No extrapolation.</p>');
 }
 function gearing(){
  const p=recipe.plan,old=box(initial()),model=index.get(p.resolved.gearbox),v=p.reverseForward7FinalMilli;
  const b=v?{ratios:v.slice(1,p.activeGears+1).map(n=>n/1000),reverse:v[0]/1000,final:v[8]/1000}:box(model);
  const input=(n,i)=>v?'<input aria-label="Calibration '+i+'" type="number" min="'+(i===8?1:.2)+'" max="8" step=".001" data-gear="'+i+'" value="'+n.toFixed(3)+'">':fmt(n,3);
  html('#gearing','<div class="line"><h2>Gear calibration</h2><span class="space"></span><label>Shift RPM <input type="number" id="shift" min="100" max="20000" value="'+shift+'"></label></div>'+
   '<p>Common shift point at constant wheel speed. Each engine has its own limiter.</p><div class="scroll" id="gearTable"></div>'+
   (v?'<div class="line edit"><button id="restoreRatios">Restore calibration</button><small>Custom values are draft only. Ratios must descend and use thousandths.</small></div>':''));
  function table(){
   let rows='';
   for(let i=0;i<Math.max(old.ratios.length,b.ratios.length);i++){
    const after=x=>fmt(shift*x.ratios[i+1]/x.ratios[i]);
    rows+='<tr><td>'+(i+1)+'</td><td>'+fmt(old.ratios[i],3)+'</td><td>'+after(old)+'</td><td>'+(b.ratios[i]?input(b.ratios[i],i+1):'—')+'</td><td>'+fmt(b.final?b.ratios[i]*b.final:null,3)+'</td><td>'+after(b)+'</td></tr>';
   }
   html('#gearTable','<table><tr><th>Gear</th><th>Current</th><th>Next RPM</th><th>Proposed</th><th>× Final</th><th>Next RPM</th></tr>'+rows+
    [['Reverse','reverse',0],['Final drive','final',8]].map(([s,k,i])=>'<tr><td>'+s+'</td><td>'+fmt(old[k],3)+'</td><td></td><td>'+input(b[k],i)+'</td><td colspan="2"></td></tr>').join('')+'</table>');
   document.querySelectorAll('[data-gear]').forEach(el=>el.onchange=()=>{
    const updated=v.slice();updated[+el.dataset.gear]=Math.round(+el.value*1000);
    if(!el.value||!el.validity.valid){table();message('Use a value within the indicated range, to three decimal places.');return}
    const active=updated.slice(1,p.activeGears+1);
    if(active.some((n,i)=>i&&n>=active[i-1])){table();message('Forward ratios must descend. Previous calibration retained.');return}
    recipe.calibration=updated;refresh();
   });
  }
  table();
  $('#shift').oninput=e=>{if(e.target.validity.valid&&e.target.value){shift=+e.target.value;table()}};
  $('#shift').onchange=e=>e.target.value=shift;
  if(v)$('#restoreRatios').onclick=()=>{recipe.calibration=null;refresh()};
 }
 function buttons(){
  $('#exportRecipe').disabled=$('#saveRecipe').disabled=!ready;
 }
 async function refresh(changed=true){
  $('#transfer').hidden=true;html('#transfer','');html('#summary','');dirty=changed;message('');ready=false;buttons();form();
  const ticket=++sequence;
  try{
   const plan=await api('plan',recipe);
   if(ticket!==sequence)return;
   recipe.plan=plan;summary();effects();curve();gearing();ready=true;buttons();
  }catch(e){if(ticket===sequence)message(e.message)}
 }
 function replaceOK(){return !dirty||confirm('Replace the unsaved recipe?')}
 async function task(fn){try{await fn()}catch(e){message(e.message)}}
 function example(){
  recipe=defaults();
  if(![nsx,peugeot,castrol].every(k=>index.get(k)?.native)){
   const fitted=cars.filter(c=>c.curve&&box(c).ratios.length);
   recipe.name='Local proposal';recipe.recipient=ref(index.has(nsx)?nsx:fitted[0].id);
   recipe.components.engine=ref(index.has(castrol)?castrol:fitted[1].id);return;
  }
  recipe.components.engine=ref(peugeot);recipe.components.gearbox=ref(peugeot);recipe.widthsMm=[235,265];
 }
 $('#owner').onchange=e=>useRecipient(+e.target.value);
 $('#browseCar').onclick=()=>browse('Choose stock recipient',id=>useRecipient(-1,id));
 $('#name').oninput=e=>{
  recipe.name=e.target.value;refresh();
 };
 $('#nativePreset').hidden=!index.get(nsx)?.native||!index.get(castrol)?.native;
 $('#nativePreset').onclick=()=>{if(replaceOK()){
  recipe=defaults();recipe.name='NSX · Castrol';recipe.components.engine=ref(castrol);
  if(index.get(peugeot)?.native)recipe.components.gearbox=ref(peugeot);
  refresh();
 }};
 $('#preset').onclick=()=>{if(replaceOK()){example();refresh()}};
 $('#reset').onclick=()=>{recipe.components=Object.fromEntries(ids.map(k=>[k,'stock']));recipe.widthsMm=recipe.calibration=null;refresh()};
 $('#saveRecipe').onclick=()=>task(async()=>{
  const saved=JSON.stringify(recipe);library(await api('save',recipe));if(saved===JSON.stringify(recipe))dirty=false;message('Saved a new recipe in the Workshop library.');
 });
 $('#library').onchange=e=>task(async()=>{
  const key=e.target.value;e.target.value='';if(!key||!replaceOK())return;
  recipe=await api('load',key);await refresh(false);message('Saved recipe reopened.');
 });
 $('#exportRecipe').onclick=()=>{
  const link=document.createElement('a');link.href=URL.createObjectURL(new Blob([JSON.stringify(recipe,null,2)],{type:'application/json'}));
  link.download='GT99LAB-'+recipe.name.replace(/[^A-Za-z0-9_-]/g,'_')+'.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),10000);
 };
 $('#importRecipe').onclick=()=>$('#file').click();
 $('#file').onchange=e=>task(async()=>{
  const f=e.target.files[0];e.target.value='';if(!f||!replaceOK())return;
  if(f.size>32768)throw Error('Recipe file is too large.');
  recipe=await api('import',await f.text());await refresh(true);message('Imported and validated. Save to add it to your library.');
 });
 function mode(build){
  $('#comparison').hidden=build;$('#builder').hidden=!build;
  $('#compareMode').setAttribute('aria-pressed',!build);$('#buildMode').setAttribute('aria-pressed',build);
  if(!build)render();
  if(build&&!recipe)task(async()=>{
   if(location.protocol==='file:')throw Error('Use GT99LAB Hybrid Workshop.cmd for draft recipes.');
   const session=await api('session');library(session.library);
   example();await refresh(false);
  });
 }
 $('#compareMode').onclick=()=>mode(false);
 $('#buildMode').onclick=()=>mode(true);
})();

