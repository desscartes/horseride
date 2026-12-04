import {programInputDigest} from './program-source-revalidation.mjs'
export function revalidationFastPathEligible(program,{enabled=false}={}){
 return Boolean(enabled&&program?.races?.length&&program.modelPending!==true&&program.source==='tjk_csv')
}
export function recentPrimaryRevalidation(program,now=Date.now(),maximumAgeMs=300000){
 const cities=[...new Set((program?.races||[]).map(r=>r.city))];if(!cities.length)return false
 return cities.every(city=>{const p=program.citySourceRevalidation?.[city],age=now-Date.parse(p?.verifiedAt);return Boolean(program.citySourceChanges?.[city]?.status!=='source_changed_pending_rerank'&&p?.semanticInputSha256&&p?.nonMarketCsvSha256&&p?.parserBasisSha256&&p?.featureSourceSha256&&age>=0&&age<maximumAgeMs&&p.semanticInputSha256===programInputDigest(program,city))})
}
export function useFastRevalidation(program,{enabled=false,now=Date.now(),run}={}){
 if(!revalidationFastPathEligible(program,{enabled}))return {used:false,reason:'full_preparation_required'}
 if(recentPrimaryRevalidation(program,now))return {used:true,source:'recent_primary_input_revalidation',rankingRecomputed:false}
 const result=run()
 return result.status===0&&!result.error?{used:true,source:'actual_primary_input_revalidation',rankingRecomputed:false}:{used:false,reason:'source_revalidation_requires_full_refresh',exitCode:result.status,error:result.error?.message}
}

