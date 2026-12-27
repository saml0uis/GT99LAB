'use strict';
const $=q=>document.querySelector(q);
let text='',choices={},rows=[],seq=0;
const say=s=>$('#result').textContent=s;
const enable=()=>$('#download').disabled=!text||!$('#confirm').checked||rows.some(x=>!choices[x.path]);
function element(tag,content,parent){let el=document.createElement(tag);el.textContent=content;parent.append(el);return el}
async function request(finish=false){
 const id=++seq;$('#download').disabled=true;
 say(finish?'Recalculating and checking grids…':'Checking installed IDs…');
 try{
  const res=await fetch('/api/'+(finish?'adapt':'compatibility'),{method:'POST',headers:{'Content-Type':'application/json','X-Editor':$('meta[name=editor-token]').content},body:JSON.stringify({text,choices,confirm:$('#confirm').checked})});
  const data=await res.json();if(id!==seq)return;
  if(!res.ok)throw Error(data.error);
  if(finish){
   const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
   a.download=data.id+'-adapted.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);
   say('Validated. The original file is unchanged.');enable();return
  }
  rows=data.changes;$('#rows').replaceChildren();
  $('#info').textContent=data.games.join(' / ').toUpperCase()+' · '+rows.length+' missing references. '+(data.frozen.length?'Missing grid cars to recalculate: '+data.frozen.join(', '):'');
  for(const x of rows){
   const box=element('section','',$('#rows'));
   element('strong',x.label,box);element('small','Missing · '+x.old,box);
   const search=element('input','',box);search.placeholder='Filter by model, course or ID';
   const select=element('select','',box);select.setAttribute('aria-label',x.path);
   const options=data.lists[x.group];
   const fill=()=>{
    select.replaceChildren(new Option('Choose replacement · '+options.length+' candidates',''));
    const q=search.value.toLowerCase();
    for(const [k,label,match] of options)if(k===choices[x.path]||(label+' '+k).toLowerCase().includes(q))
     select.add(new Option((match?'Similar label · ':'')+label+' · '+k,k));
    select.value=choices[x.path]||'';
   };
   fill();search.oninput=fill;
   select.onchange=()=>{
    $('#confirm').checked=false;if(select.value)choices[x.path]=select.value;else delete choices[x.path];
    if(x.group.startsWith('car/')&&rows.some(y=>y.path.includes('/slots/'))){
     for(const y of rows)if(y.path.includes('/slots/'))delete choices[y.path];
     request();
    }else enable();
   };
  }
  say(rows.length?'Select each missing reference.':'No missing explicit IDs. Grid checks still apply.');enable()
 }catch(e){say(e.message);$('#download').disabled=true}
}
$('#file').onchange=async e=>{
 seq++;text='';choices={};rows=[];$('#rows').replaceChildren();$('#info').textContent='';$('#confirm').checked=false;enable();
 const f=e.target.files[0];if(!f)return;if(f.size>3500000)return say('Select an exported pack up to 3.5 MB.');
 text=await f.text();await request()
};
$('#confirm').onchange=enable;
$('#download').onclick=()=>request(true);
