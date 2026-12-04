$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$all=@(Get-CimInstance Win32_Process | Where-Object Name -in @('node.exe','python.exe','pythonw.exe'))
$known=New-Object 'System.Collections.Generic.HashSet[int]'
foreach($p in $all){if($p.CommandLine -match '(?i)HorseRide|server[/\\](index|service-supervisor|program-refresh|run-intraday-collection|public-gateway|analysis-cache-worker|analysis-worker|model-ranking-worker)\.mjs'){$null=$known.Add([int]$p.ProcessId)}}
for($i=0;$i -lt 4;$i++){foreach($p in $all){if($known.Contains([int]$p.ParentProcessId)){$null=$known.Add([int]$p.ProcessId)}}}
$rows=@($all|Where-Object {$known.Contains([int]$_.ProcessId)}|ForEach-Object {
 $script=[regex]::Match([string]$_.CommandLine,'(?i)(?:server[/\\])([a-z0-9_-]+\.(?:mjs|py|ps1))').Value
 if(-not $script){$script=[regex]::Match([string]$_.CommandLine,'(?i)([a-z0-9_-]+\.py)(?:\s|"|$)').Groups[1].Value}
 @{pid=[int]$_.ProcessId;parentPid=[int]$_.ParentProcessId;createdAt=$_.CreationDate;name=$_.Name;script=$script;commandVisible=[bool]$_.CommandLine}
})
@{checkedAt=[datetime]::UtcNow.ToString('o');identity=[Security.Principal.WindowsIdentity]::GetCurrent().Name;rows=$rows;unknownNodePythonCount=@($all|Where-Object {-not $known.Contains([int]$_.ProcessId)}).Count}|ConvertTo-Json -Depth 6|Set-Content -Encoding utf8 -LiteralPath (Join-Path $root 'data\maintenance\operations-process-inventory.json')
