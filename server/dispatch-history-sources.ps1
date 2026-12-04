$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'start-horseride-detached.ps1')
# Existing Password-logon task owns this launch; no interactive logon/UAC dependency.
if ([TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([datetime]::UtcNow,'Turkey Standard Time').Hour -lt 1) { return }
$command='"D:\Apps\HorseRide\.venv\Scripts\python.exe" -X utf8 "D:\Apps\HorseRide\server\run-history-source-task.py"'
$created=Start-HorseRideDetached -CommandLine $command -WorkingDirectory 'D:\Apps\HorseRide'
@{status='dispatched_not_completed';pid=$created;checkedAt=[datetime]::UtcNow.ToString('o');canPublish=$false;proofRequired='source materialization and actual video preflight';codexRequired=$false}|ConvertTo-Json|Set-Content -LiteralPath 'D:\Apps\HorseRide\data\maintenance\history-source-dispatch.json' -Encoding UTF8
