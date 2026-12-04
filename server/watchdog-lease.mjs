import {DatabaseSync} from 'node:sqlite';
import {stat} from 'node:fs/promises';
import {writeFileSync,unlinkSync} from 'node:fs';
import {execFile} from 'node:child_process';
import {promisify} from 'node:util';
const exec=promisify(execFile);
async function legacyWorkerActive(){
 if(process.platform!=='win32')return true; // Migration is conservative outside the production Windows host.
 const script=`$ErrorActionPreference='Stop';$p=@(Get-CimInstance Win32_Process -Filter "Name='node.exe'" | Where-Object {$_.ProcessId -ne ${process.pid} -and $_.CommandLine -match '[/\\\\]publication-watchdog\\.mjs(?:\\s|"|$)'});if($p.Count){'active'}else{'clear'}`;
 try{const r=await exec('powershell.exe',['-NoProfile','-NonInteractive','-Command',script],{windowsHide:true,timeout:8000,maxBuffer:1000});return r.stdout.trim()!=='clear'}catch{return true}
}
// SQLite owns the OS file lock. Process exit releases it; file age never overrides a live owner.
export async function acquireWatchdogLease(path,{legacyPath,legacyActive=legacyWorkerActive,onBusy=()=>{}}={}){
 const db=new DatabaseSync(path);let held=false;
 try{
  db.exec('PRAGMA busy_timeout=0; BEGIN IMMEDIATE');held=true;
  if(legacyPath){let exists=false;try{await stat(legacyPath);exists=true}catch(e){if(e.code!=='ENOENT')throw e}
   if(exists&&await legacyActive()){db.exec('ROLLBACK');held=false;db.close();onBusy('legacy_worker_active_or_unknown');return null}
  }
  writeFileSync(path+'.owner.json',JSON.stringify({pid:process.pid,startedAt:new Date().toISOString(),lockMechanism:'sqlite-os-lock',scope:'publication-watchdog'}));
  let released=false;
  return {release(){if(released)return;released=true;try{try{unlinkSync(path+'.owner.json')}catch(e){if(e.code!=='ENOENT')throw e}}finally{try{db.exec('ROLLBACK')}finally{db.close()}}}};
 }catch(e){if(held)try{db.exec('ROLLBACK')}catch{}db.close();if(/database (?:is )?(?:locked|busy)/i.test(e.message)){onBusy('sqlite_writer_busy');return null;}throw e}
}
