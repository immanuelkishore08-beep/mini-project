# 🚀 Quick Dashboard Testing Guide

## Easy Ways to Check Dashboard After Changes

### **Option 1: VS Code Tasks (Easiest)** ⭐

Press `Ctrl+Shift+B` or go to **Terminal → Run Task**:

1. **✅ Check Syntax Only** - Fast validation (2 seconds)
   - Just checks for Python errors
   - Use this while editing

2. **🚀 Check Syntax + Start Dashboard** - Verify + run
   - Checks syntax then starts dashboard on port 8504
   - Browser opens automatically after 10 seconds
   - **Recommended for quick tests**

3. **🔄 Kill & Restart Dashboard** - Force fresh start
   - Kills any stuck processes first
   - Then checks syntax and starts fresh
   - Use if dashboard seems stuck or not updating

### **Option 2: PowerShell Script**

```powershell
# From workspace root, run:
.\quick_test.ps1
```

This will:
- ✅ Check syntax
- 🧹 Clean up old processes
- 🚀 Start dashboard on port 8504

### **Option 3: Quick Terminal Commands**

```powershell
# Just check syntax (instant):
python -m py_compile "src/dashboard.py"

# Check syntax + run dashboard:
python -m py_compile "src/dashboard.py"; streamlit run src/dashboard.py --server.port 8504
```

### **Option 4: Browser Refresh Workflow**

If dashboard is already running:

1. Make code changes
2. Press `Ctrl+S` to save
3. Go to http://localhost:8504
4. Press `F5` (refresh browser)
5. Dashboard auto-updates

---

## 📋 Workflow for Development

### After Editing Code:

\```
1. Save file (Ctrl+S)
   ↓
2. Press Ctrl+Shift+B → Select "✅ Check Syntax Only" 
   (Takes 2 seconds, catches errors immediately)
   ↓
3. If syntax OK, refresh browser or run dashboard task
   ↓
4. Test the changes in browser
\```

### Dashboard URLs:

- **Local:** http://localhost:8504
- **Network:** http://172.20.10.4:8504

---

## 🔧 Available Tests

| Task | Speed | Purpose |
|------|-------|---------|
| Check Syntax Only | ⚡ 2s | Find errors fast |
| Check Syntax + Start | ⚡ 10s | Quick full test |
| Kill & Restart | ⏱️ 5s + load | Force fresh start |
| Run Dashboard | ⏱️ 10s+ | Standard run |

---

## 💡 Pro Tips

- **While coding**: Use "Check Syntax Only" every few changes (gives instant feedback)
- **After big changes**: Use "Kill & Restart Dashboard" (ensures clean state)
- **Fastest feedback loop**: Keep browser open, make change → save → refresh page
- **Port 8504**: Used instead of 8502 to avoid conflicts

---

## ❌ If Dashboard Doesn't Work

1. Run "Check Syntax Only" - fixes most errors
2. Run "Kill & Restart Dashboard" - fixes stuck processes
3. Check browser console (F12) for errors
4. Look at terminal output for detailed error messages

**All three together usually solves 99% of issues!**
