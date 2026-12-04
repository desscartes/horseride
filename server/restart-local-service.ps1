$ErrorActionPreference = 'Stop'
$taskProjectRoot = Split-Path -Parent $PSScriptRoot
$taskLockPath = Join-Path $taskProjectRoot 'data\maintenance\supervisor.lock'
if (Test-Path -LiteralPath $taskLockPath) {
  $taskOwner = Get-Content -LiteralPath $taskLockPath -Raw | ConvertFrom-Json
  $taskProcess = Get-CimInstance Win32_Process -Filter ("ProcessId=" + [int]$taskOwner.pid)
  if ($taskProcess) {
    if ($taskProcess.Name -ne 'node.exe' -or $taskProcess.CommandLine -notlike ('*' + $taskProjectRoot + '\server\service-supervisor.mjs*')) { throw 'Kayitli PID bu projenin gozetmeni olarak dogrulanamadi; durdurulmadi.' }
    $taskChildren = Get-CimInstance Win32_Process -Filter ("ParentProcessId=" + [int]$taskOwner.pid)
    Stop-Process -Force -Confirm:$false -Id ([int]$taskOwner.pid) -ErrorAction Stop
    foreach ($taskChild in $taskChildren) {
      if ($taskChild.Name -eq 'node.exe' -and $taskChild.CommandLine -match 'server[/\\](index|capture-prestart)\.mjs') { Stop-Process -Force -Confirm:$false -Id $taskChild.ProcessId -ErrorAction SilentlyContinue }
    }
    if (Test-Path -LiteralPath $taskLockPath) {
      $taskCurrentOwner = Get-Content -LiteralPath $taskLockPath -Raw | ConvertFrom-Json
      if ($taskCurrentOwner.pid -eq $taskOwner.pid) { Remove-Item -LiteralPath $taskLockPath }
    }
  }
}
$taskNode = 'D:\Tools\node-v24.15.0-win-x64\node.exe'
if (-not (Test-Path -LiteralPath $taskNode)) { throw 'Pinned Node runtime missing.' }
. (Join-Path $PSScriptRoot 'start-horseride-detached.ps1')
$taskDetachedPid=Start-HorseRideDetached -CommandLine ('"'+$taskNode+'" --use-system-ca "'+(Join-Path $taskProjectRoot 'server\service-supervisor.mjs')+'"') -WorkingDirectory $taskProjectRoot
Write-Output 'Ganyan Zekasi servisi sabit Node runtime ile baslatiliyor. Devam eden egitim sureci durdurulmaz.'

