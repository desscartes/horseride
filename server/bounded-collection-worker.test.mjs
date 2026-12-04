import test from 'node:test'
import assert from 'node:assert/strict'
import {EventEmitter} from 'node:events'
import {collectionTimeoutMs,runBoundedCollection} from './bounded-collection-worker.mjs'

test('program preparation has a shorter bound than enrichment jobs',()=>{
 assert.equal(collectionTimeoutMs('server/program-refresh.mjs'),600000)
 assert.equal(collectionTimeoutMs('server/collect-equibase-workouts.mjs'),1800000)
})
test('successful child preserves exit result and requested environment',async()=>{
 let command
 const result=await runBoundedCollection('server/program-refresh.mjs',['2026-11-17'],{env:{HORSERIDE_PROGRAM_ONLY:'1'},timeoutMs:100,spawnChild:(...a)=>{command=a;const c=new EventEmitter();c.pid=123;queueMicrotask(()=>c.emit('exit',0));return c}})
 assert.equal(result.code,0);assert.equal(result.timedOut,false)
 assert.equal(command[2].env.HORSERIDE_PROGRAM_ONLY,'1')
})
test('Windows timeout terminates only the spawned worker tree and records failure',async()=>{
 let worker,calls=[]
 const result=await runBoundedCollection('server/program-refresh.mjs',[],{platform:'win32',timeoutMs:5,spawnChild:(file,args)=>{
  calls.push({file,args});const c=new EventEmitter();c.pid=123;c.kill=()=>{queueMicrotask(()=>c.emit('exit',null));return true}
  if(file==='taskkill.exe')queueMicrotask(()=>worker.emit('exit',null));else worker=c
  return c
 }})
 assert.equal(result.code,124);assert.equal(result.timedOut,true)
 assert.deepEqual(calls[1].args,['/PID','123','/T','/F'])
})

test('unexpected child termination cannot be reported as success',async()=>{
 const result=await runBoundedCollection('server/program-refresh.mjs',[],{timeoutMs:100,spawnChild:()=>{const c=new EventEmitter();c.pid=123;queueMicrotask(()=>c.emit('exit',null));return c}})
 assert.equal(result.code,1);assert.equal(result.timedOut,false)
})
