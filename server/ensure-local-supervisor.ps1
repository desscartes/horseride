$ErrorActionPreference='Stop'
$taskProjectRoot=Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot 'start-horseride-detached.ps1')
& (Join-Path $PSScriptRoot 'recover-corrupt-boot-locks.ps1')
$taskEnsurePath=Join-Path $taskProjectRoot 'data\maintenance\supervisor-ensure.json'
$taskEnsureResult=@{checkedAt=[datetime]::UtcNow.ToString('o');status='checking';pid=$null}
$taskEnsureMutex=New-Object Threading.Mutex($false,'Local\HorseRideSupervisorRecovery')
$taskEnsureOwns=$false
try{try{$taskEnsureOwns=$taskEnsureMutex.WaitOne(0)}catch [Threading.AbandonedMutexException]{$taskEnsureOwns=$true};if(-not $taskEnsureOwns){return}
 $taskEnsureLock=Join-Path $taskProjectRoot 'data\maintenance\supervisor.lock'
 if(Test-Path -LiteralPath $taskEnsureLock){
  try{
   $taskEnsureOwner=Get-Content -LiteralPath $taskEnsureLock -Raw|ConvertFrom-Json
   if(-not $taskEnsureOwner.pid -or [int]$taskEnsureOwner.pid -le 0){$taskEnsureResult.status='ownership_unknown_no_duplicate';return}
   $taskEnsureBoot=(Get-CimInstance Win32_OperatingSystem -ErrorAction Stop).LastBootUpTime.ToUniversalTime()
   $taskEnsureOwnerStarted=[datetime]::Parse($taskEnsureOwner.startedAt).ToUniversalTime()
   $taskEnsureOldBoot=$taskEnsureOwnerStarted -lt $taskEnsureBoot.AddSeconds(-5)
   $taskEnsureProcess=$null
   if($taskEnsureOldBoot){$taskEnsureResult.reason='lock_owner_from_previous_boot_ignored'}
   else{
    $taskEnsureProcess=Get-CimInstance Win32_Process -Filter ("ProcessId="+[int]$taskEnsureOwner.pid) -ErrorAction Stop
    if($taskEnsureProcess -and $taskEnsureProcess.CreationDate.ToUniversalTime() -gt $taskEnsureOwnerStarted.AddSeconds(5)){$taskEnsureProcess=$null;$taskEnsureResult.reason='lock_pid_reused_new_process_not_touched'}
   }
   if($taskEnsureProcess){
    $taskEnsureResult.pid=[int]$taskEnsureOwner.pid
    if($taskEnsureProcess.Name -eq 'node.exe' -and $taskEnsureProcess.CommandLine -match 'server[/\\]service-supervisor\.mjs(?:\s|"|$)'){$taskEnsureResult.status='verified_supervisor_alive'}else{$taskEnsureResult.status='ownership_unknown_no_duplicate'}
    return
   }
  }catch{$taskEnsureResult.status='ownership_probe_failed_no_duplicate';$taskEnsureResult.reason=$_.Exception.GetType().Name;return}
 }
 $taskEnsureSocket=New-Object Net.Sockets.TcpClient
 try{
  $taskEnsureConnecting=$taskEnsureSocket.ConnectAsync('127.0.0.1',8788)
  if(-not $taskEnsureConnecting.Wait(4000)){$taskEnsureResult.status='port_probe_timeout_no_duplicate';return}
  if($taskEnsureSocket.Connected){$taskEnsureResult.status='api_port_occupied_no_duplicate';return}
 }catch [AggregateException]{
  $taskEnsureInner=$_.Exception.InnerException
  if($taskEnsureInner -isnot [Net.Sockets.SocketException] -or $taskEnsureInner.SocketErrorCode -ne [Net.Sockets.SocketError]::ConnectionRefused){$taskEnsureResult.status='port_probe_unknown_no_duplicate';return}
 }catch{$taskEnsureResult.status='port_probe_unknown_no_duplicate';return}finally{$taskEnsureSocket.Dispose()}
 $taskEnsurePending=Join-Path $taskProjectRoot 'data\maintenance\supervisor-start-request.json'
 if(Test-Path -LiteralPath $taskEnsurePending){
  $taskEnsurePrevious=Get-Content -LiteralPath $taskEnsurePending -Raw|ConvertFrom-Json
  if(([datetime]::UtcNow-[datetime]::Parse($taskEnsurePrevious.startedAt).ToUniversalTime()).TotalSeconds -lt 60){$taskEnsureResult.status='recent_start_pending_no_duplicate';return}
 }
 $taskEnsurePid=Start-HorseRideDetached -CommandLine '"D:\Tools\node-v24.15.0-win-x64\node.exe" --use-system-ca "D:\Apps\HorseRide\server\service-supervisor.mjs"' -WorkingDirectory $taskProjectRoot
 @{pid=$taskEnsurePid;startedAt=[datetime]::UtcNow.ToString('o')}|ConvertTo-Json|Set-Content -Encoding utf8 -LiteralPath $taskEnsurePending
 $taskEnsureResult.status='supervisor_started_detached';$taskEnsureResult.pid=$taskEnsurePid
}finally{
 $taskEnsureResult|ConvertTo-Json -Depth 4|Set-Content -Encoding utf8 -LiteralPath $taskEnsurePath
 if($taskEnsureOwns){$taskEnsureMutex.ReleaseMutex()};$taskEnsureMutex.Dispose()
}
