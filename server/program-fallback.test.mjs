import test from 'node:test'
import assert from 'node:assert/strict'
import {fallbackProgram} from './program-fallback.mjs'
test('selected venue fallback preserves all available meeting choices',()=>{
 const p={date:'2026-11-17',modelPending:true,meetings:[{city:'Adana'},{city:'Antalya'},{city:'Zia Park ABD'}],races:[{city:'Adana',no:1,horses:[]},{city:'Antalya',no:1,horses:[]}]}
 const r=fallbackProgram(p,p.date,'Adana')
 assert.equal(r.races.length,1);assert.equal(r.meetings.length,3);assert.equal(r.modelPending,true)
 assert.equal(fallbackProgram(p,'2026-11-18','Adana'),null)
})
test('fallback derives full meeting inventory if metadata is absent',()=>{
 const p={date:'2026-11-17',races:[{city:'Adana',horses:[]},{city:'Antalya',horses:[]}]}
 assert.deepEqual(fallbackProgram(p,p.date,'Adana').meetings.map(m=>m.city),['Adana','Antalya'])
})
