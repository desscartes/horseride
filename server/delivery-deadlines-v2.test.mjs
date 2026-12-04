import{test}from'node:test';import assert from'node:assert/strict';
import{deliveryPlan}from'./publication-watchdog.mjs';
import{assessCompletion}from'./completion-supervisor.mjs';
const day='2026-11-26',at=t=>Date.parse(day+'T'+t+':00+03:00');
const config={racePublicationMode:'daily_scopes',racePublishDeadlineHour:9,racePublishTargetHour:8,historyPublishFromHour:10,historyPublishDeadlineHour:12};
const program={meetings:[{city:'İstanbul',foreign:false},{city:'USA',foreign:true}],races:[{city:'İstanbul',time:'15.00'},{city:'USA',time:'20.00'}]};
test('two race deadlines are09:00 even when racing starts in evening',()=>{
 const r=deliveryPlan({day,now:at('08:00'),config,program});const rows=r.rows.filter(x=>x.kind==='race_scope');assert.equal(rows.length,2);for(const x of rows){assert.equal(x.deadlineAt,at('09:00'));assert.equal(x.phase,'due')}
});
test('race deadline failure is caught at09 rather than12',()=>{
 const r=assessCompletion({day,now:at('09:01')});assert.equal(r.requirements.find(x=>x.id==='race_domestic').status,'blocked');assert.equal(r.requirements.find(x=>x.id==='race_foreign').status,'blocked');
});
test('empty sources trigger early05:00 alert and remain overdue after12',()=>{
 const args={day,config,program,dailyPolicy:{enabled:true},dailyEngine:{day,status:'source_bank_empty',checkedAt:new Date(at('05:00')).toISOString()}};
 assert(deliveryPlan({...args,now:at('05:00')}).alerts.some(x=>x.code==='daily_video_early_preparation_blocked'));
 assert.equal(deliveryPlan({...args,now:at('12:01')}).rows[0].phase,'overdue');
});
