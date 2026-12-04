$ErrorActionPreference='Stop'
$free=[long](Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024
$priority=$false
try{$q=Get-Content 'D:\Apps\HorseRide\data\maintenance\current-video-priority.json' -Raw|ConvertFrom-Json;$today=[TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([datetime]::UtcNow,'Turkey Standard Time').ToString('yyyy-MM-dd');if($q.day -eq $today -and $q.publicationId -match '^history-daily-[a-z0-9-]+$'){$receipt='D:\Apps\HorseRide\data\instagram\'+$q.publicationId+'\publication.json';$priority=-not(Test-Path $receipt);if(-not $priority){$priority=(Get-Content $receipt -Raw|ConvertFrom-Json).status -ne 'published_verified'}}}catch{}
if($free -ge 2GB -and -not $priority){return}
$rows=@(Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object {$_.CommandLine -match 'D:[/\\]Apps[/\\]HorseRide[/\\]server[/\\](?:run-history-source-task|history_auto_curator)\.py(?:"|\s|$)'})
foreach($p in $rows){Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue}
try{Invoke-RestMethod http://127.0.0.1:11436/api/generate -Method Post -ContentType application/json -Body '{"model":"qwen3:4b-instruct","keep_alive":0}' -TimeoutSec 10|Out-Null}catch{}
@{checkedAt=[datetime]::UtcNow.ToString('o');status='background_research_yielded_for_application';availableBytes=$free;stoppedPids=@($rows.ProcessId)}|ConvertTo-Json|Set-Content 'D:\Apps\HorseRide\data\maintenance\application-memory-guard.json' -Encoding UTF8
