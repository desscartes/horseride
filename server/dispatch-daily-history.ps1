$ErrorActionPreference='Stop'
$env:PYTHONUTF8='1'
. (Join-Path $PSScriptRoot 'start-horseride-detached.ps1')
$app='D:\Apps\HorseRide'
$worker='daily-history-engine.py'
$istanbulDay=[TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([datetime]::UtcNow,'Turkey Standard Time').ToString('yyyy-MM-dd')
# EARLY_VIDEO_DISPATCH_V2: 01:00 onwards, also resumed by boot/password publisher.
$localHour=[TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([datetime]::UtcNow,'Turkey Standard Time').Hour
if($localHour -lt 1){exit 0}
$statePath="$app\data\maintenance\daily-history-engine.json"
if(Test-Path -LiteralPath $statePath){
 $state=Get-Content -LiteralPath $statePath -Raw|ConvertFrom-Json
 if($state.day -eq $istanbulDay -and $state.status -eq 'published_verified'){$worker='prepare-history-stock.py'}
}
# Prepare future documentary stock at night only after today's final approval.
# The explicit replacement guard below always has priority over stock generation.
try {
 $plannedWorker=& 'D:\Tools\node-v24.15.0-win-x64\node.exe' "$app\server\history-dispatch-plan.mjs"
 if($LASTEXITCODE -eq 0 -and $plannedWorker -in @('daily-history-engine.py','prepare-history-stock.py')){$worker=$plannedWorker}
}catch{}
$replacementPath="$app\data\instagram\history-replacement-request.json"
if(Test-Path -LiteralPath $replacementPath){
 $replacement=Get-Content -LiteralPath $replacementPath -Raw|ConvertFrom-Json
 if($replacement.userRequested -and $replacement.day -eq $istanbulDay -and $replacement.status -ne 'published_verified'){$worker='daily-history-engine.py'}
}
$processes=Get-CimInstance Win32_Process -Filter "Name='python.exe'" -ErrorAction Stop
if($processes|Where-Object {$_.CommandLine -match '[\\/]server[\\/](daily-history-engine|prepare-history-stock|run-history-worker)\.py(?:"|\s|$)'}){@{status='worker_running';noDuplicateStarted=$true}|ConvertTo-Json -Compress;exit 0}
# WMI launches independently of the short scheduled task's Windows job object.
# Preserve only standard profile paths/names, never tokens or arbitrary environment variables.
$taskHistoryProfile=@{}
foreach($taskHistoryKey in @('USERPROFILE','LOCALAPPDATA','APPDATA','USERNAME','USERDOMAIN','TEMP','TMP')){$taskHistoryProfile[$taskHistoryKey]=[Environment]::GetEnvironmentVariable($taskHistoryKey)}
$taskHistoryProfilePath="$app\data\maintenance\history-worker-profile.json"
$taskHistoryProfileTemp=$taskHistoryProfilePath+".$PID.tmp"
$taskHistoryProfile|ConvertTo-Json|Set-Content -LiteralPath $taskHistoryProfileTemp -Encoding utf8
Move-Item -LiteralPath $taskHistoryProfileTemp -Destination $taskHistoryProfilePath -Force
$taskHistoryCommand='"'+$app+'\.venv\Scripts\python.exe" -X utf8 -u "'+$app+'\server\run-history-worker.py" '+$worker
$taskHistoryPid=Start-HorseRideDetached -CommandLine $taskHistoryCommand -WorkingDirectory $app
@{status='worker_started';pid=$taskHistoryPid;worker=$worker;detached=$true}|ConvertTo-Json -Compress
