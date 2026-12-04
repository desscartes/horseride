$ErrorActionPreference='Stop'
$root='D:\Apps\HorseRide'
$q=Get-Content -LiteralPath "$root\data\instagram\gazi-documentary-queue.json" -Raw|ConvertFrom-Json
$today=[TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([datetime]::UtcNow,'Turkey Standard Time').ToString('yyyy-MM-dd')
if($q.items){$q=@($q.items|Where-Object {$_.day -eq $today}|Select-Object -First 1)[0]}
if(-not $q -or $q.day -ne $today){return}
$receipt="$root\data\instagram\$($q.publicationId)\publication.json"
if((Test-Path -LiteralPath $receipt) -and (Get-Content -LiteralPath $receipt -Raw|ConvertFrom-Json).status -eq 'published_verified'){return}
$rows=@(Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'D:[/\\]Apps[/\\]HorseRide[/\\]server[/\\](?:run-history-source-task|history_auto_curator)\.py(?:"|\s|$)' })
foreach($p in $rows){Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue}
try{$body='{"model":"qwen3:4b-instruct","keep_alive":0}';Invoke-RestMethod http://127.0.0.1:11436/api/generate -Method Post -ContentType application/json -Body $body -TimeoutSec 10|Out-Null}catch{}
@{checkedAt=[datetime]::UtcNow.ToString('o');status='background_source_research_yielded';stoppedPids=@($rows.ProcessId);unrelatedServicesTouched=$false}|ConvertTo-Json|Set-Content -LiteralPath "$root\data\maintenance\history-source-yield.json" -Encoding UTF8
