import {verifiedCityProgram} from '../city-program-merge.mjs';
import{buildRaceCardFacts,cleanHorseName}from'./race-card-facts.mjs';
import{buildForeignFormFacts}from'./foreign-form-facts.mjs';
import{racingCountry}from'../foreign-data.mjs';
import{loadRankingModel,loadForeignRankingModel}from'../ranking.mjs';
import{raceStart}from'./daily-scope-plan.mjs';
import{analysisEntryFingerprint}from'../analysis-entry-policy.mjs';
const key=v=>String(v).replace(/ı/g,'i').replace(/İ/g,'I').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]/g,'');
export function collectScopeViews(program,now=new Date().toISOString()){
 const clock=Date.parse(now),future={...program,publicationScope:'remaining',races:(program.races||[]).filter(r=>raceStart(r,program.date)>clock+10*60000)},views=[];
 for(const meeting of program.meetings||[]){
  const city=meeting.city,races=future.races.filter(r=>r.city===city);if(!races.length)continue;
  const country=meeting.foreign?racingCountry(city):'TR',entryFingerprint=analysisEntryFingerprint(races);
  const sourceUrl=(program.providerUrls||[]).find(u=>{try{return key(decodeURIComponent(u)).includes(key(city))}catch{return false}})||null;
  const cityProgram=verifiedCityProgram(future,city);
  const model=(country==='TR'?loadRankingModel({metadataOnly:true}):country?loadForeignRankingModel(country,{metadataOnly:true}):null)?.metadata;
  const cards=model&&buildRaceCardFacts(cityProgram,city,model,{now,allowPartial:true});
  const form=meeting.foreign?buildForeignFormFacts(cityProgram,city,{now,allowPartial:true}):null;
  const summaries=races.map(r=>{
   const card=cards?.races.find(x=>Number(x.raceNo)===Number(r.no));if(card)return {...card,mode:'model'};
   const history=form?.races.find(x=>Number(x.raceNo)===Number(r.no));
   if(history)return {...history,mode:'past_form',horses:[],note:history.informative?`${cleanHorseName(history.first.name)}: son ${history.first.starts} yarış sonucunun ${history.first.top3}’ünde ilk üçte.`:'Karşılaştırılabilir geçmiş kayıt sınırlı.'};
   return {raceNo:Number(r.no),mode:'program_only',start:r.time,scheduledDate:r.scheduledDate||program.date,distance:Number(String(r.distance).match(/\d+/)?.[0])||'—',surface:r.surface,horses:[],note:'Doğrulanmış etkin model sıralaması yok.'};
  });
  views.push({city,country,date:program.date,entryFingerprint,sourceUrl:cards?.sourceUrl||form?.sourceUrl||sourceUrl,method:cards?.method||null,trainedThrough:cards?.trainedThrough||null,mode:'mixed',modelAvailable:!!model,races:summaries});
 }
 return views;
}

