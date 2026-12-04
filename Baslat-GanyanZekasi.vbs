Set shell = CreateObject("WScript.Shell")
Set fs = CreateObject("Scripting.FileSystemObject")
projectRoot = fs.GetParentFolderName(WScript.ScriptFullName)
nodePath = "D:\Tools\node-v24.15.0-win-x64\node.exe"
If Not fs.FileExists(nodePath) Then
  fs.CreateTextFile(projectRoot & "\service-start-error.log", True).WriteLine "Pinned Node.js 24 runtime missing: " & nodePath
  WScript.Quit 1
End If
shell.CurrentDirectory = projectRoot
result = shell.Run(Chr(34) & nodePath & Chr(34) & " --use-system-ca " & Chr(34) & projectRoot & "\server\service-supervisor.mjs" & Chr(34), 0, True)
WScript.Quit result
