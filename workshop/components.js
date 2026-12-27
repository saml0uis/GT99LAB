'use strict';
function components(){
 const rows=[];
 const row=(name,f,d=0)=>rows.push([name,pair.map(f),d]);
 const axle=(name,f,d=0)=>['Front','Rear'].forEach((a,i)=>row(name+' · '+a,c=>f(c,i),d));
 let note;
 if(tab===2){
  row('Source layout',c=>c.drive);
  row('Source layout code',c=>c.drive_raw);
  row('Source drive mode · raw',c=>c.driveMode);
  row('Source 4WD split · %',c=>c.drive==='4WD'&&c.split!=null?c.split*100:null,1);
  row('Race layout code',c=>c.native?.drive[0]);
  row('Race mode code',c=>c.native?.drive[1]);
  row('Race split · % front',c=>c.native?.drive[2]<=100?c.native.drive[2]:null);
  row('Race inertia · raw',c=>c.native?.inertia_raw.join(' / '));
  row('Source mass · kg',c=>c.mass_kg);
  row('Race mass · kg',c=>c.native?.kg);
  note='Source split is a static fraction shown as a percentage. Front allocation was checked on the GT2 Lancer only. Race split 255 is unset. Dynamic wheel torque remains unknown.';
 }else if(tab===3){
  axle('Source ride height · mm',(c,i)=>c.ride[i]==null?null:c.ride[i]*1000);
  axle('Race ride height · mm',(c,i)=>c.native?.ride[i]);
  axle('Race spring code',(c,i)=>c.native?.spring[i]);
  axle('Source brake candidate · raw',(c,i)=>c.brakes?.[i]);
  axle('Race brake code',(c,i)=>c.native?.brake[i]);
  note='Brake field mapping is provisional. Source and race codes use separate scales. Damping, brake force and stopping distance remain unresolved.';
 }else if(tab===4){
  axle('Source width · mm',(c,i)=>c.tyres?.[i][0]*1000);
  axle('Source aspect · %',(c,i)=>c.tyres?.[i][1]*100);
  axle('Source rim · in',(c,i)=>c.tyres?.[i][2]/.0254);
  axle('Race rim / width / aspect · codes',(c,i)=>c.native?.[i?'tyre_R':'tyre_F'].join(' / '));
  axle('Race grip code',(c,i)=>c.native?.grip[i]);
  note='Source geometry is inferred from two width, aspect and rim triples. Compound, rolling circumference and clearance remain unresolved. Grip codes are separate from width.';
 }else{
  axle('Source aero candidate · raw',(c,i)=>c.aero[i],3);
  axle('Race aero code',(c,i)=>c.native?.aero[i]);
  row('Source wheelbase · mm',c=>c.wheelbase_mm);
  row('Source front track · mm',c=>c.front_track_mm);
  row('Source rear track · mm',c=>c.rear_track_mm);
  note='Source pairs can diverge from race settings, especially on the 905. Force units and speed response are unknown.';
 }
 html('#view',heading(tabs[tab],'Source fields come from the stock catalogue. Race fields come from constructed cars.')+
 compare(rows,both((c,i)=>'<th class="'+colors[i]+'">'+sides[i]+' · '+esc(c.id)+'</th>'))+foot(note));
}
function raw(){
 const row=(name,f)=>[name,pair.map(f)];
 html('#view',heading('Record provenance','acVO stock fields and captured GT99 race parameters are stored separately.')+
 compare([row('Content ID',c=>c.id),row('Source version',c=>c.version),row('Manufacturer',c=>c.maker),row('Displacement · cc',c=>c.displacement_cc),row('Aspiration',c=>c.aspiration),row('Source rating · PS',c=>c.rated_ps),row('Stock evaluator · PS',c=>c.stock_ps),row('Source mass · kg',c=>c.mass_kg),row('Stock evaluator · kg',c=>c.stock_kg),row('Race mass · kg',c=>c.native?.kg),row('Race body',c=>c.native?.body)])+
 foot('Raw extracts below preserve explicit nulls and sentinels. Absent keys indicate unresolved fields. Native ratios use thousandths, torque uses 0.098 N·m per step. The five native samples use earlier observations with curves reconstructed locally.')+
 '<details open><summary>Extracted records</summary><div class="cols">'+both(c=>'<pre>'+esc(JSON.stringify(c,null,2))+'</pre>')+'</div></details>'+
 '<details><summary>Catalogue coverage</summary><div class="scroll"><table><tr><th>Game</th><th>IDs</th><th>Curves</th><th>Source gearing</th><th>With measurements</th><th>Measured cars</th></tr>'+
 Object.entries(stats).map(([k,s])=>'<tr><td>'+k.toUpperCase()+'</td>'+[s.cars,s.curve,s.gears,s.usable,s.native].map(n=>'<td>'+fmt(n)+'</td>').join('')+'</tr>').join('')+'</table></div></details>');
}
function evidence(){
 const [a,b]=pair;
 let status='Unverified',message='No measured swap for this pair and component. Stock differences alone do not establish compatibility.';
 if(!a.native||!b.native){
  message='Installed pair has no verified native calibration. Compare extracted data only.';
 }else if(a.id===nsx&&b.id===peugeot&&tab===0){
  const n=proof.boxcross;
  status='Values transplant';
  message='GT2 host row 630 reproduced all '+n.count+' Peugeot ratios, reverse and '+fmt(n.final_raw/1000,3)+' final drive. The NSX retained its '+fmt(n.limiter)+' RPM limiter and '+fmt(n.kg)+' kg body. Its stock five-speed ignored sixth.';
 }else if(a.id===nsx&&b.id===peugeot&&tab===1){
  const n=proof.curve905;
  status='Experimental runtime override';
  message='The GT2 NSX reproduced '+n.samples+' Peugeot samples and a '+fmt(n.limiter)+' RPM limiter at '+fmt(n.kg)+' kg. The override copied curve and rev fields only. No GT4 engine ID, sound or mass transfer was tested.';
 }else if(a.id===nsx&&b.id===castrol&&tab===1){
  const n=proof.motor;
  status='Direct native row swap';
  message='GT2 engine row 228 → 177 reproduced all '+n.samples+' Castrol samples and the '+fmt(n.limiter)+' RPM limiter. The NSX kept its '+n.count+' gears, MR layout and '+fmt(n.kg)+' kg body.';
 }else if(a.id===nsx&&b.id===castrol&&tab===0){
  status='Native row + calibration';
  message='GT2 row 818 → 630 plus the Castrol calibration produced six usable ratios. Changing only the selector left sixth at 65535, an empty slot.';
 }else if(a.id===nsx&&b.id===castrol&&tab===3){
  status='Native rows + settings';
  message='The combined GT2 test produced '+proof.chassis.ride.join('/')+' mm ride height, spring codes '+proof.chassis.spring.join('/')+' and brake codes '+proof.chassis.brake.join('/')+'.';
 }else if(a.id===nsx&&b.id===lancer&&tab===2){
  status='Native row + settings';
  message='GT2 selector 330 produced AWD mode 1 and '+proof.awd.drive[2]+'% static front split. Differential and traction behaviour remain untested.';
 }else if(a.id===nsx&&tab===4){
  status='Experimental runtime override';
  message='NSX only. A separate controlled test widened 215/245 to 235/265 mm with grip codes 145/145. Fitted Racing Hard tyres changed both grip and geometry. No donor transfer verified.';
 }else if(a.id===nsx&&tab===5){
  status='Native settings';
  message='NSX only. Explicit settings changed 15/25 to '+proof.chassis.aero.join('/')+' in the lab. No donor aero transfer verified.';
 }else if(tab===6){
  status='Read only';message='The catalogue includes placeholder and incomplete records. No compatibility is inferred from matching numeric IDs.';
 }
 $('#evidence').className=status==='Unverified'?'unknown':'';
 html('#evidence','<strong>'+status+'</strong><span>'+message+'</span>');
}
const sources=['All',...new Set(cars.map(c=>c.source))];
const options=cars.map(c=>({c,key:[title(c),c.id,c.source,c.year].join(' ').toLowerCase(),complete:!!(box(c).final&&box(c).ratios.length)})).sort((a,b)=>a.key.localeCompare(b.key));
function choose(i){
 side=i;source='All';
 $('#q').value='';$('#complete').checked=false;$('#measured').checked=false;
 $('#choose').textContent=typeof i==='function'?'Choose donor':'Choose '+sides[i].toLowerCase();
 results();$('dialog').showModal();$('#q').focus();
}
function results(){
 html('#sources',sources.map((s,i)=>'<button data-filter="'+i+'" aria-pressed="'+(source===s)+'">'+s.replace(/^gt/,'GT')+'</button>').join(''));
 const words=$('#q').value.toLowerCase().trim().split(/\s+/);
 const list=options.filter(({c,key,complete})=>(source==='All'||c.source===source)&&(!$('#complete').checked||complete)&&(!$('#measured').checked||c.native)&&words.every(w=>key.includes(w)));
 $('#found').textContent=fmt(list.length)+' matches';
 $('#results').scrollTop=0;
 html('#results',list.map(({c,complete})=>'<button data-id="'+esc(c.id)+'"><b>'+esc(title(c))+'</b><small>'+esc(label(c))+' · '+esc(c.id)+' · '+(c.native?'Race measured':c.curve?'Source curve':'No curve')+' · '+(complete?'Complete gearing':'Gearing unresolved')+'</small></button>').join('')||'<p>No matching vehicles. Try a shorter name or clear the filters.</p>');
}
$('#sources').onclick=e=>{if(e.target.dataset.filter){source=sources[e.target.dataset.filter];results()}};
$('#results').onclick=e=>{
 const id=e.target.closest('button')?.dataset.id;
 if(!id)return;
 if(typeof side==='function'){const fn=side;$('dialog').close();fn(id);return}
 pair[side]=index.get(id);$('#pair').value='custom';$('dialog').close();render();
};
$('#q').oninput=results;
$('#complete').onchange=$('#measured').onchange=results;
$('#close').onclick=()=>$('dialog').close();
selectExample();

