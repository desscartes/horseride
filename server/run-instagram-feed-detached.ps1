$ErrorActionPreference='Stop'
$env:PYTHONUTF8='1';$env:HORSERIDE_CHROMIUM_EXE='D:\Tools\HorseRideChromium\chrome-headless-shell.exe'
Set-Location -LiteralPath 'D:\Apps\HorseRide'
& 'D:\Tools\node-v24.15.0-win-x64\node.exe' --use-system-ca 'server\run-instagram-agent.mjs' *> 'data\instagram\agent-detached.log'
exit $LASTEXITCODE
