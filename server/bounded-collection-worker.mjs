import {spawn} from 'node:child_process'

export function collectionTimeoutMs(script){
 return /(?:^|\/)program-refresh\.mjs$/.test(script)?10*60_000:30*60_000
}

// Only the direct child created here, and its descendants, are terminated.
// A timeout must release the collector gate instead of silently occupying it overnight.
export function terminateOwnedWorker(child,{spawnChild=spawn,platform=process.platform}={}){
 if(!Number.isSafeInteger(child?.pid)||child.exitCode!=null)return false
 if(platform==='win32'){
  const killer=spawnChild('taskkill.exe',['/PID',String(child.pid),'/T','/F'],{windowsHide:true,stdio:'ignore'})
  killer.once('error',()=>child.kill())
 }else child.kill('SIGTERM')
 return true
}

export function runBoundedCollection(script,args=[],{env={},stdio='inherit',timeoutMs=collectionTimeoutMs(script),spawnChild=spawn,platform=process.platform}={}){
 return new Promise((resolve,reject)=>{
  const child=spawnChild(process.execPath,['--use-system-ca',script,...args],{windowsHide:true,stdio,env:{...process.env,...env}})
  let timedOut=false,settled=false,cleanupTimer
  const finish=(code,error)=>{if(settled)return;settled=true;clearTimeout(timer);clearTimeout(cleanupTimer);if(error)reject(error);else resolve({code:timedOut?124:Number.isInteger(code)?code:1,timedOut,pid:child.pid})}
  const timer=setTimeout(()=>{
   timedOut=true
   terminateOwnedWorker(child,{spawnChild,platform})

   cleanupTimer=setTimeout(()=>{child.kill('SIGKILL');finish(124)},15_000)
  },timeoutMs)
  child.once('error',error=>finish(null,error))
  child.once('exit',code=>finish(code))
 })
}


