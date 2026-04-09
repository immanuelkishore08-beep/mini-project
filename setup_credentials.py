#!/usr/bin/env python3
"""
Setup Real SMS/Email Credentials
Run this script and follow the prompts to add your API credentials
"""

import os
import sys
import subprocess
import platform

def set_windows_env_var(var_name, var_value):
    """Set Windows environment variable permanently"""
    try:
        cmd = f'[System.Environment]::SetEnvironmentVariable(\'{var_name}\', \'{var_value}\', \'User\')'
        subprocess.run(
            ['powershell', '-Command', cmd],
            check=True,
            capture_output=True
        )
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error setting {var_name}: {e}")
        return False

def set_linux_env_var(var_name, var_value):
    """Set Linux environment variable in .bashrc and .zshrc"""
    home = os.path.expanduser("~")
    export_line = f'export {var_name}="{var_value}"\n'
    
    for rc_file in [f'{home}/.bashrc', f'{home}/.zshrc']:
        if os.path.exists(rc_file):
            with open(rc_file, 'a') as f:
                f.write(export_line)
    
    os.environ[var_name] = var_value
    return True

def setup_twilio():
    """Setup Twilio SMS credentials"""
    print("\n" + "="*60)
    print("📱 TWILIO SMS SETUP")
    print("="*60)
    print("\n1. Go to: https://www.twilio.com/try-twilio")
    print("2. Sign up and get these 3 things:")
    print("   - Account SID (from Dashboard)")
    print("   - Auth Token (from Dashboard, click eye icon)")
    print("   - Phone Number (get a free number)")
    print("\n")
    
    account_sid = input("📝 Paste your Twilio Account SID: ").strip()
    if not account_sid:
        print("⚠️  Skipping Twilio setup")
        return False
    
    auth_token = input("📝 Paste your Twilio Auth Token: ").strip()
    if not auth_token:
        print("⚠️  Skipping Twilio setup")
        return False
    
    phone_number = input("📝 Paste your Twilio Phone Number (with +1): ").strip()
    if not phone_number:
        print("⚠️  Skipping Twilio setup")
        return False
    
    # Set environment variables
    system = platform.system()
    success = True
    
    if system == "Windows":
        print("\n⏳ Setting Windows environment variables...")
        success &= set_windows_env_var('TWILIO_ACCOUNT_SID', account_sid)
        success &= set_windows_env_var('TWILIO_AUTH_TOKEN', auth_token)
        success &= set_windows_env_var('TWILIO_PHONE_NUMBER', phone_number)
    else:
        print("\n⏳ Setting Linux/Mac environment variables...")
        set_linux_env_var('TWILIO_ACCOUNT_SID', account_sid)
        set_linux_env_var('TWILIO_AUTH_TOKEN', auth_token)
        set_linux_env_var('TWILIO_PHONE_NUMBER', phone_number)
    
    if success:
        print("✅ Twilio credentials saved!")
        return True
    else:
        print("❌ Error saving Twilio credentials")
        return False

def setup_sendgrid():
    """Setup SendGrid Email credentials"""
    print("\n" + "="*60)
    print("📧 SENDGRID EMAIL SETUP")
    print("="*60)
    print("\n1. Go to: https://sendgrid.com/")
    print("2. Sign up and follow these steps:")
    print("   - Click 'Settings' → 'API Keys'")
    print("   - Click 'Create API Key'")
    print("   - Name it 'Dashboard-Email'")
    print("   - Copy the API key shown")
    print("\n")
    
    api_key = input("📝 Paste your SendGrid API Key: ").strip()
    if not api_key:
        print("⚠️  Skipping SendGrid setup")
        return False
    
    # Set environment variable
    system = platform.system()
    success = True
    
    if system == "Windows":
        print("\n⏳ Setting Windows environment variable...")
        success = set_windows_env_var('SENDGRID_API_KEY', api_key)
    else:
        print("\n⏳ Setting Linux/Mac environment variable...")
        set_linux_env_var('SENDGRID_API_KEY', api_key)
    
    if success:
        print("✅ SendGrid credentials saved!")
        return True
    else:
        print("❌ Error saving SendGrid credentials")
        return False

def install_packages():
    """Install required SMS/Email packages"""
    print("\n" + "="*60)
    print("📦 INSTALLING PACKAGES")
    print("="*60)
    
    try:
        print("\n⏳ Installing twilio...")
        subprocess.run([sys.executable, '-m', 'pip', 'install', 'twilio'], 
                      check=True, capture_output=True)
        print("✅ twilio installed")
        
        print("⏳ Installing sendgrid...")
        subprocess.run([sys.executable, '-m', 'pip', 'install', 'sendgrid'], 
                      check=True, capture_output=True)
        print("✅ sendgrid installed")
        
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error installing packages: {e}")
        return False

def test_credentials():
    """Test if credentials are set"""
    print("\n" + "="*60)
    print("🧪 TESTING CREDENTIALS")
    print("="*60)
    
    twilio_sid = os.getenv('TWILIO_ACCOUNT_SID')
    twilio_token = os.getenv('TWILIO_AUTH_TOKEN')
    twilio_phone = os.getenv('TWILIO_PHONE_NUMBER')
    sendgrid_key = os.getenv('SENDGRID_API_KEY')
    
    print("\n📱 Twilio SMS:")
    if twilio_sid:
        print(f"  ✅ Account SID: {twilio_sid[:10]}...{twilio_sid[-5:]}")
    else:
        print("  ❌ Account SID not found")
    
    if twilio_token:
        print(f"  ✅ Auth Token: {twilio_token[:10]}...{twilio_token[-5:]}")
    else:
        print("  ❌ Auth Token not found")
    
    if twilio_phone:
        print(f"  ✅ Phone Number: {twilio_phone}")
    else:
        print("  ❌ Phone Number not found")
    
    print("\n📧 SendGrid Email:")
    if sendgrid_key:
        print(f"  ✅ API Key: {sendgrid_key[:10]}...{sendgrid_key[-5:]}")
    else:
        print("  ❌ API Key not found")
    
    has_sms = twilio_sid and twilio_token and twilio_phone
    has_email = sendgrid_key
    
    if has_sms or has_email:
        print("\n✅ Some credentials configured!")
        return True
    else:
        print("\n❌ No credentials found")
        return False

def main():
    print("\n" + "="*60)
    print("✈️  SETUP REAL SMS/EMAIL FOR DASHBOARD")
    print("="*60)
    
    print("\n1️⃣  Getting Twilio SMS credentials...")
    twilio_ok = setup_twilio()
    
    print("\n2️⃣  Getting SendGrid email credentials...")
    sendgrid_ok = setup_sendgrid()
    
    if twilio_ok or sendgrid_ok:
        print("\n3️⃣  Installing packages...")
        install_packages()
        
        print("\n4️⃣  Verifying setup...")
        test_credentials()
        
        print("\n" + "="*60)
        print("✅ SETUP COMPLETE!")
        print("="*60)
        print("\n📌 NEXT STEPS:")
        print("   1. Close all PowerShell windows")
        print("   2. Open NEW PowerShell window")
        print("   3. Run: ./run_dashboard.ps1")
        print("   4. Go to 📧 Notifications page")
        print("   5. Test SMS/Email sending")
        print("\n")
        return 0
    else:
        print("\n❌ No credentials configured")
        return 1

if __name__ == "__main__":
    sys.exit(main())
