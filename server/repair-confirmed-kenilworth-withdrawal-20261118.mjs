import {readFileSync,writeFileSync,mkdirSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {readServedProgram,publishProgram} from './served-program.mjs'
import {applyChangedPrimaryProgram,programInputDigest,nonMarketCsvDigest} from './program-source-revalidation.mjs'
const day='2026-11-18',city='Kenilworth Guney Afrika',p=readServedProgram(day),proof=p.citySourceRevalidation[city],u=proof.sourceUrl
const response=await fetch(u,{signal:AbortSignal.timeout(20000),headers:{'User-Agent':'HorseRide/0.1 official source revalidation'}});if(!response.ok)throw Error('Official source unavailable')
const csv=await response.text(),sha=createHash('sha256').update(csv).digest('hex'),detectedAt=new Date().toISOString()
const current=readServedProgram(day);if(programInputDigest(current,city)!==programInputDigest(p,city))throw Error('Concurrent city input change; retry')
const updated=applyChangedPrimaryProgram(current,city,csv,{detectedAt,actualCsvSha256:sha,sourceUrl:u})
const race=updated.races.find(r=>r.city===city&&Number(r.no)===1),horse=race.horses.find(h=>Number(h.no)===1)
if(!horse||!/^TWEED MAN\s*\(koşmaz\)$/i.test(horse.name)||!horse.outOfRace)throw Error('Expected withdrawn horse identity not verified')
const unaffected=current.races.filter(r=>r.city!==city||Number(r.no)!==1),after=updated.races.filter(r=>r.city!==city||Number(r.no)!==1)
if(JSON.stringify(unaffected)!==JSON.stringify(after))throw Error('Unexpected unrelated race changes')
publishProgram(day,updated)
const receipt={day,city,raceNo:1,horseNo:1,horseName:horse.name,detectedAt,actualCsvSha256:sha,sourceUrl:u,withdrawalConfirmed:true,affectedRaceRankingSource:race.rankingSource,affectedRaceProbabilitiesCleared:race.horses.every(h=>h.probability===null),otherRacesPreserved:true,predictionHistoryRewritten:false}
writeFileSync('data/maintenance/kenilworth-withdrawal-2026-11-18.json',JSON.stringify(receipt,null,2));console.log(JSON.stringify(receipt))
