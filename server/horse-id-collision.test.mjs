import assert from 'node:assert/strict';
import {tmpdir} from 'node:os'; import {join} from 'node:path'; import {randomUUID} from 'node:crypto';
process.env.HORSERIDE_DB=join(tmpdir(),'horseride-collision-'+randomUUID()+'.sqlite');
const {saveProgram,getProgramForAnalysis}=await import('./database.mjs');
const race={no:1,city:'TEST',time:'12:00',type:'test',distance:1200,surface:'kum',conditions:'test',horses:[{name:'TEST A-B',no:1},{name:'TEST A B',no:2}]};
const input={city:'TEST',date:'2026-11-15',fetchedAt:new Date().toISOString(),providerUrl:'https://example.invalid',races:[race]};
assert.doesNotThrow(()=>saveProgram(input));assert.doesNotThrow(()=>saveProgram(input));
const {DatabaseSync}=await import('node:sqlite');const db=new DatabaseSync(process.env.HORSERIDE_DB);const rows=db.prepare('SELECT id,name FROM horses').all();assert.equal(rows.length,2);assert.notEqual(rows[0].id,rows[1].id);assert.equal(db.prepare('SELECT COUNT(*) AS n FROM race_entries').get().n,2);db.close();console.log('PASS collision preservation and idempotent program refresh');


assert.equal(getProgramForAnalysis('2026-11-15','Tümü').length,1);


assert.throws(()=>saveProgram({...input,races:[{...race,no:2},{...race,no:3,horses:[{name:null,no:1}]}]}));
assert.equal(getProgramForAnalysis('2026-11-15','Tümü').length,1);
console.log('PASS atomic rollback preserves previous complete program');
