import test from 'node:test'
import assert from 'node:assert/strict'
import {mergeCityProgram,staleScopeCities,verifiedCityProgram} from './city-program-merge.mjs'
import {buildScopePlan} from './instagram-news/daily-scope-plan.mjs'
const day='2099-01-01',now=day+'T06:00:00Z',old={date:day,source:'stored_program_pending_ranking',fetchedAt:now,races:[{city:'Adana',no:1,time:'12.00',horses:[]},{city:'Philadelphia ABD',no:1,time:'22.00',horses:[]}],meetings:[{city:'Adana',foreign:false},{city:'Philadelphia ABD',foreign:true}],providerUrls:[]}
const fresh={date:day,source:'tjk_csv',fetchedAt:now,races:[{city:'Adana',no:1,time:'12.00',horses:[]}],providerUrls:['https://example.test/adana.csv']}
test('a city refresh never restamps or verifies other meetings',()=>{
 const p=mergeCityProgram(old,fresh,day,'Adana');assert.equal(p.fetchedAt,old.fetchedAt);assert.deepEqual(p.citySources,{Adana:'tjk_csv'});assert.equal(p.races.length,2);assert.equal(p.source,old.source)
 assert.equal(verifiedCityProgram(p,'Adana').source,'tjk_csv');assert.equal(verifiedCityProgram(p,'Philadelphia ABD').source,old.source)
 assert.throws(()=>mergeCityProgram(old,{...fresh,races:[{city:'Antalya'}]},day,'Adana'))
})
test('unverified recovery snapshots actively request source validation',()=>{
 const p=buildScopePlan(old,[],{scope:'foreign',now});assert.equal(p.status,'unverified_program');assert.deepEqual(staleScopeCities(p),['Philadelphia ABD'])
})
test('verified city data can prepare its scope while an unrelated scope remains unverified',()=>{
 const p=mergeCityProgram(old,fresh,day,'Adana'),views=[{city:'Adana',mode:'model',sourceUrl:fresh.providerUrls[0],races:[{raceNo:1,horses:[{rank:1,no:1,name:'A'},{rank:2,no:2,name:'B'}]}]}]
 assert.equal(buildScopePlan(p,views,{scope:'domestic',now}).status,'ready');assert.equal(buildScopePlan(p,views,{scope:'foreign',now}).status,'unverified_program')
})
test('stale cities are recovered for either waiting status; completed scopes never retrigger',()=>{
 const missing=[{city:'Adana',reason:'source_stale'},{city:'Adana',reason:'source_stale'}]
 assert.deepEqual(staleScopeCities({status:'unverified_program',missing}),['Adana']);assert.deepEqual(staleScopeCities({status:'waiting_for_complete_scope',missing}),['Adana']);assert.deepEqual(staleScopeCities({status:'published_verified',missing}),[])
})

test('known source changes block a previously fresh scope until its model rerank is complete',()=>{
 const p=mergeCityProgram(old,fresh,day,'Adana'),views=[{city:'Adana',mode:'model',sourceUrl:fresh.providerUrls[0],races:[{raceNo:1,horses:[{rank:1,no:1,name:'A'},{rank:2,no:2,name:'B'}]}]}];p.citySourceChanges={Adana:{status:'source_changed_pending_rerank'}};assert.notEqual(buildScopePlan(p,views,{scope:'domestic',now}).status,'ready');assert.deepEqual(staleScopeCities(buildScopePlan(p,views,{scope:'domestic',now})),['Adana']);assert.equal(mergeCityProgram(p,fresh,day,'Adana').citySourceChanges.Adana,null)
})
