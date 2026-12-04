import test from 'node:test'
import assert from 'node:assert/strict'
import {parseRevalidationCsv} from './program-source-csv.mjs'
import {bindCsvToRankedProgram,programInputDigest,applySourceRevalidation,sourceParserBasis} from './program-source-revalidation.mjs'
import {readFileSync} from 'node:fs'
import {sourceParserBasisSha256} from './program-source-csv.mjs'
const csv='Test;18/11/2026\n1. Kosu : 14.00;ŞARTLI 5;3 Yaşlı İngilizler;57kg;1200m;Kum\nAt No;At İsmi;Yaş;Orijin(Baba);Orijin(Anne);Kilo;Jokey Adı;AGF;Sahip Adı;Antrenör Adı;St;Son 6 Yarış;KGS;EnİyiDerece;H\n1;ALFA;3y a e;BABA;ANNE;57;JOKEY;%20;SAHİP;ANTRENÖR;2;123456;10;1.12.00;70\n2;BETA;3y a e;BABA2;ANNE2;56;JOKEY2;%15;SAHİP2;ANTRENÖR2;1;654321;12;1.13.00;65\n'
function program(){const x=parseRevalidationCsv(csv);return {date:'2026-11-18',source:'tjk_csv',fetchedAt:'2026-11-18T03:00:00Z',races:x.races.map(r=>({...r,city:'Test',rankingMethod:'active',rankingSource:'local_trained_model',horses:r.horses.map(h=>({...h,handicapRating:Number(h.sourceData.values[14]),rankingScore:99-h.no}))}))}}
test('exact primary CSV inputs bind independently of ranking order',()=>{const p=program();p.races[0].horses.reverse();assert.equal(bindCsvToRankedProgram(csv,p,'Test').ok,true)})
test('jockey, weight, pedigree, time, roster and missing source values never silently match',()=>{for(const mutate of [p=>p.races[0].horses[0].weight++,p=>p.races[0].horses[0].jockey='OTHER',p=>p.races[0].horses[0].dam='OTHER',p=>p.races[0].time='14.15',p=>p.races[0].horses.pop(),p=>delete p.races[0].horses[0].sire]){const p=program();mutate(p);assert.equal(bindCsvToRankedProgram(csv,p,'Test').ok,false)}})
test('withdrawn runners and wrong source date or venue cannot revalidate',()=>{const p=program();assert.equal(bindCsvToRankedProgram(csv.replace('ALFA;','ALFA (koşmaz);'),p,'Test').ok,false);assert.equal(bindCsvToRankedProgram(csv.replace('18/11/2026','17/11/2026'),p,'Test').ok,false);assert.equal(bindCsvToRankedProgram(csv.replace('Test;','Other;'),p,'Test').ok,false)})
test('source metadata changes do not mutate model scores, model date or unrelated city timestamps',()=>{const p=program();p.cityFetchedAt={Other:'2026-11-18T02:00:00Z'};const q=applySourceRevalidation(p,'Test',{semanticInputSha256:programInputDigest(p,'Test'),verifiedAt:'2026-11-18T06:00:00Z'});assert.deepEqual(q.races,p.races);assert.equal(q.fetchedAt,p.fetchedAt);assert.equal(q.cityFetchedAt.Other,p.cityFetchedAt.Other);assert.equal(q.cityFetchedAt.Test,'2026-11-18T06:00:00Z')})
test('concurrent entry changes invalidate source proof before commit',()=>{const p=program(),proof={semanticInputSha256:programInputDigest(p,'Test')};p.races[0].horses[0].weight++;assert.throws(()=>applySourceRevalidation(p,'Test',proof))})
test('source parser basis is pinned to exact serving parsing functions',()=>{assert.equal(sourceParserBasis(readFileSync('server/index.mjs','utf8').replaceAll('\r\n','\n')),sourceParserBasisSha256)})
import {nonMarketCsvDigest} from './program-source-revalidation.mjs'
test('AGF/Ganyan changes alone are explicitly excluded while prizes and unknown columns remain bound',()=>{
 const a=csv.replace('At No;','İkramiye;;;;\n1.)630000;2.)252000\nAt No;'),b=a.replace('%20','%45')
 assert.equal(nonMarketCsvDigest(a).nonMarketCsvSha256,nonMarketCsvDigest(b).nonMarketCsvSha256)
 assert.deepEqual(nonMarketCsvDigest(b).excludedColumns,['AGF'])
 assert.notEqual(nonMarketCsvDigest(a).nonMarketCsvSha256,nonMarketCsvDigest(a.replace('630000','630001')).nonMarketCsvSha256)
 assert.notEqual(nonMarketCsvDigest(a).nonMarketCsvSha256,nonMarketCsvDigest(a.replace('SAHİP;','OTHER OWNER;')).nonMarketCsvSha256)
})
test('prize money differences cannot bind to the ranked program',()=>{
 const a=csv.replace('At No;','1.)630000 TL;2.)252000 TL\nAt No;'),p=program();p.races[0].prizeMoney={source:'official_tjk_csv',prizes:[{position:1,amount:630001,currency:'TRY'}]}
 assert.equal(bindCsvToRankedProgram(a,p,'Test').ok,false)
})

test('known source changes invalidate recent proofs and require actual reranking',async()=>{
 const {invalidateSourceProof}=await import('./program-source-revalidation.mjs'),p=program(),q=invalidateSourceProof(p,'Test',{detectedAt:'2026-11-18T06:00:00Z',actualCsvSha256:'changed'});
 assert.equal(q.citySourceChanges.Test.status,'source_changed_pending_rerank');assert.equal(q.citySources.Test,'source_changed_pending_rerank');assert.deepEqual(q.races,p.races)
})

test('confirmed source changes expose the actual new field and withdraw the old ranking until rerank',async()=>{
 const {applyChangedPrimaryProgram}=await import('./program-source-revalidation.mjs'),p=program(),q=applyChangedPrimaryProgram(p,'Test',csv.replace('ALFA;','ALFA (koşmaz);'),{detectedAt:'2026-11-18T06:00:00Z'})
 assert.equal(q.cityModelPending.Test,true);assert.equal(q.races[0].rankingSource,'pending_model_enrichment');assert.equal(q.races[0].horses.find(h=>h.no===1).outOfRace,true);assert.ok(q.races[0].horses.every(h=>h.probability===null&&h.rankingScore===null));assert.equal(bindCsvToRankedProgram(csv,q,'Test').ok,false)
})
