import {createHash} from 'node:crypto'
import {parseRevalidationCsv} from './program-source-csv.mjs'
const hash=v=>createHash('sha256').update(typeof v==='string'?v:JSON.stringify(v)).digest('hex')
const text=v=>v==null?'':String(v).normalize('NFC')
const num=v=>v==null||v===''?null:Number.isFinite(Number(v))?Number(v):null
const raceFields=['no','time','type','conditions','distance','surface']
const horseText=['name','age','sire','dam','jockey','trainer','lastSix']
const horseNumber=['no','weight','start','daysSinceRace','bestTimeSeconds','handicapRating']
function csvHandicap(h){const i=h.sourceData.headers.findIndex(x=>x==='H'||x==='HP');return i>=0&&Number.isFinite(Number(h.sourceData.values[i]))?Number(h.sourceData.values[i]):null}
function canonicalRace(r,fromCsv=false){
 const horses=r.horses.filter(h=>!h.outOfRace).map(h=>{
  const out={};for(const k of horseText)out[k]=text(h[k]);for(const k of horseNumber)out[k]=num(k==='handicapRating'&&fromCsv?csvHandicap(h):h[k]);out.outOfRace=Boolean(h.outOfRace);return out
 }).sort((a,b)=>a.no-b.no)
 const prizeMoney=r.prizeMoney?{source:text(r.prizeMoney.source),prizes:r.prizeMoney.prizes.map(p=>({position:num(p.position),amount:num(p.amount),currency:text(p.currency)}))}:null
 return {...Object.fromEntries(raceFields.map(k=>[k,k==='no'?num(r[k]):text(r[k])])),prizeMoney,horses}
}
export function programInputDigest(program,city){const races=program.races.filter(r=>r.city===city).map(r=>canonicalRace(r)).sort((a,b)=>a.no-b.no);return hash(races)}
export function bindCsvToRankedProgram(textCsv,program,city){
 if(program?.source!=='tjk_csv'&&program?.citySources?.[city]!=='tjk_csv')return {ok:false,reason:'unverified_ranked_program_source'}
 const p=parseRevalidationCsv(textCsv),races=program.races.filter(r=>r.city===city)
 if(races.some(r=>r.modelPending||r.rankingSource==='pending_model_enrichment'))return {ok:false,reason:'model_enrichment_pending'}
 const expected=program.date.split('-').reverse().join('/')
 const first=textCsv.replace(/^\uFEFF/,'').split(/\r?\n/)[0].split(';')
 const cityKey=v=>text(v).toLocaleLowerCase('tr-TR').replace(/\s+/g,'')
 if(p.meetingDate!==program.date||!first.some(x=>x.includes(expected))||cityKey(first[0])!==cityKey(city))return {ok:false,reason:'source_date_or_city_mismatch'}
 if(!p.horseHeaderSeen||!p.races.length||p.races.length!==races.length)return {ok:false,reason:'race_count_or_table_mismatch'}
 const source=p.races.map(r=>canonicalRace(r,true)).sort((a,b)=>a.no-b.no),ranked=races.map(r=>canonicalRace(r)).sort((a,b)=>a.no-b.no)
 if(source.some(r=>!r.horses.length||new Set(r.horses.map(h=>h.no)).size!==r.horses.length)||ranked.some(r=>new Set(r.horses.map(h=>h.no)).size!==r.horses.length))return {ok:false,reason:'empty_or_ambiguous_runner_identity'}
 if(JSON.stringify(source)!==JSON.stringify(ranked))return {ok:false,reason:'ranked_program_primary_inputs_differ',sourceSemanticSha256:hash(source),rankedSemanticSha256:hash(ranked)}
 return {ok:true,csvSourceSha256:hash(textCsv),semanticInputSha256:hash(ranked),races:races.length,runners:ranked.reduce((n,r)=>n+r.horses.length,0)}
}
export function applySourceRevalidation(program,city,proof){
 if(programInputDigest(program,city)!==proof.semanticInputSha256)throw Error('Program changed during source verification')
 return {...program,cityFetchedAt:{...program.cityFetchedAt,[city]:proof.verifiedAt},citySources:{...program.citySources,[city]:'tjk_csv'},citySourceRevalidation:{...program.citySourceRevalidation,[city]:proof},citySourceChanges:{...program.citySourceChanges,[city]:null},cityModelPending:{...program.cityModelPending,[city]:false}}
}
export function sourceParserBasis(textIndex){
 const parts=[];for(const n of ['normalizeDateToken','extractMeetingDate','extractRaceHeader','extractDistance','extractSurface','findCsvColumn','normalizeText','parseNumber','parseAgf','parseTime','parseCsv']){
  const start=textIndex.indexOf('function '+n+'(');if(start<0)return null;const end=textIndex.indexOf('\n}',start);if(end<0)return null;parts.push(textIndex.slice(start,end+2).replaceAll('\r\n','\n'))
 }return hash(parts.join('\n\n'))
}

// Market columns are not present in any current serving feature vector.
// Every other CSV cell, including prizes, owner and S20, remains covered.
export const excludedMarketColumns=['AGF','Gny','Ganyan']
export function nonMarketCsvDigest(csv){
 let header=null;const excluded=new Set(),rows=csv.replace(/^\uFEFF/,'').split(/\r?\n/).map(line=>{
  const cells=line.split(';').map(c=>c.trim())
  if(cells[0]==='At No')header=cells
  if(header&&/^\d+$/.test(cells[0]))for(let i=0;i<header.length;i++)if(excludedMarketColumns.some(x=>x.toLocaleLowerCase('tr-TR')===header[i].toLocaleLowerCase('tr-TR'))){excluded.add(header[i]);cells[i]='<excluded-market-column>'}
  return cells
 })
 return {nonMarketCsvSha256:hash(rows),excludedColumns:[...excluded].sort()}
}
export function invalidateSourceProof(program,city,change){
 return {...program,citySources:{...program.citySources,[city]:'source_changed_pending_rerank'},citySourceChanges:{...program.citySourceChanges,[city]:{...change,status:'source_changed_pending_rerank',previousSemanticInputSha256:programInputDigest(program,city)}}}
}

export function applyChangedPrimaryProgram(program,city,csv,change){
 const parsed=parseRevalidationCsv(csv),cityKey=v=>String(v).toLocaleLowerCase('tr-TR').replace(/\s+/g,'');const first=csv.replace(/^\uFEFF/,'').split(/\r?\n/)[0].split(';')[0]
 if(parsed.meetingDate!==program.date||cityKey(first)!==cityKey(city)||!parsed.horseHeaderSeen||!parsed.races.length||parsed.races.some(r=>!r.horses.length))throw Error('Changed program source identity missing')
 const old=program.races.filter(r=>r.city===city),foreign=program.meetings?.find(m=>m.city===city)?.foreign
 const races=parsed.races.map(r=>{const prior=old.find(x=>Number(x.no)===Number(r.no));if(prior&&JSON.stringify(canonicalRace(prior))===JSON.stringify(canonicalRace(r,true)))return prior;return {...r,city,foreign,scheduledDate:prior?.scheduledDate||program.date,rankingSource:'pending_model_enrichment',modelPending:true,horses:r.horses.map(h=>({...h,handicapRating:csvHandicap(h),probability:null,independentScore:null,rankingScore:null}))}})
 const invalid=invalidateSourceProof(program,city,change)
 return {...invalid,cityFetchedAt:{...invalid.cityFetchedAt,[city]:change.detectedAt},cityModelPending:{...invalid.cityModelPending,[city]:true},races:[...program.races.filter(r=>r.city!==city),...races]}
}


