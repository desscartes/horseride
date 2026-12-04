import test from 'node:test'
import assert from 'node:assert/strict'
import {historyWorkerPlan as choose} from './history-dispatch-plan.mjs'
const b={day:'2026-11-18',hour:2,state:{day:'2026-11-18',status:'waiting_for_publication_hour'},policy:{publishFromHour:10},finalApproved:true}
test('final-approved waiting video permits overnight future preparation',()=>assert.equal(choose(b),'prepare-history-stock.py'))
test('future preparation cannot start near the current publication window',()=>{for(const hour of [8,9,10,11])assert.equal(choose({...b,hour}),'daily-history-engine.py')})
test('failed or unverified current video always keeps daily recovery priority',()=>{assert.equal(choose({...b,finalApproved:false}),'daily-history-engine.py');assert.equal(choose({...b,state:{...b.state,status:'speech_revision_required'}}),'daily-history-engine.py');assert.equal(choose({...b,state:{...b.state,day:'2026-11-17'}}),'daily-history-engine.py')})
test('already-delivered video permits rolling stock after publication hour',()=>assert.equal(choose({...b,hour:12,state:{...b.state,status:'published_verified'}}),'prepare-history-stock.py'))
