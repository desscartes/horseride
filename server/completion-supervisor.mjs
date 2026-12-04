import {readFile,writeFile,rename,mkdir,open,unlink,appendFile,stat} from 'node:fs/promises';
import {resolve,join,sep} from 'node:path';import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';import {execFile} from 'node:child_process';import {promisify} from 'node:util';
import {verifyMaintenanceProof} from './run-completion-maintenance.mjs';
import {localDay} from './maintenance-policy.mjs';import {isProcessRunning} from './process-liveness.mjs';import {inspectFinalQuality} from './history-final-quality.mjs';
const exec=promisify(execFile),ROOT='D:/Apps/HorseRide';
export const agentNames=['operations','publications','history','morning','maintenance','stock'];
const stamp=r=>r?.checkedAt||r?.finishedAt||r?.startedAt;
export function freshReport(r,day,now,maxAge=15*60000){const t=Date.parse(stamp(r));return !!r&&r.day===day&&Number.isFinite(t)&&t<=now+60000&&now-t<=maxAge;}
export function assessCompletion({day,now,ops,delivery,history,quality,morning,maintenance,stock,recovery}){
 const hour=Number(new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/Istanbul',hour:'2-digit',hourCycle:'h23'}).format(new Date(now))),rows=[];
 const add=(id,status,evidence,action=null)=>rows.push({id,status,evidence,action});
 const opsFresh=freshReport(ops,day,now),pubFresh=freshReport(delivery,day,now);
 add('operations_agent',opsFresh?'complete':'stale',stamp(ops),opsFresh?null:'operations');
 add('publication_agent',pubFresh?'complete':'stale',stamp(delivery),pubFresh?null:'publications');
 const programOK=opsFresh&&ops.coverage?.expectedMeetings>0&&ops.coverage.apiMeetings>=ops.coverage.expectedMeetings&&ops.coverage.apiRaces>=ops.coverage.expectedRaces&&!ops.needsProgramRepair;
 add('application_program',programOK?'complete':'blocked',ops?.coverage,programOK?null:'sources');
 for(const scope of ['domestic','foreign']){const c=opsFresh&&ops.contracts?.find(c=>c.id==='race_scope:'+scope),done=c?.phase==='published'&&c.permalinks?.length>0;add('race_'+scope,done?'complete':hour<9?'pending':'blocked',c||null,done?null:'publisher');}
 const audits=opsFresh&&ops.publicationContent,contentKnown=Array.isArray(audits)&&['domestic','foreign'].every(scope=>audits.some(q=>q.scope===scope)),contentOK=contentKnown&&audits.every(q=>q.status==='passed'&&q.coverageComplete!==false);
 add('race_content_quality',contentOK?'complete':contentKnown?'blocked':hour<12?'pending':'blocked',audits||null,contentKnown?null:'operations');
 const c=opsFresh&&ops.contracts?.find(c=>c.id==='daily_history'),published=c?.phase==='published'&&c.permalinks?.length>0;
 const ready=history?.day===day&&['waiting_for_publication_hour','ready_for_publication','publication_pending'].includes(history.status)&&quality?.approved===true;
 add('video_quality',published||ready?'complete':'blocked',{status:history?.status,approved:quality?.approved===true,hash:quality?.actual?.videoSha256},published||ready?null:'history');
 add('daily_video',published?'complete':ready&&hour<10?'scheduled':hour<12?'pending':'blocked',c||null,published||ready&&hour<10?null:'history');
 // Finished timestamps do not turn partial stages into successful delivery.
 for(const [id,r,due]of [['morning_preparation',morning,9],['nightly_maintenance',maintenance,6]]){const recovered=recovery?.day===day&&(id==='morning_preparation'?recovery.morningComplete:recovery.maintenanceComplete)===true;const done=recovered||r?.day===day&&r?.finishedAt&&['complete','completed'].includes(r.phase||r.status);add(id,done?'complete':hour<due?'not_due':'blocked',{day:r?.day,phase:r?.phase,finishedAt:r?.finishedAt},done||hour<due?null:'maintenance');}
 if(history?.day===day&&history.status==='source_bank_empty')add('video_source_bank','blocked',{status:history.status,reason:history.reason},'source_bank');
 const stockRows=stock?.days||[],stockOK=stockRows.length>=7&&stockRows.every(r=>r.status==='preflight_passed');
 add('weekly_video_stock',stockOK?'complete':'blocked',{checkedAt:stock?.checkedAt,ready:stockRows.filter(r=>r.status==='preflight_passed').length,missing:stockRows.filter(r=>r.status==='source_package_missing').map(r=>r.day)},stockOK?null:'history');
 return {day,checkedAt:new Date(now).toISOString(),allComplete:rows.every(r=>r.status==='complete'),status:rows.some(r=>['blocked','stale'].includes(r.status))?'unfinished':rows.every(r=>r.status==='complete')?'complete':'scheduled',requirements:rows,requestedActions:[...new Set(rows.map(r=>r.action).filter(Boolean))],codexRequired:false};
}
export function allowRepair({action,lastAttempt,now,running=false}){return ['operations','publications','history','publisher','sources','source_bank','maintenance'].includes(action)&&!running&&(!lastAttempt||now-Date.parse(lastAttempt)>=15*60000);}
const maybe=async p=>{try{const raw=await readFile(p,'utf8');return JSON.parse(raw.charCodeAt(0)===65279?raw.slice(1):raw);}catch(e){if(e.code==='ENOENT')return null;if(e instanceof SyntaxError)return {status:'invalid_json',evidenceFile:p,readError:'Invalid JSON; never counted complete'};throw e;}};
const atomic=async(p,v)=>{const temp=p+'.'+process.pid+'.tmp';await writeFile(temp,JSON.stringify(v,null,2));await rename(temp,p);};
export async function verifyRecoveryClaims(root,report,day){
 if(!report||report.day!==day||(!report.morningComplete&&!report.maintenanceComplete))return report;
 const program=await maybe(join(root,`data/program-cache/${day}.json`)),failures=[];
 const candidates=(report.stages||[]).filter(s=>s.status==='complete');
 for(const stage of candidates){
  try{
   const path=resolve(root,stage.proofFile||''),dataRoot=resolve(root,'data')+sep;
   if(!path.startsWith(dataRoot)||!stage.proofSha256)throw Error('Missing or out-of-scope evidence');
   const raw=await readFile(path),hash=createHash('sha256').update(raw).digest('hex');
   if(hash!==stage.proofSha256)throw Error('Evidence hash changed');
   const content=JSON.parse(raw.toString('utf8').replace(/^\uFEFF/,'')),meta=await stat(path);
   const checked=verifyMaintenanceProof(stage.id,content,{day,notBefore:stage.notBefore||0,mtimeMs:meta.mtimeMs,program});
   if(!checked.valid||!checked.complete)throw Error(checked.reason||'Evidence does not prove completion');
  }catch(e){failures.push({id:stage.id,reason:String(e.message).slice(0,160)});}
 }
 const verified=candidates.length>0&&!failures.length;
 return {...report,morningComplete:report.morningComplete===true&&verified,maintenanceComplete:report.maintenanceComplete===true&&verified&&!(report.unsupported||[]).length,upperProofValidation:{verified,failures}};
}
export async function supervise(root=ROOT,{now=Date.now(),repair=true}={}){
 const dir=join(root,'data/maintenance'),day=localDay(new Date(now));await mkdir(dir,{recursive:true});const lock=join(dir,'completion-supervisor.lock');let handle;
 try{handle=await open(lock,'wx');await handle.writeFile(JSON.stringify({pid:process.pid,startedAt:new Date(now).toISOString()}));}catch(e){if(e.code!=='EEXIST')throw e;const o=await maybe(lock);if(!o||isProcessRunning(o.pid))return {status:'already_running'};await unlink(lock);return supervise(root,{now,repair});}
 try{
 const files={operations:'operations-control-latest.json',publications:'publication-watchdog-latest.json',history:'daily-history-engine.json',morning:`morning-${day}.json`,maintenance:'state.json',stock:'history-rolling-stock.json',recovery:`completion-maintenance-${day}.json`};const reports={};await mkdir(join(dir,'agent-mailbox'),{recursive:true});
 for(const [id,file] of Object.entries(files)){const r=await maybe(join(dir,file));reports[id]=r;const raw=r?JSON.stringify(r):'';await atomic(join(dir,'agent-mailbox',id+'.json'),{agentId:id,day:r?.day||null,reportedAt:stamp(r)||null,collectedAt:new Date(now).toISOString(),status:r?.status||r?.phase||'missing',evidence:{path:file,sha256:raw?createHash('sha256').update(raw).digest('hex'):null}});}
 reports.recovery=await verifyRecoveryClaims(root,reports.recovery,day);
 let quality=null;const folder=reports.history?.directory;if(folder&&resolve(folder).toLowerCase().startsWith(resolve(root,'data/instagram').toLowerCase()+'\\'))quality=await inspectFinalQuality(folder);
 const result=assessCompletion({day,now,ops:reports.operations,delivery:reports.publications,history:reports.history,quality,morning:reports.morning,maintenance:reports.maintenance,stock:reports.stock,recovery:reports.recovery});
 const prior=await maybe(join(dir,'completion-supervisor-state.json'))||{attempts:{}};prior.attempts||={};result.actions=[];
 // Fixed local repair entry points only. They own their locks, quality and publication guards.
 const actions={maintenance:['server/run-completion-maintenance.mjs',day],operations:['server/operations-control-agent.mjs'],publications:['server/publication-watchdog.mjs'],publisher:['server/publication-watchdog.mjs'],sources:['server/revalidate-program-sources.mjs',day,'--repair-changed']};
 for(const action of new Set(result.requestedActions.map(a=>a==='publisher'?'publications':a))){
 const lockNames={operations:'operations-control.lock',publications:'publication-watchdog.lock',sources:'program-source-revalidation.lock',maintenance:'completion-maintenance.lock'};
 prior.repairVersions||={};
 const versionFiles=action==='source_bank'?['server/dispatch-history-sources.ps1','server/run-history-source-task.py']:action==='history'?['server/dispatch-daily-history.ps1']:actions[action]?[actions[action][0],'server/dispatch-completion-repair.ps1']:[];
 const version=createHash('sha256');for(const f of versionFiles){try{version.update(await readFile(join(root,f)));}catch(e){if(e.code!=='ENOENT')throw e;}}
 const versionHash=version.digest('hex');if(prior.repairVersions[action]!==versionHash){delete prior.attempts[action];prior.repairVersions[action]=versionHash;}
 const owner=lockNames[action]?await maybe(join(dir,lockNames[action])):null;
 const sourceOwner=action==='source_bank'?await maybe(join(dir,'history-source-worker.json')):null;
 const sourceAge=now-Date.parse(sourceOwner?.checkedAt||sourceOwner?.startedAt||'');
 const running=Boolean(owner?.pid&&isProcessRunning(owner.pid))||Boolean(action==='source_bank'&&sourceOwner?.status==='running'&&sourceAge>=0&&sourceAge<25*60000&&isProcessRunning(sourceOwner.pid));
 if(running){result.actions.push({action,status:'running_not_duplicated',pid:owner?.pid||sourceOwner?.pid});continue;}
 if(!repair||!allowRepair({action,lastAttempt:prior.attempts[action],now})){result.actions.push({action,status:repair?'cooldown':'diagnostic_only'});continue;}
 prior.attempts[action]=new Date(now).toISOString();await atomic(join(dir,'completion-supervisor-state.json'),prior);
 try{
  if(action==='source_bank'){await exec('C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe',['-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',join(root,'server/dispatch-history-sources.ps1')],{windowsHide:true,timeout:15000,maxBuffer:5000});result.actions.push({action,status:'source_repair_dispatched_not_completed'});}
  else if(action==='history'){await exec('C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe',['-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',join(root,'server/dispatch-daily-history.ps1')],{windowsHide:true,timeout:15000,maxBuffer:5000});result.actions.push({action,status:'existing_locked_dispatch_requested'});}
  else {const args=actions[action];if(!args||!(await maybeFile(join(root,args[0])))){delete prior.attempts[action];await atomic(join(dir,'completion-supervisor-state.json'),prior);result.actions.push({action,status:'repair_entrypoint_unavailable'});continue;}
   // Dispatch via WMI, independent of the short watchdog task; never shell-build arbitrary input.
   await exec('C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe',['-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',join(root,'server/dispatch-completion-repair.ps1'),'-Action',action,'-Day',day],{windowsHide:true,timeout:15000,maxBuffer:2000});result.actions.push({action,status:'repair_dispatched_not_complete'});
  }
 }catch(e){result.actions.push({action,status:'repair_failed',reason:String(e.stderr||e.message).slice(-500)});}
 }
 // A dispatch never changes a requirement to complete. The next observed evidence must prove it.
 result.repairLimits='No invented data, quality bypass, duplicate publication, model promotion or unsupported source-rights acquisition.';
 const failedVideo=result.requirements.find(r=>r.id==='daily_video'&&r.status==='blocked');
 const incidentPath=join(dir,'video-delivery-incident.json'),oldIncident=await maybe(incidentPath);
 if(failedVideo){await atomic(incidentPath,{status:'unresolved',firstObservedAt:oldIncident?.status==='unresolved'?oldIncident.firstObservedAt:new Date(now).toISOString(),checkedAt:new Date(now).toISOString(),day,blocker:reports.history?.status,sourceCuration:await maybe(join(dir,'history-auto-curator.json')),sourceWorker:await maybe(join(dir,'history-source-worker.json')),actions:result.actions,published:false});}
 else if(oldIncident?.status==='unresolved'&&result.requirements.find(r=>r.id==='daily_video')?.status==='complete'){await atomic(incidentPath,{...oldIncident,status:'resolved',resolvedAt:new Date(now).toISOString()});}
 await atomic(join(dir,'completion-supervisor-latest.json'),result);await atomic(join(dir,`completion-ledger-${day}.json`),result);await appendFile(join(dir,`completion-events-${day}.jsonl`),JSON.stringify(result)+'\n');
 await writeFile(join(dir,'completion-alert.txt'),result.requirements.filter(r=>r.status!=='complete').map(r=>r.id+': '+r.status).join('\r\n')||'All required work independently verified.');return result;
 }finally{await handle?.close();await unlink(lock).catch(()=>{});}
}
async function maybeFile(p){try{await readFile(p);return true;}catch(e){if(e.code==='ENOENT')return false;throw e;}}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const deadline=setTimeout(async()=>{try{await atomic(join(ROOT,'data/maintenance/completion-supervisor-failure.json'),{at:new Date().toISOString(),status:'timed_out',reason:'Upper verification exceeded 180 seconds; no completion was claimed.'})}finally{process.exit(1)}},180000);deadline.unref();
 supervise(undefined,{repair:!process.argv.includes('--diagnostic-only')}).then(r=>console.log(JSON.stringify({status:r.status,allComplete:r.allComplete,actions:r.actions}))).catch(async e=>{console.error(e.message);await atomic(join(ROOT,'data/maintenance/completion-supervisor-failure.json'),{at:new Date().toISOString(),status:'failed',reason:String(e.message).slice(0,200)});process.exitCode=1;}).finally(()=>clearTimeout(deadline));
}

