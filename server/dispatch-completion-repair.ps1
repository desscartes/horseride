param(
 [Parameter(Mandatory=$true)][ValidateSet('operations','publications','maintenance','sources')][string]$Action,
 [Parameter(Mandatory=$true)][ValidatePattern('^\d{4}-\d{2}-\d{2}$')][string]$Day
)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'start-horseride-detached.ps1')
$taskCompletionRoot=Split-Path -Parent $PSScriptRoot
$taskCompletionScripts=@{operations='operations-control-agent.mjs';publications='publication-watchdog.mjs';maintenance='run-completion-maintenance.mjs';sources='revalidate-program-sources.mjs'}
$taskCompletionFile=Join-Path $PSScriptRoot $taskCompletionScripts[$Action]
if(-not(Test-Path -LiteralPath $taskCompletionFile)){throw 'Required repair entrypoint is unavailable.'}
$taskCompletionCommand='"D:\Tools\node-v24.15.0-win-x64\node.exe" --use-system-ca "'+$taskCompletionFile+'"'
if($Action -in @('maintenance','sources')){$taskCompletionCommand+=' '+$Day}
if($Action -eq 'sources'){$taskCompletionCommand+=' --repair-changed'}
$taskCompletionPid=Start-HorseRideDetached -CommandLine $taskCompletionCommand -WorkingDirectory $taskCompletionRoot
@{action=$Action;status='dispatched';pid=$taskCompletionPid}|ConvertTo-Json -Compress
