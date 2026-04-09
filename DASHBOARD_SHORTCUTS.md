# 🎯 Dashboard App Shortcuts

## Quick Start (3 ways)

### Option 1: Desktop Shortcut (EASIEST) ⭐
```
1. Double-click: create-shortcut.bat
2. A shortcut "Dashboard App.lnk" will appear on Desktop
3. Double-click the shortcut to launch the dashboard
```

### Option 2: Direct Launcher
```
Double-click: dashboard-app.bat
(The dashboard will launch in your browser)
```

### Option 3: Python Launcher
```
python launcher.py
```

---

## 📌 Pin to Taskbar / Start Menu

After creating the desktop shortcut (Option 1):

**Pin to Taskbar:**
1. Right-click `Dashboard App.lnk` on Desktop
2. Select "Pin to taskbar"
3. Now it appears in your taskbar for quick access

**Pin to Start Menu:**
1. Right-click `Dashboard App.lnk` on Desktop
2. Select "Pin to Start" 
3. Access from Windows Start Menu

---

## 🚀 Features

✅ **No Terminal Window** - Launches cleanly  
✅ **Auto-Browser Open** - Opens dashboard URL automatically  
✅ **Port Management** - Kills old processes automatically  
✅ **Error Handling** - Detects and shows setup issues  
✅ **Clean Shutdown** - Close the launcher window to stop dashboard  

---

## 🔧 What Each File Does

| File | Purpose |
|------|---------|
| `dashboard-app.bat` | Main launcher (drag to desktop to create shortcut) |
| `launcher.py` | Python-based launcher (advanced option) |
| `create-shortcut.bat` | Automatically creates desktop shortcut |

---

## 📝 Customization

### Change Dashboard Port
Edit `dashboard-app.bat` and change:
```batch
set PORT=8501
```
to your desired port (e.g., `8504`)

### Change Shortcut Name/Icon
Run `create-shortcut.bat` and modify:
```batch
set "SHORTCUT_NAME=My Dashboard"
```

---

## ❓ Troubleshooting

**Dashboard doesn't open:**
- Check if port 8501 is already in use
- Run `create-shortcut.bat` again to recreate shortcut

**Python not found:**
- Ensure `.venv` is activated
- Verify Python exists at: `.venv\Scripts\python.exe`

**Port already in use:**
- The script automatically kills previous instances
- Wait 2-3 seconds after closing

---

## 💡 Pro Tips

1. **Quick Access**: Pin shortcut to taskbar for 1-click launch
2. **Multiple Dashboards**: Change PORT and create multiple shortcuts
3. **Batch Operations**: Run `dashboard-app.bat` in batch scripts
4. **Silent Launch**: Use `launcher.py` for no console output

---

**Created**: April 2026  
**Dashboard**: Deep Learning Flight Analysis System
