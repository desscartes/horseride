$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$dir=Join-Path $root 'data\maintenance'
$boot=(Get-CimInstance Win32_OperatingSystem -ErrorAction Stop).LastBootUpTime.ToUniversalTime()
$results=@()
foreach($name in @('supervisor.lock','completion-supervisor.lock')){
 $p=Join-Path $dir $name
 if(-not(Test-Path -LiteralPath $p)){continue}
 $item=Get-Item -LiteralPath $p
 if($item.LastWriteTimeUtc -ge $boot.AddSeconds(-5)){continue}
 $raw=[IO.File]::ReadAllText($p)
 try{$parsed=$raw|ConvertFrom-Json -ErrorAction Stop;if($parsed.pid -and $parsed.startedAt){continue}}catch{}
 # A malformed lock last written before boot cannot belong to a surviving process.
 $dest=$p+'.corrupt.'+[datetime]::UtcNow.ToString('yyyyMMddTHHmmssfff')
 if(-not $dest.StartsWith($dir+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Out of scope quarantine path'}
 Move-Item -LiteralPath $p -Destination $dest
 $results+=@{file=$name;status='prior_boot_corrupt_lock_quarantined';backup=$dest;lastWriteUtc=$item.LastWriteTimeUtc.ToString('o')}
}
@{checkedAt=[datetime]::UtcNow.ToString('o');bootAt=$boot.ToString('o');results=$results;processesStopped=$false}|ConvertTo-Json -Depth 6|Set-Content -LiteralPath (Join-Path $dir 'corrupt-boot-lock-recovery.json') -Encoding UTF8
