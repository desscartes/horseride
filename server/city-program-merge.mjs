export function mergeCityProgram(old,fresh,day,city){
 if(old?.date!==day||fresh?.date!==day||fresh.source!=='tjk_csv'||!fresh.races?.length||fresh.races.some(r=>r.city!==city)||!old.meetings?.some(m=>m.city===city))throw Error('Fresh meeting source identity mismatch')
 return {...old,cityModelPending:{...old.cityModelPending,[city]:false},citySourceChanges:{...old.citySourceChanges,[city]:null},cityFetchedAt:{...old.cityFetchedAt,[city]:fresh.fetchedAt},citySources:{...old.citySources,[city]:'tjk_csv'},providerUrls:[...new Set([...(old.providerUrls||[]),...(fresh.providerUrls||[])])],races:[...old.races.filter(r=>r.city!==city),...fresh.races],meetings:old.meetings}
}
export function staleScopeCities(plan){
 if(!['waiting_for_complete_scope','unverified_program'].includes(plan?.status))return []
 return [...new Set((plan.missing||[]).filter(m=>['source_stale','source_unverified','source_changed'].includes(m.reason)).map(m=>m.city))]
}
export function verifiedCityProgram(program,city){
 if(program.citySourceChanges?.[city]?.status==='source_changed_pending_rerank')return {...program,source:'source_changed_pending_rerank'}
 return program.citySources?.[city]==='tjk_csv'?{...program,source:'tjk_csv',fetchedAt:program.cityFetchedAt?.[city]||program.fetchedAt}:program
}



