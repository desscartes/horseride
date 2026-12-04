import {readFile} from 'node:fs/promises'
import {resolve,join} from 'node:path'
import {fileURLToPath} from 'node:url'
import {inspectFinalQuality} from './history-final-quality.mjs'
export function historyWorkerPlan({day,hour,state={},policy={},finalApproved=false}){
 if(state.day!==day)return 'daily-history-engine.py'
 if(state.status==='published_verified')return 'prepare-history-stock.py'
 const ready=['ready_for_publication','waiting_for_publication_hour'].includes(state.status)&&finalApproved
 // A future preflight is bounded to one hour; preserve two hours before publication.
 if(ready&&hour<Math.max(0,(policy.publishFromHour??10)-2))return 'prepare-history-stock.py'
 return 'daily-history-engine.py'
}
const read=async p=>{try{return JSON.parse((await readFile(p,'utf8')).replace(/^\uFEFF/,''))}catch{return {}}}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const root='D:/Apps/HorseRide',now=new Date(),day=new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/Istanbul',year:'numeric',month:'2-digit',day:'2-digit'}).format(now),hour=Number(new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/Istanbul',hour:'2-digit',hourCycle:'h23'}).format(now))
 const state=await read(join(root,'data/maintenance/daily-history-engine.json')),policy=await read(join(root,'data/instagram/daily-history-policy.json'))
 let finalApproved=false
 if(state.directory&&['ready_for_publication','waiting_for_publication_hour'].includes(state.status)){const f=resolve(state.directory),base=resolve(root,'data/instagram');if(f.toLowerCase().startsWith(base.toLowerCase()+'\\'))finalApproved=(await inspectFinalQuality(f)).approved===true}
 console.log(historyWorkerPlan({day,hour,state,policy,finalApproved}))
}
