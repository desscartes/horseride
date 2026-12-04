import './runtime-env.mjs';
import {readFile,writeFile,mkdir,rename,open,unlink,stat,appendFile} from 'node:fs/promises';
import {resolve,join,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {localDay,shiftDay} from './maintenance-policy.mjs';
import {isProcessRunning} from './process-liveness.mjs';
import {tryCollectionGate} from './collection-gate.mjs';
import {registerCollectionWaiter} from './collection-queue.mjs';
import {runBoundedCollection} from './bounded-collection-worker.mjs';
import {racingCountry} from './foreign-data.mjs';
export const MAX_ATTEMPTS=3,COOLDOWN_MS=30*60000;
export function maintenanceJobs(day){return {
 program:{script:'server/program-refresh.mjs',args:[day],env:{HORSERIDE_PROGRAM_ONLY:'1'},proof:`data/program-cache/${day}.json`,timeoutMs:10*60000},
 program_maternal_lines:{script:'server/collect-program-maternal-lines.mjs',args:[day],proof:'data/external/tjk-maternal-lines/collection-report.json',timeoutMs:5*60000},
 current_pedigree:{script:'server/collect-tjk-pedigree.mjs',args:[],env:{PEDIGREE_COUNTRIES:'TR,US',PEDIGREE_BATCH_SIZE:'50',PEDIGREE_CURRENT_ONLY:'1'},proof:'data/external/tjk-pedigree/collection-report.json',timeoutMs:5*60000},
 current_workouts:{script:'server/collect-current-missing-workouts.mjs',args:[],proof:'data/maintenance/current-workouts.json',timeoutMs:5*60000},
 us_workouts:{script:'server/collect-equibase-workouts.mjs',args:[],proof:'data/external/equibase-workouts/records.json',timeoutMs:5*60000},
 training_workouts:{script:'server/collect-training-workouts.mjs',args:[],env:{WORKOUT_FROM_DATE:shiftDay(day,-7),WORKOUT_THROUGH_DATE:shiftDay(day,-1),ARCHIVE_THROUGH_DATE:shiftDay(day,-1)},proof:'data/training-workouts/collection-report.json',timeoutMs:10*60000},
 coverage:{script:'server/audit-country-evidence.mjs',args:[],proof:'data/maintenance/country-evidence-audit.json',timeoutMs:10*60000},
 runner_gaps:{script:'server/audit-current-runner-gaps.mjs',args:[day],proof:`data/maintenance/current-runner-gaps-${day}.json`,timeoutMs:10*60000}
};}
const failed=s=>s&&['failed','scheduled','pending','partial'].includes(s.status);
export function maintenanceRequests({day,morning,night}){
 const jobs=maintenanceJobs(day),requests=new Map(),unsupported=[];
 const add=(id,source,notBefore)=>{if(!requests.has(id))requests.set(id,{id,sources:[],notBefore:0});const r=requests.get(id);r.sources.push(source);r.notBefore=Math.max(r.notBefore,Date.parse(notBefore)||0)};
 if(morning?.day===day){for(const [id,s] of Object.entries(morning.stages||{}))if(failed(s)){if(jobs[id])add(id,'morning:'+id,s.status==='failed'?morning.finishedAt||morning.startedAt:morning.startedAt);else unsupported.push({source:'morning',id,status:s.status,reason:'No narrowly verified retry/output contract; original stage is preserved.'})}}
 if(night?.day===day&&night.phase!=='complete'){
  for(const error of night.errors||[]){const id=/^(Nightly program snapshot|Current program):/.test(error)?'program':/^Workouts:/.test(error)?'training_workouts':/^Equibase workouts:/.test(error)?'us_workouts':null;if(id)add(id,'night:'+error,night.finishedAt||night.startedAt);else unsupported.push({source:'night',id:'unsupported_nightly_stage',reason:error})}
  const required=night.researchPlan?.dailyCandidates||['TR','US'];for(const country of required)if(!(night.models||[]).some(x=>x.country===country&&['promoted','trained_shadow','already_trained_today','no_new_completed_races'].includes(x.status)))unsupported.push({source:'night',id:'candidate_'+country,reason:'No completed candidate/parity evidence. Full training/export/promotion is deliberately not restarted by this helper.'});
 }
 if(morning?.day!==day)unsupported.push({source:'morning',id:'report_missing',reason:'No current-day report; do not infer or restart a full pipeline.'});
 if(night?.day!==day)unsupported.push({source:'night',id:'report_missing',reason:'No current-day report; do not restart training blindly.'});
 const order=Object.keys(jobs);return {requests:[...requests.values()].sort((a,b)=>order.indexOf(a.id)-order.indexOf(b.id)),unsupported};
}
export function retryEligible(record,now){return !(record?.attempts>=MAX_ATTEMPTS)&&(!record?.lastAttemptAt||now-Date.parse(record.lastAttemptAt)>=COOLDOWN_MS)}
export function verifyMaintenanceProof(id,p,{day,notBefore=0,mtimeMs=0,program}={}){
 if(!p)return {valid:false,complete:false,reason:'Output is absent or invalid JSON'};
 const stamp=p.checkedAt||p.finishedAt||p.fetchedAt||p.collectedAt||p.report?.collectedAt;
 if(mtimeMs<notBefore-1000||(stamp&&(!Number.isFinite(Date.parse(stamp))||Date.parse(stamp)<notBefore-1000)))return {valid:false,complete:false,reason:'Output predates the unfinished stage or current attempt'};
 const okay=(complete,reason,extra={})=>({valid:true,complete,reason,...extra});
 if(id==='program'){
  if(p.date!==day||!p.races?.length)return {valid:false,complete:false,reason:'Current-day program proof missing'};
  const missing=(program?.meetings||[]).filter(m=>!(m.cancelled&&m.cancellationVerified)&&!p.races.some(r=>r.city===m.city)).map(m=>m.city);
  return okay(p.modelPending!==true&&!missing.length,p.modelPending?'Model enrichment is pending':missing.length?'Missing meetings: '+missing.join(', '):'Current program and known meeting coverage verified');
 }
 if(id==='coverage'){
  const countries=[...new Set((program?.races||[]).map(r=>racingCountry(r.city)||'TR'))];
  if(!countries.length||countries.some(c=>p.countries?.[c]?.date!==day||!(p.countries[c].runners>0)))return {valid:false,complete:false,reason:'Audit does not cover all current program countries'};
  const missing=countries.reduce((n,c)=>n+['damsire','history','workout','ownTimedRun','trackCondition'].reduce((a,k)=>a+Math.max(0,p.countries[c].runners-(p.countries[c].counts?.[k]||0)),0),0);
  return okay(missing===0,missing?'Source evidence gaps remain; audit output is not full preparation completion':'Current country evidence complete',{missingFields:missing});
 }
 if(id==='runner_gaps'){
  if(p.date!==day||!Array.isArray(p.rows))return {valid:false,complete:false,reason:'Runner audit target day mismatch'};
  const expected=(program?.races||[]).flatMap(r=>(r.horses||[]).filter(h=>!h.outOfRace).map(h=>`${r.city}:${r.no}:${h.no}`));const actual=new Set(p.rows.map(h=>`${h.city}:${h.raceNo}:${h.horseNo}`));
  if(!expected.length||expected.some(k=>!actual.has(k)))return {valid:false,complete:false,reason:'Runner audit misses current active entries'};
  const missing=p.rows.reduce((n,r)=>n+Object.values(r.availability||{}).filter(x=>x==='not_verified').length,0);
  return okay(missing===0,missing?'Runner source fields remain unverified':'All active runner availability verified',{missingFields:missing});
 }
 if(id==='program_maternal_lines'){
  const rows=Object.values(p.countries||{}).filter(x=>x.date===day);if(!rows.length||rows.some(x=>!(x.runners>0)))return {valid:false,complete:false,reason:'Maternal source report lacks current-day rows'};
  const complete=!(p.rejected||[]).length&&rows.every(x=>(x.matched||0)+(x.notExplicit||0)>=x.runners);
  return okay(complete,complete?'Current official maternal-column collection accounted for':'Maternal collection remains partial',{sourceUnavailable:rows.reduce((n,x)=>n+(x.notExplicit||0),0)});
 }
 if(id==='current_pedigree')return okay(!(p.failures||[]).length&&(p.deferredBatch||0)===0&&(p.saved||0)>=(p.pendingObserved||0),'Pedigree completeness uses pending/failed/deferred rows, not process exit');
 if(id==='current_workouts'){
  if(p.day!==day||!Array.isArray(p.reports))return {valid:false,complete:false,reason:'Workout report target day mismatch'};
  const errors=p.reports.flatMap(r=>[...(r.failures||[]),...(r.errors||[])]);return okay(p.reports.length>0&&!errors.length,'Bounded current-runner source report; empty work is not proof of complete coverage');
 }
 if(id==='us_workouts')return okay(p.report?.complete===true&&!(p.report?.failures||[]).length,'Official workout collector must report complete=true; cached rows alone do not suffice');
 if(id==='training_workouts')return okay(p.total>0&&p.completed===p.total&&!(p.failures||[]).length,'Prior-date workout batch must account for every requested historical date');
 return {valid:false,complete:false,reason:'Unsupported proof type'};
}
const maybe=async p=>{try{return JSON.parse((await readFile(p,'utf8')).replace(/^\uFEFF/,''))}catch(e){if(e.code==='ENOENT'||e instanceof SyntaxError)return null;throw e}};
const atomic=async(p,v)=>{const t=p+'.'+process.pid+'.tmp';await writeFile(t,JSON.stringify(v,null,2));await rename(t,p)};
async function outputProof(root,id,job,request,program){try{const path=join(root,job.proof),raw=await readFile(path),m=await stat(path);return {...verifyMaintenanceProof(id,JSON.parse(raw.toString('utf8').replace(/^\uFEFF/,'')),{day:program?.date,notBefore:request.notBefore,mtimeMs:m.mtimeMs,program}),proofFile:job.proof,proofSha256:createHash('sha256').update(raw).digest('hex')}}catch(e){if(e.code==='ENOENT'||e instanceof SyntaxError)return {valid:false,complete:false,proofFile:job.proof,proofSha256:null,reason:'Output absent/invalid'};throw e}}
export async function runCompletionMaintenance(root,{planOnly=false,now=Date.now(),requestedStage}={}){
 root=resolve(root);process.chdir(root);const day=localDay();if(process.argv.some(a=>a.startsWith('--day=')&&a.slice(6)!==day))throw Error('Only today is allowed');
 const dir=join(root,'data/maintenance');await mkdir(dir,{recursive:true});const statePath=join(dir,`completion-maintenance-state-${day}.json`),latest=join(dir,'completion-maintenance-latest.json'),lock=join(dir,'completion-maintenance.lock');
 let handle;try{handle=await open(lock,'wx');await handle.writeFile(JSON.stringify({pid:process.pid,day,startedAt:new Date(now).toISOString()}))}catch(e){if(e.code!=='EEXIST')throw e;const old=await maybe(lock);if(!old||isProcessRunning(old.pid,{before:(await stat(lock)).mtimeMs}))return {day,checkedAt:new Date(now).toISOString(),status:'already_running',morningComplete:false,maintenanceComplete:false,stages:[],unsupported:[]};await unlink(lock);return runCompletionMaintenance(root,{planOnly,now,requestedStage})}
 let gate,waiter;
 try{
  const [morning,night,program,old]=await Promise.all([maybe(join(dir,`morning-${day}.json`)),maybe(join(dir,'state.json')),maybe(join(root,`data/program-cache/${day}.json`)),maybe(statePath)]),jobs=maintenanceJobs(day),{requests,unsupported}=maintenanceRequests({day,morning,night});
  if(requestedStage&&!jobs[requestedStage])throw Error('Stage is not allowlisted');
  const state=old?.day===day?old:{day,attempts:{}};state.attempts||={};
  const report={day,checkedAt:new Date(now).toISOString(),status:'planning',morningComplete:false,maintenanceComplete:false,stages:[],unsupported,actions:[],codexRequired:false,changes:{activeModels:false,promotion:false,historicalForecasts:false,originalReports:false}};
  for(const r of requests){const proof=await outputProof(root,r.id,jobs[r.id],r,program);report.stages.push({...r,status:proof.complete?'complete':proof.valid?'verified_partial':'pending',...proof,attempts:state.attempts[r.id]?.attempts||0})}
  const save=async()=>{const relevant=(source)=>report.stages.filter(s=>s.sources.some(x=>x.startsWith(source+':')));report.morningComplete=morning?.day===day&&(morning.phase==='complete'&&morning.dataComplete===true||!unsupported.some(x=>x.source==='morning')&&relevant('morning').length>0&&relevant('morning').every(s=>s.complete===true));report.maintenanceComplete=night?.day===day&&(night.phase==='complete'&&!(night.errors||[]).length||!unsupported.some(x=>x.source==='night')&&relevant('night').length>0&&relevant('night').every(s=>s.complete===true));report.checkedAt=new Date().toISOString();await atomic(latest,report);await atomic(join(dir,`completion-maintenance-${day}.json`),report);await atomic(statePath,state);return report};
  const eligible=report.stages.filter(s=>!s.complete&&(!requestedStage||s.id===requestedStage)&&retryEligible(state.attempts[s.id],now));
  report.nextStage=eligible[0]?.id||null;
  if(planOnly){report.status='planned';return await save()}
  if(!eligible.length){report.status=requests.length&&report.stages.every(s=>s.complete)?'supported_stages_complete':requests.length?'cooldown_or_attempt_limit':'no_supported_work';return await save()}
  // Do not wait behind or bypass live preparation/training/profile owners.
  for(const name of ['morning.lock','daily.lock','intelligence-training.lock','intraday-collection.lock','program-profiles.lock']){const path=join(dir,name),owner=await maybe(path);if(owner&&isProcessRunning(owner.pid,{before:(await stat(path)).mtimeMs})){report.status='deferred_active_owner';report.blocker={lock:name,pid:owner.pid};return await save()}}
  waiter=registerCollectionWaiter({directory:join(dir,'collection-waiters'),command:'server/run-completion-maintenance.mjs'});if(!waiter.isNext()){report.status='deferred_collection_queue';return await save()}
  gate=tryCollectionGate({directory:dir,inheritedOwner:null});if(!gate.acquired){report.status='deferred_collection_gate';return await save()}
  const selected=eligible[0],job=jobs[selected.id],attempt=state.attempts[selected.id]={attempts:(state.attempts[selected.id]?.attempts||0)+1,lastAttemptAt:new Date(now).toISOString(),status:'running'};
  report.status='running';selected.status='running';await save();
  const {openSync,closeSync}=await import('node:fs');const fd=openSync(join(dir,`completion-maintenance-${day}-${selected.id}.log`),'a');let execution;
  try{execution=await runBoundedCollection(job.script,job.args,{env:{...job.env,HORSERIDE_COLLECTION_OWNER:String(process.pid),HORSERIDE_NO_LISTEN:'1'},timeoutMs:job.timeoutMs,stdio:['ignore',fd,fd]})}catch(e){execution={code:1,error:e.message}}finally{closeSync(fd)}
  const proof=await outputProof(root,selected.id,job,{...selected,notBefore:now},await maybe(join(root,`data/program-cache/${day}.json`)));
  Object.assign(selected,proof,{complete:execution.code===0&&proof.complete===true,status:execution.code===0&&proof.complete?'complete':proof.valid?'verified_partial':'failed',exitCode:execution.code,timedOut:execution.timedOut||false,attempts:attempt.attempts});
  attempt.status=selected.status;attempt.finishedAt=new Date().toISOString();attempt.proofSha256=proof.proofSha256||null;report.actions.push({stage:selected.id,script:job.script,exitCode:execution.code,proofVerified:proof.valid===true,complete:selected.status==='complete'});
  report.status=selected.status==='complete'?'stage_completed':selected.status==='verified_partial'?'partial_output_verified':'stage_failed';await appendFile(join(dir,`completion-maintenance-events-${day}.jsonl`),JSON.stringify({at:new Date().toISOString(),...report.actions[0],reason:proof.reason})+'\n');return await save();
 }catch(error){const failure={day,checkedAt:new Date().toISOString(),status:'failed',morningComplete:false,maintenanceComplete:false,stages:[],unsupported:[{id:'helper_failure',reason:String(error.message).slice(0,300)}],codexRequired:false};await atomic(latest,failure);await atomic(join(dir,`completion-maintenance-${day}.json`),failure);return failure}
 finally{gate?.release?.();waiter?.release?.();await handle?.close();await unlink(lock).catch(()=>{})}
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url))runCompletionMaintenance(resolve(dirname(fileURLToPath(import.meta.url)),'..'),{planOnly:process.argv.includes('--plan'),requestedStage:process.argv.find(a=>a.startsWith('--stage='))?.slice(8)}).then(r=>{console.log(JSON.stringify(r));if(['stage_failed','failed'].includes(r.status))process.exitCode=1}).catch(e=>{console.error(JSON.stringify({status:'failed',error:e.message}));process.exitCode=1});

