import test from 'node:test'
import assert from 'node:assert/strict'
import {mkdtempSync,mkdirSync,writeFileSync,readFileSync} from 'node:fs'
import {join,resolve} from 'node:path'
import {tmpdir} from 'node:os'
import {DatabaseSync} from 'node:sqlite'
import {spawnSync} from 'node:child_process'
function fixture(stamp,completed=false){
 const root=mkdtempSync(join(tmpdir(),'horseride-recovery-')),dbpath=join(root,'test.sqlite'),cache=join(root,'cache');mkdirSync(cache)
 const db=new DatabaseSync(dbpath);db.exec(`CREATE TABLE races(id,city,date,race_no,time,type,distance,surface,conditions,fetched_at);CREATE TABLE horses(id,name);CREATE TABLE race_entries(race_id,horse_id,horse_no,age,sire,dam,weight,jockey,trainer,start_number,last_six,days_since_race,best_time_seconds);INSERT INTO horses VALUES('h','A');INSERT INTO race_entries VALUES('r','h',1,'3','S','D',55,'J','T',1,'1',10,70);`)
 db.prepare('INSERT INTO races VALUES(?,?,?,?,?,?,?,?,?,?)').run('r','Adana','2026-11-18',1,'13:00','test','1200','kum','test',stamp);db.close()
 const path=join(cache,'2026-11-18.json');if(completed)writeFileSync(path,JSON.stringify({date:'2026-11-18',modelPending:false,races:[{city:'Adana',no:1,horses:[{name:'Existing',probability:37}]}]}))
 const result=spawnSync(process.execPath,[resolve('server/recover-stored-program.mjs'),'2026-11-18'],{env:{...process.env,HORSERIDE_DB:dbpath,HORSERIDE_PROGRAM_CACHE:cache},encoding:'utf8',timeout:10000,windowsHide:true})
 return {result,path}
}
test('after-midnight Istanbul source is accepted even if UTC date is yesterday',()=>{const {result,path}=fixture('2026-11-17T21:20:00Z');assert.equal(result.status,0,result.stderr);const p=JSON.parse(readFileSync(path,'utf8'));assert.equal(p.races.length,1);assert.equal(p.fetchedAt,'2026-11-17T21:20:00Z');assert.equal(p.modelPending,true);assert.equal(p.races[0].horses[0].probability,null)})
test('an actually previous Istanbul-day source cannot be relabelled current',()=>{assert.notEqual(fixture('2026-11-17T18:00:00Z').result.status,0)})
test('completed model snapshot survives recovery untouched',()=>{const {result,path}=fixture('2026-11-17T18:00:00Z',true);assert.equal(result.status,0);assert.equal(JSON.parse(readFileSync(path,'utf8')).races[0].horses[0].probability,37)})
