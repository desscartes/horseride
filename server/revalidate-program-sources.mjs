import './runtime-env.mjs'
import {DatabaseSync} from 'node:sqlite'
import {readFileSync,writeFileSync,renameSync,mkdirSync,unlinkSync,existsSync} from 'node:fs'
import {resolve} from 'node:path'
import {fileURLToPath} from 'node:url'
import {createHash} from 'node:crypto'
import {readServedProgram,publishProgram} from './served-program.mjs'
import {localDay} from './maintenance-policy.mjs'
import {bindCsvToRankedProgram,programInputDigest,applySourceRevalidation,sourceParserBasis,nonMarketCsvDigest,invalidateSourceProof,applyChangedPrimaryProgram} from './program-source-revalidation.mjs'
import {sourceParserBasisSha256} from './program-source-csv.mjs'
import {isProcessRunning} from './process-liveness.mjs'
import {runBoundedCollection} from './bounded-collection-worker.mjs'
const root=fileURLToPath(new URL('../',import.meta.url));process.chdir(root)
const day=process.argv.find(a=>/^\d{4}-\d{2}-\d{2}$/.test(a))||localDay(),cityArg=process.argv.find(a=>a.startsWith('--city='))?.slice(7),repair=process.argv.includes('--repair-changed')
const dir='data/maintenance',path=`${dir}/program-source-revalidation-${day}.json`,lock=`${dir}/program-source-revalidation-${day}.lock`,digest=t=>createHash('sha256').update(t).digest('hex'),key=s=>decodeURIComponent(String(s)).toLocaleLowerCase('tr-TR').normalize('NFD').replace(/\p{Diacritic}/gu,'').replace(/[^a-z0-9]/g,'')
mkdirSync(dir,{recursive:true})
const read=p=>JSON.parse(readFileSync(p,'utf8').replace(/^\uFEFF/,'')),save=(p,x)=>{const t=p+'.'+process.pid+'.tmp';writeFileSync(t,JSON.stringify(x,null,2));renameSync(t,p)}
const featureFiles=['ranking.mjs','performance-features.mjs','intelligence-features.mjs','pedigree-features.mjs','australian-features.mjs','pace-features.mjs'];const featureCode=featureFiles.map(n=>readFileSync('server/'+n,'utf8')).join('\n'),featureSourceSha256=digest(featureCode);
const report={day,checkedAt:new Date().toISOString(),pid:process.pid,primaryProgramOnly:true,modelRetrained:false,rankingRecomputed:false,weatherRevalidated:false,rows:[]}
async function main(){
 if(day!==localDay())throw Error('Source repair is current-day only; historical programs are preserved')
 if(existsSync(lock)){const old=read(lock);if(isProcessRunning(old.pid)){console.log(JSON.stringify({...report,status:'already_running',owner:old.pid}));process.exitCode=3;return}unlinkSync(lock)}
 writeFileSync(lock,JSON.stringify({pid:process.pid,startedAt:report.checkedAt}),{flag:'wx'})
 let db
 try{
  const program=readServedProgram(day);if(!program?.races?.length)throw Error('Current program snapshot missing')
  if(sourceParserBasis(readFileSync('server/index.mjs','utf8').replaceAll('\r\n','\n'))!==sourceParserBasisSha256)throw Error('Serving CSV parser changed; source revalidator must be reviewed')
  if(/\b(?:marketShare|closingOdds|ganyan|agf)\b/i.test(featureCode))throw Error('Market-column exclusion is incompatible with current feature code')
  const cities=[...new Set(program.races.map(r=>r.city))].filter(c=>!cityArg||c===cityArg);if(!cities.length)throw Error('Requested known city missing')
  db=new DatabaseSync(process.env.HORSERIDE_DB||'data/horseride.sqlite',{readOnly:true});db.exec('PRAGMA busy_timeout=1000')
  const lookup=db.prepare('SELECT checksum,raw_content,fetched_at FROM source_snapshots INDEXED BY source_snapshot_profile_lookup WHERE source=? AND provider_url=? AND date=? AND city=? ORDER BY fetched_at DESC LIMIT 20')
  const deadline=AbortSignal.timeout(90000);let next=0
  await Promise.all(Array.from({length:2},async()=>{while(next<cities.length){
   const city=cities[next++],baseline=readServedProgram(day),races=baseline.races.filter(r=>r.city===city),before=baseline.cityFetchedAt?.[city]||baseline.fetchedAt,row={city,beforeSourceFetchedAt:before,rankingAsOf:baseline.fetchedAt,status:'pending'};report.rows.push(row)
   try{
    const urls=(baseline.providerUrls||[]).filter(u=>{try{const x=new URL(u);return x.hostname==='medya-cdn.tjk.org'&&x.pathname.includes('/'+day+'/')&&x.pathname.endsWith('-GunlukYarisProgrami-TR.csv')&&key(decodeURIComponent(x.pathname.split('/').at(-1))).includes(key(city))}catch{return false}})
    if(urls.length!==1)throw Error('Ambiguous or missing official source URL')
    const url=urls[0],prior=baseline.citySourceRevalidation?.[city],semantic=programInputDigest(baseline,city);let pinned,masked,candidates=[]
    if(prior?.semanticInputSha256===semantic&&prior.parserBasisSha256===sourceParserBasisSha256&&prior.featureSourceSha256===featureSourceSha256&&prior.nonMarketCsvSha256){pinned=prior.csvSourceSha256;masked=prior.nonMarketCsvSha256;candidates=prior.baselineCsvCandidatesSha256||[pinned]}
    else{
     const sources=lookup.all('tjk_csv',url,day,city);if(!sources.length||sources.length>=20)throw Error('Original source candidates missing or not bounded')
     const matching=sources.map(source=>({source,bound:bindCsvToRankedProgram(source.raw_content,baseline,city)})).filter(x=>x.bound.ok)
     if(!matching.length)throw Error('No stored CSV exactly matches ranked primary inputs')
     const matrices=new Set(matching.map(x=>nonMarketCsvDigest(x.source.raw_content).nonMarketCsvSha256));if(matrices.size!==1)throw Error('Ambiguous non-market original source cells')
     for(const x of matching)if(x.bound.csvSourceSha256!==x.source.checksum)throw Error('Stored source checksum mismatch')
     pinned=matching[0].source.checksum;masked=[...matrices][0];candidates=matching.map(x=>x.source.checksum);row.pinEstablishedBy='stored_csv_full_primary_input_and_all_non_market_cell_match';row.matchingStoredCsvVersions=matching.length
    }
    const response=await fetch(url,{signal:AbortSignal.any([deadline,AbortSignal.timeout(20000)]),headers:{'User-Agent':'HorseRide/0.1 official source revalidation'}})
    if(!response.ok||new URL(response.url).hostname!=='medya-cdn.tjk.org')throw Error('Official source response rejected: '+response.status)
    let bytes=0;const chunks=[];for await(const chunk of response.body){bytes+=chunk.length;if(bytes>2*1024*1024)throw Error('CSV source exceeds limit');chunks.push(chunk)}
    const text=Buffer.concat(chunks).toString('utf8'),verifiedAt=new Date().toISOString(),sha=digest(text)
    const evidenceDir=`/source-revalidation-evidence/${day}`;mkdirSync(evidenceDir,{recursive:true});const evidenceFile=`${evidenceDir}/${key(city)}-${sha}.csv`;if(!existsSync(evidenceFile))writeFileSync(evidenceFile,text);row.actualSourceEvidenceFile=evidenceFile;row.httpResponse={status:response.status,date:response.headers.get('date'),age:response.headers.get('age'),etag:response.headers.get('etag'),lastModified:response.headers.get('last-modified')}
    row.originalCsvSha256=pinned;row.actualCsvSha256=sha;row.sourceUrl=url
    const matrix=nonMarketCsvDigest(text);row.excludedColumns=matrix.excludedColumns;row.byteIdentical=sha===pinned;row.nonMarketCsvSha256=matrix.nonMarketCsvSha256
    if(matrix.nonMarketCsvSha256!==masked){row.status='source_changed_rerank_required';row.actualFetchedAt=verifiedAt;const current=readServedProgram(day);if(programInputDigest(current,city)===semantic)publishProgram(day,applyChangedPrimaryProgram(current,city,text,{detectedAt:verifiedAt,actualCsvSha256:sha,actualSourceEvidenceFile:evidenceFile,sourceUrl:url}));continue}
    const bound=bindCsvToRankedProgram(text,baseline,city);if(!bound.ok){row.status='source_input_binding_failed';row.binding=bound;continue}
    const current=readServedProgram(day),proof={verifiedAt,csvSourceSha256:sha,semanticInputSha256:bound.semanticInputSha256,parserBasisSha256:sourceParserBasisSha256,sourceUrl:url,actualSourceEvidenceFile:evidenceFile,httpResponse:row.httpResponse,method:'actual_http_complete_primary_inputs_and_non_market_cells_verified',nonMarketCsvSha256:masked,excludedColumns:matrix.excludedColumns,featureSourceSha256,baselineCsvCandidatesSha256:candidates,byteIdentical:sha===pinned,originalProgramFetchedAt:baseline.fetchedAt,rankingRecomputed:false,weatherRevalidated:false}
    publishProgram(day,applySourceRevalidation(current,city,proof));Object.assign(row,{status:'primary_inputs_revalidated',afterSourceFetchedAt:verifiedAt,semanticInputSha256:bound.semanticInputSha256,races:bound.races,runners:bound.runners,modelScoresPreserved:true})
   }catch(e){row.status='verification_blocked';row.reason=e.message}
  }}))
  db.close();db=null
  report.primaryFinishedAt=new Date().toISOString();report.freshCities=report.rows.filter(r=>r.status==='primary_inputs_revalidated').length;report.status=report.freshCities===cities.length?'all_requested_sources_revalidated':'attention_required';report.phase='primary_sources_complete';save(path,report)
  if(repair){const changed=report.rows.find(r=>r.status==='source_changed_rerank_required');if(changed){const cityLock=`${dir}/program-city-${day}-${changed.city}.lock`;let owner;try{owner=read(cityLock)}catch{}
   if(owner&&isProcessRunning(owner.pid))report.rerankRepair={city:changed.city,status:'existing_city_worker_running',owner:owner.pid}
   else{report.phase='bounded_city_repair_running';report.rerankRepair={city:changed.city,status:'running',startedAt:new Date().toISOString()};save(path,report);const result=await runBoundedCollection('server/program-city-refresh.mjs',[day,changed.city],{timeoutMs:600000});report.rerankRepair={city:changed.city,...result};report.cityPreparationReportedSuccess=result.code===0}
  }}
  report.phase='complete';report.finishedAt=new Date().toISOString();report.freshCities=report.rows.filter(r=>r.status==='primary_inputs_revalidated').length;report.status=report.freshCities===cities.length?'all_requested_sources_revalidated':'attention_required';save(path,report);console.log(JSON.stringify(report));process.exitCode=report.status==='all_requested_sources_revalidated'?0:2
 }finally{db?.close();if(existsSync(lock)&&read(lock).pid===process.pid)unlinkSync(lock)}
}
main().catch(e=>{report.status='failed';report.reason=e.message;save(path,report);console.log(JSON.stringify(report));process.exitCode=3})




