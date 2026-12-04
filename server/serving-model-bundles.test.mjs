import test from 'node:test'
import assert from 'node:assert/strict'
import {servingModelBundles} from './serving-model-bundles.mjs'
test('active program serving never loads candidate model bundles',()=>{
 let calls=0;const r=servingModelBundles(()=>{calls++;throw Error('Candidate models must not load')},{activeOnly:true})
 assert.equal(calls,0);assert.equal(r.shadow,null);assert.equal(r.breedShadows.length,0);for(const key of ['nextShadows','dailyShadows','overseasShadows','intelligenceShadows'])assert.equal(r[key].size,0)
})
test('explicit shadow research path retains its full loaders',()=>{
 let calls=0;const expected={shadow:'candidate'};assert.equal(servingModelBundles(()=>{calls++;return expected}),expected);assert.equal(calls,1)
})

test('valid active domestic serving skips legacy history without changing fallback or foreign handling',async()=>{
 const {needsLegacyWalkForward}=await import('./serving-model-bundles.mjs'),races=[{city:'TR'}],day='2026-11-17',model={enabled:true,method:'active',trainedThrough:'2026-11-16'}
 assert.equal(needsLegacyWalkForward(races,day,{activeOnly:true,activeMetadata:model}),false)
 assert.equal(needsLegacyWalkForward(races,day,{activeOnly:true,activeMetadata:null}),true)
 assert.equal(needsLegacyWalkForward(races,day,{activeOnly:false,activeMetadata:model}),true)
 assert.equal(needsLegacyWalkForward(races,day,{activeOnly:true,activeMetadata:{...model,trainedThrough:day}}),true)
 assert.equal(needsLegacyWalkForward(races,day,{isForeign:()=>true}),false)
})

test('serving history keeps every selected-country identity and skips unrelated countries',async()=>{
 const {servingHistoryVersions}=await import('./serving-model-bundles.mjs'),versions=new Set([1,2]),options={activeOnly:true,countries:new Set(['TR'])}
 assert.equal(servingHistoryVersions('TR',versions,options),versions)
 assert.equal(servingHistoryVersions('US',versions,options).size,0)
 assert.equal(servingHistoryVersions('US',versions),versions)
})

test('countries with no active model return source-only data without requesting history or inventing scores',async()=>{
 const {unsupportedServingProgram}=await import('./serving-model-bundles.mjs');const races=[{city:'ZA',horses:[{no:1,name:'A',probability:40,rankingScore:3}]}];const out=unsupportedServingProgram(races,'2026-11-18',{activeOnly:true,metadataForRace:()=>null});assert.equal(out[0].rankingSource,'no_active_model');assert.equal(out[0].modelPending,false);assert.equal(out[0].horses[0].probability,null);assert.equal(out[0].horses[0].rankingScore,null);assert.equal(unsupportedServingProgram(races,'2026-11-18',{activeOnly:false}),null)
 assert.equal(unsupportedServingProgram(races,'2026-11-18',{activeOnly:true,metadataForRace:()=>({enabled:true,method:'active',trainedThrough:'2026-11-17'})}),null)
})

test('unsupported source-only path preserves the official handicap field for later source binding',async()=>{const {unsupportedServingProgram}=await import('./serving-model-bundles.mjs');const out=unsupportedServingProgram([{horses:[{no:1,sourceData:{headers:['H'],values:['70']}}]}],'2026-11-18',{activeOnly:true});assert.equal(out[0].horses[0].handicapRating,70);assert.equal(out[0].horses[0].probability,null)})
