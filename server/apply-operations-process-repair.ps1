$ErrorActionPreference='Stop'
$taskProjectRoot=Split-Path -Parent $PSScriptRoot
$path=Join-Path $taskProjectRoot 'data\maintenance\operations-process-repair-request.json'
if(-not(Test-Path -LiteralPath $path)){exit 0}
$request=Get-Content -LiteralPath $path -Raw|ConvertFrom-Json
if(-not $request.id -or ([datetime]::UtcNow-[datetime]::Parse($request.requestedAt).ToUniversalTime()).TotalHours -gt 24){throw 'Repair request missing or expired.'}
$results=@()
if($request.collectionPid){
 $gate=Get-Content -LiteralPath (Join-Path $taskProjectRoot 'data\maintenance\collection-gate.lock') -Raw|ConvertFrom-Json
 if([int]$gate.pid -ne [int]$request.collectionPid -or $gate.startedAt -ne $request.collectionGateStartedAt){throw 'Collection ownership changed; repair refused.'}
 if(([datetime]::UtcNow-[datetime]::Parse($gate.startedAt).ToUniversalTime()).TotalMinutes -lt 30){throw 'Collection is not aged.'}
 $owner=Get-CimInstance Win32_Process -Filter ("ProcessId="+[int]$gate.pid)
 if($owner){
  if($owner.Name -ne 'node.exe' -or $owner.CommandLine -notmatch 'server[/\\]run-intraday-collection\.mjs(?:\s|"|$)'){throw 'Collection runner command ownership not verified.'}
  $children=@(Get-CimInstance Win32_Process -Filter ("ParentProcessId="+[int]$gate.pid) | Where-Object Name -ne 'conhost.exe')
  foreach($child in $children){if($child.Name -ne 'node.exe' -or $child.CommandLine -notmatch 'server[/\\]program-refresh\.mjs'){throw ('Unrecognised collection child; not stopped. PID='+[int]$child.ProcessId+' name='+$child.Name+' commandVisible='+[bool]$child.CommandLine)}}
  foreach($child in $children){
   $descendants=@(Get-CimInstance Win32_Process -Filter ("ParentProcessId="+[int]$child.ProcessId))
   if($descendants.Count){throw 'Collection has further live descendants; not stopped without an explicit verified plan.'}
  }
  foreach($child in $children){Stop-Process -Force -Confirm:$false -Id $child.ProcessId -ErrorAction Stop}
  Stop-Process -Force -Confirm:$false -Id $owner.ProcessId -ErrorAction Stop
  $results+=@{action='aged_collection';status='verified_runner_and_program_child_stopped';pid=[int]$gate.pid;locksDeleted=$false}
 }else{$results+=@{action='aged_collection';status='owner_already_exited';locksDeleted=$false}}
}
if($request.gatewayPid){
 $gateway=Get-CimInstance Win32_Process -Filter ("ProcessId="+[int]$request.gatewayPid)
 if($gateway){
  if($gateway.Name -ne 'node.exe' -or $gateway.CommandLine -notmatch 'server[/\\]public-gateway\.mjs(?:\s|"|$)'){throw 'Gateway command ownership not verified.'}
  $meta=Get-Content -LiteralPath (Join-Path $taskProjectRoot 'data\maintenance\alternate-public-processes.json') -Raw|ConvertFrom-Json
  if([int]$meta.gatewayPid -ne [int]$request.gatewayPid){throw 'Gateway registered owner changed.'}
  Stop-Process -Force -Confirm:$false -Id $gateway.ProcessId -ErrorAction Stop
  $results+=@{action='gateway_reload';status='verified_old_process_stopped_existing_public_wrapper_restarts';pid=[int]$request.gatewayPid}
 }else{$results+=@{action='gateway_reload';status='owner_already_exited'}}
}
@{requestId=$request.id;checkedAt=[datetime]::UtcNow.ToString('o');results=$results}|ConvertTo-Json -Depth 5


