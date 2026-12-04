function Start-HorseRideDetached {
 param([Parameter(Mandatory=$true)][string]$CommandLine,[Parameter(Mandatory=$true)][string]$WorkingDirectory)
 $startup=([wmiclass]'Win32_ProcessStartup').CreateInstance()
 $startup.ShowWindow=0
 $r=([wmiclass]'Win32_Process').Create($CommandLine,$WorkingDirectory,$startup)
 if([int]$r.ReturnValue -ne 0){throw ('Detached process start failed: '+[int]$r.ReturnValue)}
 return [int]$r.ProcessId
}
