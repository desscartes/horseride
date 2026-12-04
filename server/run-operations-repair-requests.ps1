$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$dir=Join-Path $root 'data\maintenance'
$statePath=Join-Path $dir 'operations-repair-request-state.json'
$state=@{}
if(Test-Path -LiteralPath $statePath){$old=Get-Content -LiteralPath $statePath -Raw|ConvertFrom-Json;foreach($p in $old.PSObject.Properties){$state[$p.Name]=$p.Value}}
function Save-State { $state|ConvertTo-Json -Depth 8|Set-Content -Encoding utf8 -LiteralPath $statePath }
$state.identity=[Security.Principal.WindowsIdentity]::GetCurrent().Name
$state.checkedAt=[datetime]::UtcNow.ToString('o')
Save-State
$reloadPath=Join-Path $dir 'reload-supervisor.json'
if(Test-Path -LiteralPath $reloadPath){
 $r=Get-Content -LiteralPath $reloadPath -Raw|ConvertFrom-Json
 $valid=$r.id -and $r.requestedAt -and ([datetime]::UtcNow-[datetime]::Parse($r.requestedAt).ToUniversalTime()).TotalHours -lt 24 -and ((Get-FileHash -LiteralPath (Join-Path $root 'server\service-supervisor.mjs') -Algorithm SHA256).Hash.ToLowerInvariant() -eq $r.supervisorSha256)
 $due=-not $state.reloadAttemptAt -or ([datetime]::UtcNow-[datetime]::Parse($state.reloadAttemptAt).ToUniversalTime()).TotalMinutes -gt 5
 if($valid -and $state.reloadCompletedId -ne $r.id -and $due){
  $state.reloadAttemptAt=[datetime]::UtcNow.ToString('o');$state.reloadRequestId=$r.id;Save-State
  try{& (Join-Path $root 'server\restart-local-service.ps1');$state.reloadCompletedId=$r.id;$state.reloadStatus='restart_dispatched';$state.Remove('reloadError')}catch{$state.reloadStatus='failed';$state.reloadError=$_.Exception.Message}
  Save-State
 }
}
$p=Join-Path $dir 'operations-process-repair-request.json'
if(Test-Path -LiteralPath $p){
 $r=Get-Content -LiteralPath $p -Raw|ConvertFrom-Json
 $due=-not $state.processAttemptAt -or ([datetime]::UtcNow-[datetime]::Parse($state.processAttemptAt).ToUniversalTime()).TotalMinutes -gt 5
 if($r.id -and $state.processCompletedId -ne $r.id -and $due){
  $state.processAttemptAt=[datetime]::UtcNow.ToString('o');$state.processRequestId=$r.id;Save-State
  try{$state.processResult=& (Join-Path $root 'server\apply-operations-process-repair.ps1');$state.processCompletedId=$r.id;$state.processStatus='applied';$state.Remove('processError')}catch{$state.processStatus='failed';$state.processError=$_.Exception.Message}
  Save-State
 }
}


$inventoryRequest=Join-Path $dir 'operations-inventory-request.json'
if(Test-Path -LiteralPath $inventoryRequest){
 $r=Get-Content -LiteralPath $inventoryRequest -Raw|ConvertFrom-Json
 if($r.id -and $state.inventoryCompletedId -ne $r.id){
  try{& (Join-Path $root 'server\inventory-operations-processes.ps1');$state.inventoryCompletedId=$r.id;Save-State}catch{$state.inventoryError=$_.Exception.Message;Save-State}
 }
}

# Current approved-source video takes precedence over speculative background generation.
& (Join-Path $root 'server\yield-history-research.ps1')
