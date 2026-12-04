$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'start-horseride-detached.ps1')
$queue='D:\Apps\HorseRide\data\instagram\gazi-documentary-queue.json'
if(-not(Test-Path -LiteralPath $queue)){return}
$q=Get-Content -LiteralPath $queue -Raw|ConvertFrom-Json
$day=[TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([datetime]::UtcNow,'Turkey Standard Time').ToString('yyyy-MM-dd')
if($q.items){$gaziDayMatches=@($q.items|Where-Object {$_.day -eq $day});if($gaziDayMatches.Count -gt 1){throw 'Duplicate Gazi date in queue'};$q=if($gaziDayMatches.Count){$gaziDayMatches[0]}else{$null}}
if(-not $q -or $q.day -ne $day){return}
$command='"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File "D:\Apps\HorseRide\server\run-gazi-documentary-detached.ps1"'
$created=Start-HorseRideDetached -CommandLine $command -WorkingDirectory 'D:\Apps\HorseRide'
@{status='dispatched_not_completed';pid=$created;day=$day;publicationId=$q.publicationId;codexRequired=$false}|ConvertTo-Json|Set-Content -LiteralPath 'D:\Apps\HorseRide\data\maintenance\gazi-documentary-dispatch.json' -Encoding UTF8

