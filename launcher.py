#!/usr/bin/env python
"""
🎯 Deep Learning Dashboard Launcher
Launches the Streamlit dashboard as a standalone app without terminal windows.
"""

import sys
import os
import subprocess
import time
import socket
import webbrowser
from pathlib import Path

# Colors for console output (Windows 10+)
class Colors:
    GREEN = '\033[92m'
    BLUE = '\033[94m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

def is_port_available(port):
    """Check if port is available"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind(('localhost', port))
            return True
        except OSError:
            return False

def kill_streamlit_process():
    """Kill existing Streamlit process on port 8501"""
    try:
        import subprocess
        subprocess.run(
            ["powershell", "-Command", 
             "Stop-Process -Name 'streamlit' -Force -ErrorAction SilentlyContinue"],
            capture_output=True,
            timeout=5
        )
        time.sleep(0.7)
    except:
        pass

def launch_dashboard():
    """Launch the Streamlit dashboard"""
    
    # Get project root
    project_root = Path(__file__).parent.absolute()
    os.chdir(project_root)
    
    # Paths
    venv_python = project_root / '.venv' / 'Scripts' / 'python.exe'
    
    # Check Python exists
    if not venv_python.exists():
        print(f"{Colors.RED}❌ Python environment not found: {venv_python}{Colors.RESET}")
        print(f"{Colors.YELLOW}Please ensure .venv is activated.{Colors.RESET}")
        input("Press Enter to exit...")
        return False
    
    port = 8501
    
    # Kill existing process
    print(f"{Colors.BLUE}🔄 Checking for existing Streamlit processes...{Colors.RESET}")
    kill_streamlit_process()
    
    # Verify port is free
    if not is_port_available(port):
        print(f"{Colors.YELLOW}⚠️  Port {port} is in use, waiting...{Colors.RESET}")
        time.sleep(2)
        kill_streamlit_process()
    
    # Launch Streamlit
    print(f"{Colors.BLUE}🚀 Launching Dashboard...{Colors.RESET}")
    
    try:
        # Start Streamlit in a hidden window (no terminal)
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = subprocess.SW_HIDE  # Hide the window
        
        process = subprocess.Popen(
            [
                str(venv_python),
                '-m', 'streamlit', 'run',
                'src/dashboard.py',
                '--server.headless', 'true',
                '--server.port', str(port)
            ],
            cwd=str(project_root),
            startupinfo=startupinfo,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        
        print(f"{Colors.GREEN}✅ Dashboard started (PID: {process.pid}){Colors.RESET}")
        
        # Wait for Streamlit to start
        print(f"{Colors.BLUE}⏳ Waiting for dashboard to be ready...{Colors.RESET}")
        time.sleep(3)
        
        # Open in browser
        dashboard_url = f'http://localhost:{port}'
        print(f"{Colors.BLUE}🌐 Opening browser at {dashboard_url}...{Colors.RESET}")
        
        try:
            webbrowser.open(dashboard_url)
            print(f"{Colors.GREEN}✅ Browser opened!{Colors.RESET}")
        except:
            print(f"{Colors.YELLOW}⚠️  Could not open browser. Visit: {dashboard_url}{Colors.RESET}")
        
        print(f"\n{Colors.BOLD}{Colors.GREEN}🎯 Dashboard is running!{Colors.RESET}")
        print(f"{Colors.BLUE}📍 URL: {dashboard_url}{Colors.RESET}")
        print(f"{Colors.YELLOW}💡 To stop: Close this window or press Ctrl+C{Colors.RESET}\n")
        
        # Keep process alive
        while True:
            if process.poll() is not None:
                print(f"{Colors.YELLOW}Dashboard process ended.{Colors.RESET}")
                break
            time.sleep(1)
            
    except Exception as e:
        print(f"{Colors.RED}❌ Error launching dashboard: {e}{Colors.RESET}")
        input("Press Enter to exit...")
        return False
    
    return True

if __name__ == '__main__':
    try:
        success = launch_dashboard()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Dashboard stopped by user.{Colors.RESET}")
        sys.exit(0)
    except Exception as e:
        print(f"{Colors.RED}Fatal error: {e}{Colors.RESET}")
        sys.exit(1)
