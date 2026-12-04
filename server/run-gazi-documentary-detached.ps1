$ErrorActionPreference='Stop'
Set-Location -LiteralPath 'D:\Apps\HorseRide'
$lock=$null
try{
 try{$lock=[IO.File]::Open('D:\Apps\HorseRide\data\maintenance\gazi-documentary-worker.lock',[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)}catch [IO.IOException]{exit 0}
 & 'D:\Tools\node-v24.15.0-win-x64\node.exe' --use-system-ca 'D:\Apps\HorseRide\server\publish-gazi-documentary.mjs' *> 'D:\Apps\HorseRide\data\maintenance\gazi-documentary-worker.log'
 exit $LASTEXITCODE
}finally{if($lock){$lock.Dispose()}}
