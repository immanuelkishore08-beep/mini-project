# 📧 UPDATED EMAIL SYSTEM - TEST GUIDE

## ✅ What's New

Your email system has been completely enhanced with:

1. **QR Codes** - Each passenger receives a unique QR code for airport command center access
2. **Detailed Passenger Info** - Name, age, phone, email, ticket number now included in emails
3. **Flight Details** - Airline, route, and delay information clearly displayed 
4. **Better Primary Email Handling** - Improved diagnostics to identify why primary email might not be delivered
5. **Different Email Templates** - PRIMARY (red, direct impact) vs CASCADE (orange, network impact)

## 🚀 How to Test

### Step 1: Navigate to Predictions Page
1. Click **"🎯 Delay Prediction"** in the sidebar
2. Select a flight route (any route works)
3. Enter passenger details for the PRIMARY passenger
4. Click **"🔍 Analyze & Find Similar Passengers"** button
5. Wait for prediction to complete

### Step 2: Cascade Analysis Page
1. Click **"📊 Cascade Analysis"** in the sidebar
2. Review the cascade routes displayed
3. This identifies which flights will be affected by network disruptions

### Step 3: Passenger Impact Page
1. Click **"👥 Passenger Impact"** in the sidebar
2. You'll see the PRIMARY PASSENGER section (already filled from Step 1)
3. Scroll down to CASCADE PASSENGER section
4. **Enter details for 5 cascade passengers:**
   - Name, Email, Age, Phone, Cabin Class, Gender for each
5. Click **"✅ Analyze All 6 Passengers"** button

### Step 4: Send Notifications Email Page (NEW!)
1. Click **"📧 Passenger Communication Center"** in the sidebar
2. You'll see all 6 passengers loaded automatically (1 Primary + 5 Cascade)
3. Review the **"📊 Review Passengers Before Sending"** section
4. Click **"View Email Template"** to see the new email format with:
   - ✨ [NEW] Detailed passenger information
   - ✨ [NEW] Complete flight details
   - ✨ [NEW] QR code for airport access
5. Click **"📧 Send to All 6 Passengers"** button
6. Monitor the batch send progress

## ✨ What to Expect

### Email Subjects
- **PRIMARY**: "⚠️ URGENT: Your [Airline] Flight [Route] is DELAYED - [Minutes] minutes"
- **CASCADE**: "⚠️ Network Alert: Your [Airline] Flight [Route] May Be Delayed - Cascade Effect"

### Email Contents

**Passenger Information Section (NEW):**
```
👤 Passenger Information
Name: [Passenger Name]
Age: [Age] years
Phone: [Phone Number]
Email: [Email Address]
Ticket Number: [TKxxxxx]
```

**Flight Details Section (NEW):**
```
✈️ Flight Details
Airline: [Airline Name]
Route: [Origin] → [Destination]
Expected Delay: [X] minutes
```

**Command Center Access (NEW):**
```
📱 Command Center Access
Scan this QR code to access airport command center for:
🍽️ Food | 🚻 Restroom | 🏨 Hotel | 💺 Alternatives

[QR CODE IMAGE EMBEDDED]
```

### Success Indicators ✅

You'll see:
1. **Email Preview** showing all new fields
2. **Batch Sending Status** with concurrent thread info
3. **Success List** showing which passengers received emails
4. **Failure List** (if any) with specific failure reasons
5. **Message Log** showing all notifications sent

## 🐛 Troubleshooting Primary Email Issues

If the primary email still doesn't arrive:

### 1. Check Dashboard Console
The dashboard console shows detailed error messages:
- `✅ SMTP Email sent successfully to [email]` → Email was sent
- `❌ SMTP Server rejected recipient [email]` → Email address problem
- `❌ SMTP Authentication Error` → Credentials problem
- `❌ Invalid email address` → Email format problem

### 2. Verify Primary Email Address
- Make sure the email has NO typos
- Should not have spaces (the system normalizes to lowercase)
- Must be a valid email format

### 3. Check Your Email Inbox
- Check MAIN INBOX first
- Check SPAM/JUNK folder
- Check email forwarding settings
- Check if email filters are blocking it

### 4. Test with a Different Email
- Try testing with a Gmail account you have access to
- Or ask a colleague to provide their email for testing
- This helps identify if it's email-provider-specific

### 5. Check SMTP Configuration
Verify your .env file has:
```
SMTP_USER=your_gmail@gmail.com
SMTP_PASSWORD=your_app_password
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USE_TLS=true
```

## 📊 Testing Checklist

- [ ] All 6 passengers load correctly (1 Primary + 5 Cascade)
- [ ] Email preview shows new passenger details
- [ ] Email preview shows embedded QR code
- [ ] Primary passenger details visible in email
- [ ] Cascade passenger details visible in email
- [ ] Flight details section shows all required information
- [ ] Command Center Access section shows QR code
- [ ] Batch sending completes without errors
- [ ] See "✅ Successfully sent to 6 passengers" message
- [ ] Primary email appears in inbox
- [ ] Cascade emails appear in inbox

## 🎯 Expected Flow

```
Predictions Page
    ↓ (Fill primary passenger)
Cascade Analysis Page  
    ↓ (Analyze network impact)
Passenger Impact Page
    ↓ (Fill 6 passengers total)
Notification Center Page
    ↓ (Review emails with QR codes + details)
Send Emails
    ↓
✅ All 6 emails sent successfully!
   (Including primary with QR code and all details)
```

## 🆘 If Primary Email Still Not Received

1. Check the console output in the terminal for specific error
2. Add the primary email to a test cascade slot to verify it works
3. Try resending just the primary email
4. Check if email provider has any blocks or limits

The enhanced error logging will help identify the exact issue!

## 📝 Notes

- All 6 emails are sent concurrently (5 worker threads)
- Expected send time: 15-30 seconds
- Each email has a unique QR code
- QR codes encode: Ticket#, Passenger Name, ID
- Primary emails are RED (urgent)
- Cascade emails are ORANGE (alert)

---

**Ready to test? Start with the Predictions page and follow the flow above!** 🚀
