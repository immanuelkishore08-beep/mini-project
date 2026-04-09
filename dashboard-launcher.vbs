' VBScript Smart Dashboard Launcher
' Auto-creates desktop shortcut on first run, then launches dashboard silently

Set objShell = CreateObject("WScript.Shell")
Set objFSO = CreateObject("Scripting.FileSystemObject")

' Get the directory where this script is located
scriptPath = objFSO.GetParentFolderName(WScript.ScriptFullName)
objShell.CurrentDirectory = scriptPath

' Define paths
pythonExe = scriptPath & "\.venv\Scripts\python.exe"
batchFile = scriptPath & "\dashboard-app.bat"
desktopPath = objShell.SpecialFolders("Desktop")
shortcutPath = desktopPath & "\Dashboard App.lnk"

' Check if Python exists
If Not objFSO.FileExists(pythonExe) Then
    objShell.Popup "ERROR: Python environment not found!" & vbCrLf & vbCrLf & "Path: " & pythonExe, 0, "Dashboard Error", 16
    WScript.Quit 1
End If

' Create desktop shortcut on first run (if it doesn't exist)
If Not objFSO.FileExists(shortcutPath) Then
    Set objShortcut = objShell.CreateShortcut(shortcutPath)
    objShortcut.TargetPath = batchFile
    objShortcut.WorkingDirectory = scriptPath
    objShortcut.WindowStyle = 7  ' Minimized
    objShortcut.Description = "Deep Learning Dashboard Launcher - Double-click to open"
    objShortcut.Save
    
    ' Show message about shortcut creation
    objShell.Popup "✅ Desktop shortcut created!" & vbCrLf & vbCrLf & "📌 HOW TO PIN TO TASKBAR:" & vbCrLf & "1. Go to Desktop" & vbCrLf & "2. Right-click 'Dashboard App' shortcut" & vbCrLf & "3. Select 'Pin to taskbar'" & vbCrLf & vbCrLf & "Now launching dashboard...", 5, "Dashboard Setup", 64
End If

' Kill existing Streamlit processes (silently)
objShell.Run "powershell -Command ""Stop-Process -Name 'streamlit' -Force -ErrorAction SilentlyContinue""", 0, False
WScript.Sleep 1000

' Launch dashboard (completely hidden)
port = 8501
dashboardCmd = pythonExe & " -m streamlit run src/dashboard.py --server.headless true --server.port " & port

objShell.Run dashboardCmd, 0, False

' Wait for startup
WScript.Sleep 3000

' Open browser
objShell.Run "cmd /c start http://localhost:" & port, 0, False
