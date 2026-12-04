import{test}from'node:test';import assert from'node:assert/strict';import{sourceRefreshCoolingDown}from'./daily-scope-agent.mjs';import{earlyProgramRetryDue}from'./agent.mjs';
import{publicationTimeoutMs}from'../instagram-agent-io.mjs';
test('daily scope carousel preparation has enough time for its sequential Graph containers',()=>{assert.equal(publicationTimeoutMs('daily-scope-2026-11-14-domestic'),900000);assert.equal(publicationTimeoutMs('history-daily-2026-11-14-kentucky'),120000)});
test('a failed early program refresh retries after five minutes without overlapping a running refresh',()=>{const started=Date.parse('2026-11-14T08:25:00Z'),now=started+5*60000;assert.equal(earlyProgramRetryDue({at:'2026-11-14T08:25:00Z',status:'failed'},now-1000),false);assert.equal(earlyProgramRetryDue({at:'2026-11-14T08:25:00Z',status:'failed'},now),true);assert.equal(earlyProgramRetryDue({at:'2026-11-14T08:25:00Z',status:'started'},started+24*60000),false);assert.equal(earlyProgramRetryDue({at:'2026-11-14T08:25:00Z',status:'started'},started+25*60000),true);assert.equal(earlyProgramRetryDue({at:'invalid'},now),true)});
test('a busy existing collection task gets a short retry cooldown',()=>{const now=Date.parse('2026-11-11T13:20:00Z'),prior={at:'2026-11-11T13:16:45Z',status:'existing_collection_task_not_idle'};assert.equal(sourceRefreshCoolingDown(prior,now),true);assert.equal(sourceRefreshCoolingDown(prior,now+5*60000),false)});
test('a successful collection request keeps a bounded cooldown',()=>{const now=Date.parse('2026-11-11T13:20:00Z'),prior={at:'2026-11-11T13:16:45Z',status:'requested_existing_collection_task'};assert.equal(sourceRefreshCoolingDown(prior,now),true);assert.equal(sourceRefreshCoolingDown(prior,now+10*60000),false)});test('a stale domestic city is refreshed alone, foreign cities are skipped, and failures are throttled',async()=>{
 const {refreshStaleDomesticCities}=await import('./daily-scope-agent.mjs'),{rm}=await import('node:fs/promises'),day='2099-01-01',calls=[];
 try{
  assert.equal(await refreshStaleDomesticCities(day,['Elazığ','Philadelphia ABD'],{run:async(exe,args)=>{calls.push(args.slice(-2))}}),true);
  assert.deepEqual(calls,[[day,'Elazığ']]);
  assert.equal(await refreshStaleDomesticCities(day,['Elazığ'],{run:async()=>{throw Error('unused: cooldown')}}),false);
 }finally{await rm(`data/instagram/scope-city-refresh-${day}-Elazığ.json`,{force:true})}
});

test('foreign stale meetings use the same targeted refresher without waiting for all countries',async()=>{
 const {refreshStaleScopeCities}=await import('./daily-scope-agent.mjs'),{rm}=await import('node:fs/promises'),day='2099-01-02',calls=[];
 try{
  assert.equal(await refreshStaleScopeCities(day,['Philadelphia ABD'],{run:async(exe,args)=>calls.push(args.slice(-2))}),true);
  assert.deepEqual(calls,[[day,'Philadelphia ABD']]);
 }finally{await rm(`data/instagram/scope-city-refresh-${day}-Philadelphia ABD.json`,{force:true})}
});
