$ErrorActionPreference='Stop'
Set-Location -LiteralPath 'D:\Apps\HorseRide'
$env:PYTHONUTF8='1'
& 'D:\Apps\HorseRide\server\dispatch-daily-history.ps1'
& 'D:\Tools\node-v24.15.0-win-x64\node.exe' 'D:\Apps\HorseRide\server\publication-watchdog.mjs' '--context=nightly-video'
# Dispatch is not completion: exact receipts remain mandatory in watchdog/supervisor.
exit $LASTEXITCODE
