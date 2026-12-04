$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'start-horseride-detached.ps1')
$app='D:\Apps\HorseRide'
# The Node entrypoint owns the existing PID/start-time-bound agent.lock.
# WMI decouples Graph carousel latency from the short scheduler task's job limit.
$command='"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File "D:\Apps\HorseRide\server\run-instagram-feed-detached.ps1"'
$pidCreated=Start-HorseRideDetached -CommandLine $command -WorkingDirectory $app
@{status='dispatched_not_completed';pid=$pidCreated;checkedAt=[datetime]::UtcNow.ToString('o');proofRequired='published_verified receipt and permalink';codexRequired=$false}|ConvertTo-Json|Set-Content -LiteralPath "$app\data\maintenance\instagram-feed-dispatch.json" -Encoding UTF8
