import {useState,useRef,useEffect} from 'react'
import {api,lib,kitMap,type AI,type Kit} from './model'
import {Help,Note,Num} from './shared'

type Job={state:'ready'|'failed'|'cancelled'|'running';message:string;percent:number;elapsed:number;result:{resolved:AI['resolved'];models:number;kits:number;added:Kit[];new:number}}

export function GridControls({ai,size,apply}:{ai:AI;size:number;apply:(next:AI)=>void}){
 const [progress,setProgress]=useState<{text:string;p:number}>()
 const [status,setStatus]=useState('')
 const [error,setError]=useState('')
 const current=useRef<{token?:string}|undefined>(undefined)
 const update=useRef(apply)
 update.current=apply
 const compatible=!ai.tires_max && (!ai.tires_exact || ai.tires_exact==='hard')
 function cancel(){
   const id=current.current?.token
   current.current=undefined
   if(id) void api('grid-cancel',{token:id}).catch(()=>{})
 }
 useEffect(()=>{
    setProgress(undefined)
    setError('')
    if(!ai.resolved)setStatus('')
    return cancel
 },[ai,size])
 async function calculate(improve:boolean){
   if(current.current)return
   const request:{token?:string}={}
   current.current=request
   setError('');setStatus('')
   setProgress({text:'Checking constraints',p:5})
   try{
     const {token}=await api<{token:string}>('grid-start',{ai,grid:size,improve})
     request.token=token
     if(current.current!==request){await api('grid-cancel',{token});return}
     while(current.current===request){
       const job=await api<Job>('grid-status',{token})
       if(current.current!==request)return
       if(job.state==='ready'){
         const result=job.result
         for(const k of result.added)if(!kitMap.has(k.id)){lib.kits.push(k);kitMap.set(k.id,k)}
         setStatus(result.models+' eligible models · '+result.new+' new measurements · '+job.elapsed+' s')
         update.current({...ai,solver:1,resolved:result.resolved})
         return
       }
       if(job.state!=='running')throw Error(job.message)
       setProgress({text:job.message,p:job.percent})
       await new Promise(r=>setTimeout(r,180))
     }
   }catch(err){if(current.current===request)setError((err as Error).message)}
   finally{if(current.current===request){current.current=undefined;setProgress(undefined)}}
 }
 return <div className="gridActions">
   <Num label="Grid seed · tie breaker" min={0} max={2147483647} v={ai.seed??0} on={seed=>apply({...ai,seed,solver:1,resolved:undefined})}/>
   <div className="row">
    <button className="primary" disabled={!!progress} onClick={()=>calculate(false)}>Calculate Grid</button>
    <button disabled={!!progress||!compatible} onClick={()=>calculate(true)}>Refine Grid</button>
    <Help text="Calculate ranks measured builds within every active limit. Refine checks promising new combinations in a private GT99 session. Pin a kit to keep it in its slot on recalculation." />
    {progress&&<button onClick={()=>{cancel();setProgress(undefined);setStatus('Cancelled')}}>Cancel</button>}
   </div>
   <div role="status">{progress?<><progress max={100} value={progress.p}/> {progress.text}</>:status||(ai.resolved?'Calculated · saved with this event when you save the pack':ai.solver?'Calculation needed':'Legacy grid · calculate to use the new catalogue')}</div>
   {error&&<Note err>{error}</Note>}
   <p className="hint">Calculate searches cached builds. Refine starts a private GT99 check for promising combinations, one batch of up to 15 models, and keeps verified results.</p>
   <p className="hint">{lib.catalogue.fits.toLocaleString()} measured builds · {lib.catalogue.models} base models · {lib.catalogue.converted} with RM · Racing Hard on both axles. Base games only. {lib.catalogue.fixed} existing kits remain available. {!compatible?'Other tyre choices use the existing library only.':'Pins reserve a specific kit.'}</p>
 </div>
}

