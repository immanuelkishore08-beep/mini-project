# 🚀 Dashboard Launch Guide

## Quick Start

### **Option 1: PowerShell (Recommended for Windows)**
```powershell
.\LAUNCH_DASHBOARD.ps1
```

### **Option 2: Batch File (Legacy)**
```cmd
LAUNCH_DASHBOARD.bat
```

### **Option 3: Manual Command**
```powershell
streamlit run src/dashboard.py
```

---

## 🌐 Access the Dashboard

**Open your browser and go to:**
```
http://localhost:8501
```

---

## 🎯 What to Do

1. **Dashboard loads** → You see the home page with system status
2. **Go to sidebar** → Click `🏠 Home / Demo`
3. **Enter flight details:**
   - Select Airline, Origin, Destination
   - Pick Date and Time
   - (Optional) Adjust operational conditions
4. **Click "▶️ ANALYZE THIS FLIGHT"**
5. **See complete results:**
   - Disruption prediction
   - Passenger stress level
   - Notification messages
   - Smart recommendations
   - Route alternatives
   - System impact dashboard

---

## ❌ Connection Error? (FIXED)

**Problem:** "Connection refused" or "Cannot connect to localhost:8501"

**Solution:** Run the launcher script - it cleans up old processes automatically:
```powershell
.\LAUNCH_DASHBOARD.ps1
```

---

## 📋 Navigation Menu

After loading, use the left sidebar to access:

- 🏠 **Home / Demo** ← START HERE (Complete workflow)
- 🔮 Delay Prediction (Detailed analysis)
- 🌊 Cascade Analysis (Network impact)
- 👥 Passenger Impact (Stress analysis)
- 🛣️ Route Alternatives (Rebooking options)
- 📧 Notifications (Message center)
- 📊 Performance (System analytics)
- 🎯 Command Center (Integrated analysis)

---

## 🛑 Stop the Dashboard

Press **Ctrl + C** in the terminal where it's running.

---

## 📊 System Requirements

✅ Python 3.10+
✅ Streamlit 1.0+
✅ Models loaded from `models/` folder
✅ Data from `data/processed/` folder

---

## 🆘 Troubleshooting

| Issue | Solution |
|-------|----------|
| Port already in use | Run launcher script (kills old processes) |
| Models not found | Check `models/` folder exists |
| Data file error | Verify `data/processed/india_flights_processed.csv` |
| Slow loading | Clear browser cache (Ctrl+Shift+Del) |
| Blank page | Close and reopen http://localhost:8501 |

---

**Last Updated:** April 8, 2026
**Status:** Production Ready ✅
