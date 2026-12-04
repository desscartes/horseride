export function servingModelBundles(loaders,{activeOnly=false}={}){
 if(activeOnly)return {shadow:null,pedigreeShadow:null,nextShadows:new Map(),dailyShadows:new Map(),overseasShadows:new Map(),intelligenceShadows:new Map(),breedShadows:[]}
 return loaders()
}
export function needsLegacyWalkForward(races,day,{activeOnly=false,activeMetadata=null,isForeign=()=>false}={}){
 if(!races.some(r=>!isForeign(r)))return false
 const activeDomestic=activeMetadata?.enabled&&activeMetadata?.method&&activeMetadata?.trainedThrough<day
 return !(activeOnly&&activeDomestic)
}
export function servingHistoryVersions(country,versions,{activeOnly=false,countries=new Set()}={}){
 return activeOnly&&!countries.has(country)?new Set():versions
}
export function unsupportedServingProgram(races,date,{activeOnly=false,metadataForRace=()=>null}={}){
 if(!activeOnly)return null
 const supported=races.some(r=>{const m=metadataForRace(r);if(!(m?.enabled||m?.promoted)||!m?.method||!/^\d{4}-\d{2}-\d{2}$/.test(m.trainedThrough||'')||m.trainedThrough>=date)return false;return !m.breed||m.breed===(/ARAP/i.test(r.conditions||'')?'arabian':'thoroughbred')})
 if(supported)return null
 return races.map(r=>({...r,rankingSource:'no_active_model',modelPending:false,rankingEvidence:{trainedModelAvailable:false,calibratedWinProbability:false,reason:'Bu ülke/koşu için doğrulanmış etkin model bulunmuyor; yalnız resmî program verisi sunuluyor.'},horses:r.horses.map(({rankingComparison,...h})=>({...h,handicapRating:h.handicapRating??(()=>{const i=h.sourceData?.headers?.findIndex(x=>x==='H'||x==='HP');const v=i>=0?Number(h.sourceData.values[i]):NaN;return Number.isFinite(v)?v:null})(),rankingScore:null,probability:null,independentScore:null,baselineProbability:null}))}))
}

