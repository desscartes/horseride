# One dated pending replacement, resumed by the existing credentialed local task.
$ErrorActionPreference='Stop';$app='D:\Apps\HorseRide';$dir=Join-Path $app 'data\instagram\history-daily-2026-11-24-gazi-1929-narrated-documents'
$day=[TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([datetime]::UtcNow,'Turkey Standard Time').ToString('yyyy-MM-dd')
if($day -ne '2026-11-24' -or -not(Test-Path -LiteralPath $dir)){exit 0}
$lock=$null
try{
 try{$lock=[IO.File]::Open((Join-Path $dir 'replacement-agent.lock'),[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)}catch{exit 0}
 $receipt=Join-Path $dir 'publication.json';if(Test-Path -LiteralPath $receipt){$r=Get-Content -LiteralPath $receipt -Raw|ConvertFrom-Json;if($r.status -eq 'published_verified'){exit 0};if($r.status -eq 'publishing_unknown'){exit 1}}
 if(-not(Test-Path -LiteralPath (Join-Path $dir 'final-quality-approval.json'))){exit 0}
 & 'D:\Tools\node-v24.15.0-win-x64\node.exe' '--use-system-ca' (Join-Path $app 'server\history-final-quality.mjs') $dir *> (Join-Path $dir 'replacement-quality.log');if($LASTEXITCODE -ne 0){exit 0}
 & 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe' -NoProfile -NonInteractive -ExecutionPolicy Bypass -File (Join-Path $app 'server\verify-gazi-rejected-removal.ps1') *> (Join-Path $dir 'replacement-removal.log')
 $proof=Get-Content -LiteralPath (Join-Path $dir 'removal-verification.json') -Raw|ConvertFrom-Json;if($proof.status -ne 'removal_verified'){exit 0}
 Push-Location $app
 try{& 'D:\Tools\node-v24.15.0-win-x64\node.exe' '--use-system-ca' (Join-Path $app 'server\publish-gazi-year-replacement.mjs') *> (Join-Path $dir 'replacement-publication.log');$code=$LASTEXITCODE}finally{Pop-Location}
 exit $code
}finally{if($lock){$lock.Dispose()}}
