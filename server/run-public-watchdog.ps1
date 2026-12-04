# APPLICATION_MEMORY_GUARD
try { & 'D:\Apps\HorseRide\server\ensure-application-memory.ps1' } catch { Write-Output 'Application memory recovery requires attention.' }
$ErrorActionPreference='Stop'
Set-Location -LiteralPath 'D:\Apps\HorseRide'
. (Join-Path $PSScriptRoot 'start-horseride-detached.ps1')
# Explicit ownership-checked repair requests execute before API/DB probes.
try { & 'D:\Apps\HorseRide\server\run-operations-repair-requests.ps1' *> 'D:\Apps\HorseRide\data\maintenance\operations-repair-request.log' } catch { Write-Output 'Explicit maintenance request requires attention.' }
# RESTART_RECOVERY: only an absent verified owner + refused API port may launch the supervisor.
try { & 'D:\Apps\HorseRide\server\ensure-local-supervisor.ps1' } catch { Write-Output 'Supervisor startup recovery requires attention.' }
# OPERATIONS_CONTROL_AGENT: bounded independent scope/API checks and fixed existing task recovery.
try { Start-HorseRideDetached -CommandLine '"D:\Tools\node-v24.15.0-win-x64\node.exe" --use-system-ca "D:\Apps\HorseRide\server\operations-control-agent.mjs"' -WorkingDirectory 'D:\Apps\HorseRide' | Out-Null } catch { Write-Output 'Local operations control dispatch failed.' }
# PUBLICATION_DELIVERY_WATCHDOG: fixed existing tasks only; no direct publication, no visual auto-approval.
try { Start-HorseRideDetached -CommandLine '"D:\Tools\node-v24.15.0-win-x64\node.exe" --use-system-ca "D:\Apps\HorseRide\server\publication-watchdog.mjs" --context=public-windows-task' -WorkingDirectory 'D:\Apps\HorseRide' | Out-Null } catch { Write-Output 'Publication watchdog dispatch failed.' }
# COMPLETION_SUPERVISOR: independent upper-layer evidence ledger and bounded fixed repairs.
try { Start-HorseRideDetached -CommandLine '"D:\Tools\node-v24.15.0-win-x64\node.exe" --use-system-ca "D:\Apps\HorseRide\server\completion-supervisor.mjs"' -WorkingDirectory 'D:\Apps\HorseRide' | Out-Null } catch { Write-Output 'Completion supervision dispatch failed; inspect persistent reports.' }
$mutex=New-Object Threading.Mutex($false,'Local\HorseRidePublicWatchdog')
$taskOwnsMutex=$false
try{$taskOwnsMutex=$mutex.WaitOne(0)}catch [Threading.AbandonedMutexException]{$taskOwnsMutex=$true}
if(-not $taskOwnsMutex){$mutex.Dispose();exit 0}
try {
 $metaPath='data/maintenance/alternate-public-processes.json'
 $meta=Get-Content -LiteralPath $metaPath -Raw | ConvertFrom-Json
 $cfg=Get-Content -LiteralPath 'data/maintenance/public-address.json' -Raw | ConvertFrom-Json
 $changes=@()
 try { $local=Invoke-RestMethod 'http://127.0.0.1:8793/api/health' -TimeoutSec 5 } catch { $local=$null }
 $registeredListener=Get-NetTCPConnection -LocalPort 8793 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
 if($registeredListener -and [int]$meta.gatewayPid -ne [int]$registeredListener.OwningProcess){
  $registeredProcess=Get-CimInstance Win32_Process -Filter ("ProcessId="+[int]$registeredListener.OwningProcess) -ErrorAction SilentlyContinue
  if($registeredProcess.Name -eq 'node.exe' -and $registeredProcess.CommandLine -match 'server[/\\]public-gateway\.mjs(?:\s|"|$)'){
   $meta.gatewayPid=[int]$registeredListener.OwningProcess;$meta|ConvertTo-Json|Set-Content -LiteralPath $metaPath -Encoding UTF8;$changes+='registered_gateway_reconciled'
  }
 }
 if(-not $local.ok){
  $listener=Get-NetTCPConnection -LocalPort 8793 -State Listen -ErrorAction SilentlyContinue
  if(-not $listener){
   $env:PUBLIC_PORT='8793'
   $gatewayPid=Start-HorseRideDetached -CommandLine '"D:\Tools\node-v24.15.0-win-x64\node.exe" --use-system-ca "D:\Apps\HorseRide\server\public-gateway.mjs" --public-port=8793' -WorkingDirectory 'D:\Apps\HorseRide' 
   $meta.gatewayPid=$gatewayPid;$changes+='gateway_started';$meta | ConvertTo-Json | Set-Content -LiteralPath $metaPath -Encoding UTF8
  }
 }
 if($cfg.preferredProvider -eq 'ngrok' -or $cfg.provider -eq 'ngrok'){
  $ngrok=& 'D:\Apps\HorseRide\server\ensure-ngrok-public.ps1'
  $meta=Get-Content -LiteralPath $metaPath -Raw | ConvertFrom-Json
  if($ngrok.ready){
   $ngrok | ConvertTo-Json | Set-Content 'data/maintenance/ngrok-setup-state.json' -Encoding UTF8
   if($cfg.url -ne $ngrok.url){$cfg.previousUrl=$cfg.url;$cfg.url=$ngrok.url;$cfg.provider='ngrok';$cfg.temporary=$false;$cfg.verifiedAt=[DateTime]::UtcNow.ToString('o');$cfg | ConvertTo-Json | Set-Content 'data/maintenance/public-address.json' -Encoding UTF8}
   @{checkedAt=[DateTime]::UtcNow.ToString('o');url=$cfg.url;provider='ngrok';externalOk=$true;automaticRecovery=$true;addressMayChange=$false} | ConvertTo-Json | Set-Content 'data/maintenance/public-watchdog.json' -Encoding UTF8
   return
  }
  $ngrok | ConvertTo-Json | Set-Content 'data/maintenance/ngrok-setup-state.json' -Encoding UTF8
  if($cfg.provider -eq 'ngrok'){
   @{checkedAt=[DateTime]::UtcNow.ToString('o');url=$cfg.url;provider='ngrok';externalOk=$false;reason=$ngrok.reason;automaticRecovery=$true;addressMayChange=$false} | ConvertTo-Json | Set-Content 'data/maintenance/public-watchdog.json' -Encoding UTF8
   return
  }
 }
 # Prefer the already-working stable address before touching a legacy quick tunnel.
 $stableUrl='https://ganyan-zekasi.tailab9792.ts.net'
 try{$stableProbe=Invoke-RestMethod ($stableUrl+'/api/health') -TimeoutSec 6}catch{$stableProbe=$null}
 if($stableProbe.ok){
  if($cfg.url -ne $stableUrl){$cfg.previousUrl=$cfg.url;$cfg.url=$stableUrl;$cfg.provider='tailscale-funnel';$cfg.temporary=$false;$cfg.verifiedAt=[datetime]::UtcNow.ToString('o');$cfg|ConvertTo-Json|Set-Content 'data/maintenance/public-address.json' -Encoding UTF8}
  @{checkedAt=[datetime]::UtcNow.ToString('o');url=$stableUrl;externalOk=$true;stableHealthy=$true;stableUrl=$stableUrl;changes=$changes;automaticRecovery=$true;addressMayChange=$false}|ConvertTo-Json|Set-Content 'data/maintenance/public-watchdog.json' -Encoding UTF8
  return
 }
 $tunnel=Get-CimInstance Win32_Process -Filter "ProcessId=$($meta.tunnelPid)" -ErrorAction SilentlyContinue
 if(-not $tunnel -or ($tunnel.CommandLine -and $tunnel.CommandLine -notlike '*cloudflared*')){
  $t=Start-Process 'D:\Tools\cloudflared.exe' -ArgumentList 'tunnel','--url','http://127.0.0.1:8793','--no-autoupdate' -WorkingDirectory 'D:\Apps\HorseRide' -WindowStyle Hidden -RedirectStandardOutput 'D:\Apps\HorseRide\data\maintenance\tunnel-recovery.stdout.log' -RedirectStandardError 'D:\Apps\HorseRide\data\maintenance\tunnel-recovery.stderr.log' -PassThru
  $meta.tunnelPid=$t.Id;$changes+='tunnel_started'
 }
 $log=Get-Content 'data/maintenance/tunnel-recovery.stderr.log' -Raw -ErrorAction SilentlyContinue
 $candidate=''
 if(-not [string]::IsNullOrEmpty($log)){$candidate=[regex]::Match($log,'https://[a-z0-9-]+\.trycloudflare\.com').Value}
 $stableUrl='https://ganyan-zekasi.tailab9792.ts.net'
 $stableHealthy=$false
 try{$stableHealth=Invoke-RestMethod ($stableUrl+'/api/health') -TimeoutSec 6;$stableHealthy=[bool]$stableHealth.ok}catch{}
 if($stableHealthy){$candidate=$stableUrl}
 $external=$null
 if($candidate){
  try{$external=Invoke-RestMethod ($candidate+'/api/health') -TimeoutSec 8}catch{}
  if($external.ok -and $candidate -ne $cfg.url){$cfg.previousUrl=$cfg.url;$cfg.url=$candidate;$cfg.provider=if($stableHealthy){'tailscale-funnel'}else{'cloudflare-quick-tunnel'};$cfg.temporary=(-not $stableHealthy);$cfg.verifiedAt=[DateTime]::UtcNow.ToString('o');$cfg | ConvertTo-Json | Set-Content 'data/maintenance/public-address.json' -Encoding UTF8;$changes+='verified_address_updated'}
 }
 $meta | ConvertTo-Json | Set-Content -LiteralPath $metaPath -Encoding UTF8
 @{checkedAt=[DateTime]::UtcNow.ToString('o');url=$cfg.url;externalOk=[bool]$external.ok;changes=$changes;automaticRecovery=$true;addressMayChange=(-not $stableHealthy);stableUrl=$stableUrl;stableHealthy=$stableHealthy} | ConvertTo-Json | Set-Content 'data/maintenance/public-watchdog.json' -Encoding UTF8
} finally { $mutex.ReleaseMutex();$mutex.Dispose() }






