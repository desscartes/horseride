$ErrorActionPreference='Stop'
$action=New-ScheduledTaskAction -Execute 'powershell.exe' -Argument '-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File D:\Apps\HorseRide\server\run-nightly-video-task.ps1' -WorkingDirectory 'D:\Apps\HorseRide'
$trigger=New-ScheduledTaskTrigger -Daily -At '01:00'
$settings=New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 11) -WakeToRun -Hidden
$principal=New-ScheduledTaskPrincipal -UserId ([Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName 'HorseRide-Nightly-Video-Preparation' -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Description 'Daily 01:00 source-grounded history video preparation; ready by 12:00, published by 24:00. Quality gates stay closed on failure.' -Force
