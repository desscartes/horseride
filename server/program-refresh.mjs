process.env.HORSERIDE_NO_LISTEN='1'
process.env.HORSERIDE_FAST_PROGRAM='1'
const date=process.argv[2]
if(/^\d{4}-\d{2}-\d{2}$/.test(date)&&process.env.HORSERIDE_PROGRAM_REVALIDATE_FIRST==='1'){
 const {readServedProgram}=await import('./served-program.mjs')
 const {useFastRevalidation}=await import('./program-refresh-policy.mjs')
 const {spawnSync}=await import('node:child_process')
 const result=useFastRevalidation(readServedProgram(date),{enabled:true,run:()=>spawnSync(process.execPath,['--use-system-ca','server/revalidate-program-sources.mjs',date],{windowsHide:true,timeout:100000,maxBuffer:2*1024*1024,encoding:'utf8',stdio:['ignore','pipe','pipe']})})
 if(result.used){process.send?.({ok:true,source:result.source,rankingRecomputed:false});process.disconnect?.();console.log(JSON.stringify({date,...result}));process.exit(0)}
 console.error('Primary source revalidation did not suffice:',JSON.stringify(result))
}
if(/^\d{4}-\d{2}-\d{2}$/.test(date)){
 const {spawnSync}=await import('node:child_process')
 const basic=spawnSync(process.execPath,['--use-system-ca','server/recover-stored-program.mjs',date],{windowsHide:true,timeout:10000,stdio:['ignore','ignore','pipe']})
 if(basic.error)console.error('Stored program recovery:',basic.error.message)
}

const {buildFreshProgramPayload,enrichPublishedProfiles}=await import('./index.mjs')
const {publishProgram}=await import('./served-program.mjs')
const {retrySqliteBusy}=await import('./sqlite-retry.mjs')

try{
 if(!/^\d{4}-\d{2}-\d{2}$/.test(date))throw Error('Invalid program date')
 const payload=await retrySqliteBusy(()=>buildFreshProgramPayload(new Date(`${date}T12:00:00`),'Tümü'))
 publishProgram(date,payload)
 process.send?.({ok:true});process.disconnect?.()
 if(process.env.HORSERIDE_PROGRAM_ONLY==='1')process.exit(0)
 const {spawnSync}=await import('node:child_process')
 const jockeyRefresh=spawnSync(process.execPath,['--use-system-ca','server/refresh-jockey-context.mjs',date],{windowsHide:true,stdio:'inherit',timeout:180000,env:process.env})
 if(jockeyRefresh.status!==0)console.error('Jockey context refresh incomplete:',jockeyRefresh.error?.message||jockeyRefresh.status)
 const {captureApplicationTickets}=await import('./application-report-service.mjs')
 await Promise.all([retrySqliteBusy(()=>captureApplicationTickets(date)),retrySqliteBusy(()=>enrichPublishedProfiles(date))])
 const {refreshSurpriseEvidence}=await import('./refresh-surprise-evidence.mjs')
 refreshSurpriseEvidence(date)
}catch(error){console.error('Program refresh failed:',error.message);process.send?.({ok:false,error:error.message});process.disconnect?.();process.exitCode=1}

