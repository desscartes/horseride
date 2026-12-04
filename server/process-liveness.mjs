import {execFileSync} from 'node:child_process'
function windowsProcessExists(pid,before){
  const limit=Number.isFinite(before)?Math.round((before+5000)*10000+116444736000000000):null
  const script=limit===null
    ? `try { Get-Process -Id ${pid} -ErrorAction Stop | Out-Null; 'alive' } catch { if ($_.CategoryInfo.Category -eq 'ObjectNotFound') { 'missing' } else { 'unknown' } }`
    : `try { $p=Get-CimInstance Win32_Process -Filter 'ProcessId=${pid}' -ErrorAction Stop; if (-not $p) { 'missing' } else { $created=[Management.ManagementDateTimeConverter]::ToDateTime($p.CreationDate).ToUniversalTime(); $limit=[DateTime]::FromFileTimeUtc(${limit}); if ($created -le $limit) { 'alive' } else { 'reused' } } } catch { 'unknown' }`
  const output=execFileSync('powershell.exe',['-NoProfile','-NonInteractive','-Command',script],{encoding:'utf8',windowsHide:true,timeout:5000}).trim()
  return output==='missing'||output==='reused'?false:true
}
export function isProcessRunning(pid,{probe=process.kill,platform=process.platform,windowsProbe=windowsProcessExists,before}={}){
  if(!Number.isSafeInteger(pid)||pid<=0)return true // Malformed ownership stays protected.
  if(Number.isFinite(before)&&platform==='win32')try{return windowsProbe(pid,before)}catch{return true}
  try{probe(pid,0);return true}catch(error){
    if(error.code==='ESRCH')return false
    if(error.code==='EPERM'&&platform==='win32')try{return windowsProbe(pid)}catch{return true}
    return true
  }
}
