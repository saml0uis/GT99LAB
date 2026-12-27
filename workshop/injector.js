'use strict';
function origins(info) {
 const tag = o => esc(o.game.toUpperCase()+' · '+(o.edition||'edition unspecified')+' · '+o.id);
 const list = Object.entries(info.components).map(([key,c]) =>
  '<tr><td>'+esc(key)+'</td><td>'+tag(c.origin)+'</td><td>'+esc(c.operation)+'</td><td>'+(c.crossGame?'Cross-game':'Same game')+'</td></tr>').join('');
 return '<div class="line"><span class="badge '+(info.crossGame?'draft':'')+'">'+(info.crossGame?'Cross-game sources':'Single game')+'</span> <small>Recipient · '+tag(info.recipient)+'</small></div>'+
  '<p>Required locally · '+info.requiredContent.map(o=>esc(o.id)).join(' / ')+'</p>'+
  (info.host?'<p>GT2 host · '+tag(info.host)+'</p>':'')+
  '<details><summary>Component origins and dependencies</summary><div class="scroll"><table><tr><th>Part</th><th>Game · Edition · ID</th><th>Method</th><th>Origin</th></tr>'+list+'</table></div><p>'+esc(info.policy)+'</p></details>';
}
function injector(model, api) {
 const recipe=structuredClone(model), info=recipe.plan.provenance;
 const root=$('#transfer');
 root.hidden=false;
 root.innerHTML='<h2>Garage injector</h2>'+
  '<p>Add one NSX to a separate working copy. The original file stays untouched. Select an unmanaged, closed GT99 save or try the disposable stock twins.</p>'+
  '<div class="line edit"><select id="destination" aria-label="Destination"><option value="demo">Demo · two stock NSXs</option><option value="file">Choose .gtls file</option></select>'+
  '<input hidden type="file" id="saveFile" accept=".gtls" aria-label="Destination save"><button id="previewCopy">Preview copy</button></div>'+
  '<div id="reviewCopy"></div><p role="status" id="copyStatus"></p>';
 const select=$('#destination'), file=$('#saveFile'), button=$('#previewCopy'), review=$('#reviewCopy'), note=$('#copyStatus');
 function reset(){file.hidden=select.value!=='file';review.replaceChildren();note.textContent=''}
 select.onchange=reset; file.onchange=reset;
 function busy(value){button.disabled=select.disabled=file.disabled=value}
 function loadFile(f){
  if(!f||f.size>2000000||!f.name.toLowerCase().endsWith('.gtls'))throw Error('Choose one .gtls file under 2 MB.');
  return new Promise((ok,fail)=>{
   const reader=new FileReader();
   reader.onload=()=>ok(reader.result.split(',')[1]);
   reader.onerror=()=>fail(Error('Could not read save.'));
   reader.readAsDataURL(f);
  });
 }
 function showCopy(receipt) {
  review.innerHTML='<p><b>'+(receipt.existing?'Reopened existing receipt':'Verified copy created')+' · slot '+(receipt.count+1)+'</b> · '+esc(receipt.savedName)+'</p>'+
   '<p>'+esc(receipt.path)+'</p><p>vehicle/garage.gtls · backup/original.gtls · ownership.json · vehicle.json</p>'+
   '<p>Target '+esc(receipt.target)+' · Play selects this car in a new session. Changes during play are discarded.</p>'+
   (receipt.managed?'<p>Experimental. Keep this folder together. Enter the race directly. Changing cars or garage settings disables runtime effects. A standalone save has only the GT2 setup.</p>':'<p>Native GT2 setup. The test uses the original executable in an isolated folder.</p>')+
   '<button class="primary" id="driveCopy">Launch disposable copy</button>';
  const play=review.querySelector('button');
  play.onclick=async()=>{
   play.disabled=true;busy(true);
   try {
    let s=await api('play',receipt.key);
    while(s.busy){
     note.textContent=s.message;
     await new Promise(ok=>setTimeout(ok,1500)); s=await api('status');
    }
    note.textContent=s.message;
   }catch(e){note.textContent=e.message}
   finally{busy(false);play.disabled=false}
  }
 }
 button.onclick=async()=>{
  reset();busy(true);note.textContent='Checking recipe, installed sources and save checksum…';
  try{
   const source=select.value==='demo'?'demo':await loadFile(file.files[0]);
   const r=await api('preview',{recipe,source});
   if(!root.contains(button))return;
   note.textContent='';
   if(r.existing){showCopy(r);return}
   review.innerHTML='<p><b>GTLS v'+r.version+' · Day '+r.day+' · '+esc(r.credits)+' Cr</b> · SHA-256 '+esc(r.sourceHash.slice(0,16))+'…</p>'+
    '<p>'+r.count+' → '+(r.count+1)+' vehicles · selection '+(r.selected??'none')+' retained · '+(r.managed?'GT99LAB runtime required':'Native setup')+'</p>'+
    origins(info)+
    (r.duplicates?'<label><input type="checkbox" id="duplicate"> Add another matching setup ('+r.duplicates+' present)</label>':'')+
    '<label><input type="checkbox" id="closed"> GT99 is closed. Use this previewed snapshot.</label>'+
    '<button id="makeCopy" class="primary" disabled>Append to a new copy</button>';
   const commit=$('#makeCopy'),closed=$('#closed'),dup=$('#duplicate');
   review.onchange=()=>commit.disabled=!closed.checked||(dup&&!dup.checked);
   commit.onclick=async()=>{
    busy(true);commit.disabled=closed.disabled=true;if(dup)dup.disabled=true;
    try{
     note.textContent='Rechecking and writing the copy…';
     const saved=await api('commit',{source,recipe,confirm:r.key,closed:closed.checked,allowDuplicate:!!dup?.checked});
     note.textContent='';showCopy(saved)
    }catch(e){reset();note.textContent=e.message+' Preview again or export JSON.'}
    finally{busy(false)}
   }
  }catch(e){note.textContent=e.message+' Export JSON to keep the recipe.'}
  finally{busy(false)}
 }
}
