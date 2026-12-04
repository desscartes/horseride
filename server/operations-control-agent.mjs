import {readFile,writeFile,rename,mkdir,open,unlink,readdir,appendFile,stat} from 'node:fs/promises';
import {resolve,join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFile} from 'node:child_process';
import {promisify} from 'node:util';
import {createHash} from 'node:crypto';
import {auditScopeContent} from './instagram-news/daily-scope-content.mjs';
import {inspectFinalQuality} from './history-final-quality.mjs';


import {isProcessRunning} from './process-liveness.mjs';
const exec=promisify(execFile);
const dayAt=now=>new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/Istanbul',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date(now));
const hourAt=now=>Number(new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/Istanbul',hour:'2-digit',hourCycle:'h23'}).format(new Date(now)));
export function expectedProgramCoverage(expected,program){
 const byCity=new Map(expected.map(x=>[x.city,x]));
 for(const city of new Set((program?.races||[]).map(r=>r.city))){const n=program.races.filter(r=>r.city===city).length;if(!byCity.has(city)||byCity.get(city).races<n)byCity.set(city,{city,races:n})}
 for(const m of program?.meetings||[]){if(m.cancelled===true&&m.cancellationVerified===true)continue;if(m.city&&!byCity.has(m.city))byCity.set(m.city,{city:m.city,races:Math.max(1,Number(m.raceCount)||0)})}
 return [...byCity.values()];
}
export function validDeliveryReceipt(entry,day,now){
 const {manifest:m,publication:p,manifestSha256}=entry||{};
 if(!m||p?.status!=='published_verified'||p.account!=='ganyan_zekasi'||m.account!=='ganyan_zekasi'||!/^\d+$/.test(p.mediaId||'')||!/^https:\/\/www\.instagram\.com\/(p|reel)\//.test(p.permalink||''))return false;
 if(!manifestSha256||String(p.manifestHash).toLowerCase()!==manifestSha256.toLowerCase())return false;
 const published=Date.parse(p.publishedAt),verified=Date.parse(p.verifiedAt);
 if(!Number.isFinite(published)||!Number.isFinite(verified)||published>now+60000||verified>now+60000||verified<published-60000||dayAt(published)!==day)return false;
 return m.date===day&&(m.contentDay||m.episodeDate||m.date)===day;
}
export function evaluateControl({day,now,health,api,expected=[],program,delivery,verifiedReceipts={},publicationContent=[],history,preflight,rollingStock,historyPolicy={},finalQuality}){
 const issues=[]; const add=(code,detail,severity='critical')=>issues.push({code,severity,detail});
 for(const q of publicationContent)if(q.status!=='passed')add('published_race_content_defects',`${q.scope}: ${q.issueCount} boş veya doğrulanamayan içerik satırı; yayın makbuzu içerik onayı değildir.`);
 for(const q of publicationContent)if(q.status==='passed'&&q.coverageComplete===false)add('race_analysis_coverage_partial',q.scope+': '+(q.excluded?.length||0)+' koşunun yeterli analizi eksik.','warning');
 if(health?.ok!==true)add('api_health_failed','API doğrudan sağlık isteğine yanıt vermedi.');
 const expectedCities=new Set(expected.map(x=>x.city));
 const actual=api?.date===day&&Array.isArray(api.races)?api.races:[];
 const actualCities=new Set(actual.map(x=>x.city));
 if(!actual.length)add('api_program_missing','API bugünün koşu listesini döndürmedi.');
 const absent=[...expectedCities].filter(c=>!actualCities.has(c));
 if(absent.length)add('api_meetings_missing',absent.join(', '));
 const counts=new Map();for(const r of actual)counts.set(r.city,(counts.get(r.city)||0)+1);
 for(const e of expected)if((counts.get(e.city)||0)<e.races&&!absent.includes(e.city))add('api_races_missing',`${e.city}: ${counts.get(e.city)||0}/${e.races} koşu.`);
 if(!expected.length)add('expected_program_unavailable','Bugüne ait kayıtlı kaynak kapsamı yok; tüm program doğrulanmış sayılmadı.');
 if(program?.modelPending===true)add('model_ranking_pending','Program mevcut olsa da model sıralaması tamamlanmadı.');
 for(const [city,change]of Object.entries(program?.citySourceChanges||{}))if(change?.status==='source_changed_pending_rerank')add('program_source_changed_pending',city+': yeni resmî giriş değişti; eski sıralama güncel kabul edilmez.');
 for(const f of program?.failures||[]){
  const kind=String(f.stage||f.phase||f.kind||''),reason=String(f.error||f.reason||f.message||'Kaynak yenilemesi eksik');
  if(/profile|workout|jockey|pedigree|idman/i.test(kind))continue;
  const csvFallback=program?.date===day&&program?.source==='tjk_csv'&&program?.providerUrls?.length>0&&/official_api/i.test(reason)&&expected.length>0&&expected.every(e=>(counts.get(e.city)||0)>=e.races);
  add(csvFallback?'program_source_fallback':'program_source_failure',`${f.city||f.country||'Program'}: ${reason.slice(0,180)}`,csvFallback?'warning':'critical');
 }
 const ages=(program?.races||[]).filter(r=>{const t=Date.parse(`${r.scheduledDate||day}T${String(r.time).replace('.',':')}:00+03:00`);return t>now}).map(r=>({city:r.city,age:now-Date.parse(program?.cityFetchedAt?.[r.city]||program?.fetchedAt)}));
 const stale=[...new Set(ages.filter(x=>!Number.isFinite(x.age)||x.age>120*60000||x.age< -60000).map(x=>x.city))];
 if(stale.length)add('upcoming_source_stale',stale.join(', '));
 const deliveryFresh=delivery?.day===day&&Number.isFinite(Date.parse(delivery.checkedAt))&&now-Date.parse(delivery.checkedAt)>=-60000&&now-Date.parse(delivery.checkedAt)<20*60000;
 const contracts=['race_scope:domestic','race_scope:foreign','daily_history'].map(id=>{
  const row=deliveryFresh?delivery.rows?.find(x=>x.id===id||(id==='daily_history'&&x.id==='friday_gazi')):null;
  let phase=row?.phase||'unknown';
  if(phase==='published'&&!verifiedReceipts[id]){add('delivery_receipt_unverified',id+': doğru gün/hesap/hash/yayın makbuzu doğrulanmadı.');phase='uncertain';}
  if(!row)add('delivery_unknown',id);
  else if(['missed','overdue','uncertain'].includes(phase)||(hourAt(now)>=12&&phase!=='published'&&phase!=='legacy_transition'))add('delivery_missing',`${id}: ${phase} ${row.blocker||''}`.trim());
  return {id,phase,permalinks:verifiedReceipts[id]?.permalinks||[],blocker:row?.blocker||null};
 });
 // A future publish clock does not make an already-failed production healthy.
 const video=contracts.find(x=>x.id==='daily_history'),published=video.phase==='published';
 const blockers=new Set(['source_bank_empty','program_missing','source_package_missing','preflight_revision_required','quality_revision_required','speech_revision_required','story_revision_required','waiting_for_final_quality_review','publication_reconciliation_required','curated_voice_directions_exhausted','failed']);
 if(!published){
  if(blockers.has(video.blocker))add('history_preparation_blocked',String(video.blocker));
  if(history?.day===day&&blockers.has(history.status)&&history.status!==video.blocker)add('history_preparation_blocked',String(history.status));
  if(history?.day===day&&history.status==='waiting_for_voice_retry_cooldown'){
   const retryAt=typeof history.nextEligibleAt==='number'?(history.nextEligibleAt<1e12?history.nextEligibleAt*1000:history.nextEligibleAt):Date.parse(history.nextEligibleAt);
   if(Number.isFinite(retryAt)&&retryAt>now)add('history_voice_retry_cooldown','Kaynaklı ses yönlendirmesinin sonraki güvenli denemesi '+new Date(retryAt).toISOString(),'warning');
   else add('history_voice_retry_due','Ses denemesi bekleme süresi doldu; mevcut kilitli üretici yeniden kontrol edilmeli.');
  }
  const ready=history?.day===day&&['ready_for_publication','publication_pending','waiting_for_publication_hour'].includes(history.status)&&finalQuality?.approved===true;
  const supersedesPreflight=ready&&Date.parse(history.checkedAt)>=Date.parse(preflight?.checkedAt||0);
  if(preflight?.day===day&&blockers.has(preflight.status)&&!supersedesPreflight)add('history_preflight_failed',`${preflight.status}: ${typeof preflight.reason==='string'?preflight.reason:preflight.reason?.type||'Kalite düzeltmesi gerekiyor'}`);
  if(history?.day===day&&['ready_for_publication','publication_pending','waiting_for_publication_hour'].includes(history.status)&&finalQuality?.approved!==true)add('history_final_quality_missing','Hazır bildirilen videonun güncel dosya hashlerine bağlı final onayı yok.');
  const prepHour=historyPolicy.prepStartHour??1,readyHour=historyPolicy.prepReadyByHour??9;
  if(hourAt(now)>=prepHour&&(history?.day!==day||!Number.isFinite(Date.parse(history.checkedAt))||now-Date.parse(history.checkedAt)>20*60000))add('history_worker_stale','Günün video üreticisinden son 20 dakikada geçerli durum yok.');
  if(hourAt(now)>=readyHour&&!ready)add('history_not_ready_by_target','Günün videosu hazırlık son saatinde tüm kalite denetimleriyle hazır değil.');
 }
 if(deliveryFresh)for(const a of delivery.alerts||[])if(a.severity==='critical'&&!issues.some(x=>x.code===a.code))add(a.code,a.reason||a.subject||'Yayın hazırlığı uyarısı');
 const todayStock=rollingStock?.days?.find(x=>x.day===day);
 const supersedesRolling=history?.day===day&&['ready_for_publication','publication_pending','waiting_for_publication_hour'].includes(history.status)&&finalQuality?.approved===true&&Date.parse(history.checkedAt)>=Date.parse(rollingStock?.checkedAt||0);
 if(!published&&todayStock&&blockers.has(todayStock.status)&&!supersedesRolling)add('history_rolling_preflight_failed',day+': '+todayStock.status);
 const needsHistoryRepair=!published&&issues.some(x=>x.severity!=='warning'&&/^(history_|daily_video_|video_future_|weekly_story_)/.test(x.code));
 const pending=contracts.some(x=>!['published','legacy_transition'].includes(x.phase));
 return {day,checkedAt:new Date(now).toISOString(),status:issues.some(x=>x.severity!=='warning')?'attention_required':pending?'scheduled_not_complete':'healthy',issues,contracts,publicationContent,coverage:{expectedMeetings:expected.length,expectedRaces:expected.reduce((n,x)=>n+x.races,0),apiMeetings:actualCities.size,apiRaces:actual.length,missingCities:absent},needsProgramRepair:issues.some(x=>['api_health_failed','api_program_missing','api_meetings_missing','api_races_missing','upcoming_source_stale','expected_program_unavailable','model_ranking_pending','program_source_failure','program_source_changed_pending'].includes(x.code)),needsHistoryRepair,needsPublisher:contracts.some(x=>['due','overdue','missed'].includes(x.phase)||(x.phase==='unknown'&&hourAt(now)>=6)),codexRequired:false,paidCalls:false};
}
export function canRetryHistory({fingerprint,lastFingerprint,lastAttempt,now}){
 if(fingerprint&&fingerprint===lastFingerprint)return false;
 if(fingerprint&&fingerprint!==lastFingerprint)return true;
 return !lastAttempt||now-Date.parse(lastAttempt)>15*60000;
}
export function canStartTask({task,lastAttempt,now,cooldownMs=15*60000}){return !!task&&task.enabled===true&&task.state===3&&(!lastAttempt||now-Date.parse(lastAttempt)>=cooldownMs)}
const maybe=async p=>{try{return JSON.parse((await readFile(p,'utf8')).replace(/^\uFEFF/,''))}catch(e){if(e.code==='ENOENT')return null;throw e}};
const atomic=async(p,v)=>{const tmp=p+'.'+process.pid+'.tmp';await writeFile(tmp,JSON.stringify(v,null,2));await rename(tmp,p)};
async function tasks(start){
 const names=['HorseRide-Intraday-Collection','HorseRide-Instagram-Agent'];
 if(start&&!names.includes(start))throw Error('Task not allowlisted');
 const fixed="$s=New-Object -ComObject Schedule.Service;$s.Connect();$f=$s.GetFolder('\\');";
 const code=start?fixed+`$null=$f.GetTask('${start}').Run($null);'started'`:fixed+"@('HorseRide-Intraday-Collection','HorseRide-Instagram-Agent')|ForEach-Object{$t=$f.GetTask($_);@{name=$_.ToString();state=[int]$t.State;enabled=$t.Enabled;lastRun=$t.LastRunTime.ToUniversalTime().ToString('o');lastResult=$t.LastTaskResult}}|ConvertTo-Json -Compress";
 const r=await exec('C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe',['-NoProfile','-NonInteractive','-Command',code],{windowsHide:true,timeout:10000,maxBuffer:10000});return start?r.stdout.trim():JSON.parse(r.stdout.replace(/^\uFEFF/,''));
}
async function probe(url){try{const r=await fetch(url,{signal:AbortSignal.timeout(8000)});if(!r.ok&&r.status!==202)return null;return await r.json()}catch{return null}}
export async function runControl(root='D:/Apps/HorseRide',{now=Date.now(),repair=true}={}){
 const dir=join(root,'data/maintenance');await mkdir(dir,{recursive:true});const lock=join(dir,'operations-control.lock');let h;
 try{h=await open(lock,'wx');await h.writeFile(JSON.stringify({pid:process.pid,startedAt:new Date(now).toISOString()}))}catch(e){if(e.code!=='EEXIST')throw e;const old=await maybe(lock);if(!old||isProcessRunning(old.pid,{before:(await stat(lock)).mtimeMs}))return {status:'already_running'};await unlink(lock);return runControl(root,{now,repair})}
 try{
  const day=dayAt(now),[program,delivery,prior,health,api,history,preflight,rollingStock,historyPolicy]=await Promise.all([maybe(join(root,`data/program-cache/${day}.json`)),maybe(join(dir,'publication-watchdog-latest.json')),maybe(join(dir,'operations-control-state.json')),probe('http://127.0.0.1:8788/api/health'),probe(`http://127.0.0.1:8788/api/races?date=${day}&city=${encodeURIComponent('Tümü')}`),maybe(join(dir,'daily-history-engine.json')),maybe(join(dir,`daily-history-preflight-${day}.json`)),maybe(join(dir,'history-rolling-stock.json')),maybe(join(root,'data/instagram/daily-history-policy.json'))]);
  let expected=[],sourceError=null;try{
   const query="const {DatabaseSync}=require('node:sqlite');const d=new DatabaseSync(process.argv[1],{readOnly:true});d.exec('PRAGMA busy_timeout=1000');console.log(JSON.stringify(d.prepare('SELECT city,COUNT(*) AS races FROM races WHERE date=? GROUP BY city').all(process.argv[2])));d.close()";
   const r=await exec(process.execPath,['--eval',query,join(root,'data/horseride.sqlite'),day],{windowsHide:true,timeout:6000,maxBuffer:100000});expected=JSON.parse(r.stdout);
  }catch(e){sourceError=e.killed?'Stored source inventory exceeded six seconds':e.message}
  // The current snapshot may hold verified source meetings before DB materialisation completes.
  expected=expectedProgramCoverage(expected,program);
  const verifiedReceipts={},publicationContent=[];const ig=join(root,'data/instagram');
  for(const d of await readdir(ig,{withFileTypes:true})){
   if(!d.isDirectory()||!(/^(daily-scope-|history-)/.test(d.name)))continue;
   const publication=await maybe(join(ig,d.name,'publication.json'));if(!publication)continue;
   let raw;try{raw=await readFile(join(ig,d.name,'manifest.json'))}catch(e){if(e.code==='ENOENT')continue;throw e}
   const manifest=JSON.parse(raw.toString('utf8').replace(/^\uFEFF/,''));
   if(!validDeliveryReceipt({publication,manifest,manifestSha256:createHash('sha256').update(raw).digest('hex')},day,now))continue;
   const id=manifest.kind==='daily_race_scope'&&['domestic','foreign'].includes(manifest.scope)?'race_scope:'+manifest.scope:manifest.kind==='historical_reel'?'daily_history':null;
   if(manifest.kind==='daily_race_scope')publicationContent.push({scope:manifest.scope,...auditScopeContent(await maybe(join(ig,d.name,'snapshot.json')))});
   if(id){verifiedReceipts[id]||={permalinks:[],mediaIds:[]};verifiedReceipts[id].permalinks.push(publication.permalink);verifiedReceipts[id].mediaIds.push(publication.mediaId)}
  }
  let finalQuality=null;
  if(history?.day===day&&['ready_for_publication','publication_pending','waiting_for_publication_hour'].includes(history.status)&&history.directory){const folder=resolve(history.directory);if(folder.toLowerCase().startsWith(ig.toLowerCase()+'\\'))finalQuality=await inspectFinalQuality(folder)}

  const result=evaluateControl({day,now,health:health?{ok:health.service==='horseride-data'||health.ok===true}:null,api,expected,program,delivery,verifiedReceipts,publicationContent,history,preflight,rollingStock,historyPolicy:historyPolicy||{},finalQuality});
  result.expectedCoverageBasis='Current-day stored source entries and served snapshot; not an independent live official-country inventory.';
  if(sourceError)result.issues.push({code:'source_inventory_read_failed',detail:sourceError.slice(0,180)});
  result.actions=[];const state=prior||{attempts:{}};state.attempts||={};
  try{
   result.tasks=await tasks();
   for(const name of ['HorseRide-Intraday-Collection','HorseRide-Instagram-Agent']){
    const task=result.tasks.find(x=>x.name===name),needed=name.includes('Intraday')?result.needsProgramRepair:result.needsPublisher;
    if(needed&&task?.state===4){result.actions.push({task:name,status:'already_running_not_duplicated'});if(now-Date.parse(task.lastRun)>45*60000)result.issues.push({code:'repair_task_long_running',detail:name+' 45 dakikadan uzun süredir çalışıyor; kilit/iş sahibi korunuyor.'})}
    else if(needed&&repair&&canStartTask({task,lastAttempt:state.attempts[name],now})){state.attempts[name]=new Date(now).toISOString();await atomic(join(dir,'operations-control-state.json'),state);try{await tasks(name);result.actions.push({task:name,status:'existing_task_started'})}catch(e){result.actions.push({task:name,status:'start_failed',reason:String(e.message).slice(0,160)})}}
    else if(needed)result.actions.push({task:name,status:repair?'cooldown_or_unavailable':'diagnostic_only'});
   }
  }catch(e){result.issues.push({code:'task_recovery_unavailable',detail:String(e.message).slice(0,160)})}
  let revisionFingerprint=null;
  if(['quality_revision_required','speech_revision_required','story_revision_required','preflight_revision_required','curated_voice_directions_exhausted'].includes(history?.status)){
   const revision=createHash('sha256');revision.update(day+'|'+history.status);
   for(const d of await readdir(ig,{withFileTypes:true})){if(d.isDirectory()&&d.name.startsWith('history-bank-')){const raw=await readFile(join(ig,d.name,'story-package.json')).catch(e=>{if(e.code==='ENOENT')return null;throw e});if(raw){revision.update(d.name);revision.update(raw)}}}
   for(const f of ['daily-history-engine.py','history-motion-native.py','history-final-review-agent.py','history_voice_variants.py','local-speech-review.py']){const data=await readFile(join(root,'server',f)).catch(e=>{if(e.code==='ENOENT')return null;throw e});revision.update(f);if(data)revision.update(data)}
   revisionFingerprint=revision.digest('hex');
  }
  const sameRejectedRevision=revisionFingerprint&&state.historyRevisionFingerprint===revisionFingerprint;
  if(result.needsHistoryRepair&&sameRejectedRevision)result.actions.push({action:'history_existing_dispatch',status:'unchanged_rejected_revision_waiting_for_fix'});
  if(result.needsHistoryRepair&&repair&&canRetryHistory({fingerprint:revisionFingerprint,lastFingerprint:state.historyRevisionFingerprint,lastAttempt:state.attempts.historyDispatch,now})){
   state.attempts.historyDispatch=new Date(now).toISOString();await atomic(join(dir,'operations-control-state.json'),state);
   try{
    const dispatch=await exec('C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe',['-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',join(root,'server/dispatch-daily-history.ps1')],{windowsHide:true,timeout:15000,maxBuffer:5000});
    let outcome;try{outcome=JSON.parse(dispatch.stdout.replace(/^\uFEFF/,'').trim())}catch{outcome={status:'dispatch_completed_unclassified'}}
    if(revisionFingerprint&&outcome.status==='worker_started'){state.historyRevisionFingerprint=revisionFingerprint;await atomic(join(dir,'operations-control-state.json'),state)}
    result.actions.push({action:'history_existing_dispatch',status:outcome.status,pid:outcome.pid||null});
   }
   catch(e){result.issues.push({code:'history_dispatch_failed',severity:'critical',detail:String(e.message).slice(0,160)});result.actions.push({action:'history_existing_dispatch',status:'failed'})}
  }
  result.status=result.issues.some(x=>x.severity!=='warning')?'attention_required':result.contracts.some(x=>!['published','legacy_transition'].includes(x.phase))?'scheduled_not_complete':'healthy';result.repairLimits='No credential changes, lock deletion, PID killing, model promotion, quality auto-approval or direct social Publish. Fixed existing tasks only.';
  await atomic(join(dir,'operations-control-latest.json'),result);await atomic(join(dir,`operations-control-${day}.json`),result);
  await appendFile(join(dir,`operations-control-${day}.jsonl`),JSON.stringify(result)+'\n');
  await writeFile(join(dir,'operations-control-alert.txt'),result.issues.map(x=>x.code+': '+x.detail).join('\r\n')||(result.status==='healthy'?'Uygulama kapsamı ve üç yayın sözleşmesi doğrulandı.':'Yayınlar planlı; üç teslim henüz tamamlanmadı.'),'utf8');
  return result;
 }finally{await h?.close();await unlink(lock).catch(()=>{})}
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url))runControl(undefined,{repair:!process.argv.includes('--diagnostic-only')}).then(r=>console.log(JSON.stringify({status:r.status,coverage:r.coverage,actions:r.actions,issues:r.issues?.length,codexRequired:false}))).catch(async e=>{console.error(e.message);try{await atomic('D:/Apps/HorseRide/data/maintenance/operations-control-failure.json',{at:new Date().toISOString(),status:'failed',reason:String(e.message).slice(0,200)})}catch{}process.exitCode=1});










