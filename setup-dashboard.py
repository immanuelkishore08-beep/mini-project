#!/usr/bin/env python
"""
Simple Dashboard Setup - Shows all output clearly
"""

import os
import sys
import subprocess
from pathlib import Path

def print_header(title):
    print("\n" + "="*60)
    print(f"  {title}")
    print("="*60)

def main():
    print_header("DASHBOARD APP SETUP")
    
    # Get paths
    script_path = Path(__file__).parent.absolute()
    desktop_path = Path.home() / "Desktop"
    launcher_path = script_path / "dashboard-launcher.vbs"
    shortcut_path = desktop_path / "Dashboard App.lnk"
    
    print(f"\n[1/4] Checking environment...")
    print(f"  Project: {script_path}")
    print(f"  Desktop: {desktop_path}")
    print(f"  Launcher: {launcher_path}")
    
    # Check launcher exists
    if not launcher_path.exists():
        print(f"\n❌ ERROR: Launcher not found!")
        print(f"  Expected: {launcher_path}")
        input("\nPress Enter to exit...")
        return False
    
    print(f"  ✅ Launcher found")
    
    # Create shortcut
    print(f"\n[2/4] Creating desktop shortcut...")
    
    try:
        import win32com.client
        shell = win32com.client.Dispatch("WScript.Shell")
        shortcut = shell.CreateShortCut(str(shortcut_path))
        shortcut.TargetPath = str(launcher_path)
        shortcut.WorkingDirectory = str(script_path)
        shortcut.WindowStyle = 7  # Minimized
        shortcut.Description = "Deep Learning Dashboard"
        shortcut.save()
        print(f"  ✅ Shortcut created: {shortcut_path}")
    except ImportError:
        # Fallback: Use PowerShell if pywin32 not available
        print(f"  Using PowerShell method...")
        ps_cmd = f'''
$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut('{shortcut_path}')
$Shortcut.TargetPath = '{launcher_path}'
$Shortcut.WorkingDirectory = '{script_path}'
$Shortcut.WindowStyle = 7
$Shortcut.Description = 'Deep Learning Dashboard'
$Shortcut.Save()
Write-Host 'Shortcut created' -ForegroundColor Green
'''
        result = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_cmd],
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0:
            print(f"  ❌ Error: {result.stderr}")
            return False
        
        print(f"  ✅ Shortcut created: {shortcut_path}")
    except Exception as e:
        print(f"  ❌ Error creating shortcut: {e}")
        input("\nPress Enter to exit...")
        return False
    
    # Verify
    print(f"\n[3/4] Verifying shortcut...")
    if shortcut_path.exists():
        print(f"  ✅ Shortcut verified: {shortcut_path}")
    else:
        print(f"  ❌ Shortcut verification failed")
        return False
    
    # Open desktop
    print(f"\n[4/4] Opening Desktop folder...")
    os.startfile(str(desktop_path))
    
    # Success message
    print_header("✅ SETUP COMPLETE!")
    print(f"\n📍 Shortcut created on Desktop: 'Dashboard App'")
    print(f"\n📌 HOW TO PIN TO TASKBAR:")
    print(f"  1. Go to Desktop")
    print(f"  2. Right-click 'Dashboard App'")
    print(f"  3. Select 'Pin to taskbar'")
    print(f"  4. Done! Click taskbar icon to launch")
    print(f"\n   OR just double-click to launch now")
    print("\n" + "="*60 + "\n")
    
    input("Press Enter to close...")
    return True

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        input("\nPress Enter to exit...")
        sys.exit(1)
