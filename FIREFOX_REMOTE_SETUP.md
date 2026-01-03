# Firefox Setup on Another Machine - Step by Step

This guide shows you how to configure Firefox on a **different machine** to use the proxy from your router.

## Overview

You have two machines:
- **Machine A (Router)**: Running the router that manages the proxy
- **Machine B (Firefox)**: Where you want to use Firefox with the proxy

## Step 1: Get Connection Details from Router Machine

On **Machine A** (where router is running):

### Option A: Run the router command
```bash
python3 router.py target <IP_ADDRESS> --keep-alive
```

**Example:**
```bash
python3 router.py target 174.203.34.211 --keep-alive
```

### Option B: Check current status
```bash
python3 router.py status
```

### What to Copy

You'll see output like this:

```
======================================================================
📋 FIREFOX CONNECTION INFO - COPY THESE VALUES
======================================================================

🔗 Connection String (Full URL):
   http://user_70b29b,country_US,region_louisiana,city_neworleans,session_abc123:password@portal.anyip.io:1080

👤 Username (Full Connection String):
   user_70b29b,country_US,region_louisiana,city_neworleans,session_abc123

🔑 Password:
   your_actual_password

🌐 Proxy Server:
   portal.anyip.io:1080

📝 Session ID:
   session_us_louisiana_neworleans_abc123

======================================================================
```

**Copy these 3 values:**
1. **Proxy Server** (e.g., `portal.anyip.io`)
2. **Port** (usually `1080`)
3. **Username** (the full connection string)
4. **Password** (your AnyIP.io password)

---

## Step 2: Configure Firefox on the Other Machine

On **Machine B** (where Firefox is installed):

### Method 1: Manual Configuration (Recommended)

1. **Open Firefox**

2. **Open Settings:**
   - Click the menu (☰) in top right
   - Select **Settings** (or **Preferences** on Mac)

3. **Go to Network Settings:**
   - Scroll down to **Network Settings** section
   - Click **Settings...** button

4. **Configure Manual Proxy:**
   - Select **"Manual proxy configuration"**
   - Check **"Use this proxy server for all protocols"**

5. **Enter Proxy Details:**
   - **HTTP Proxy:** `portal.anyip.io` (or whatever server was shown)
   - **Port:** `1080` (or the port shown)
   - ✅ Check **"Use this proxy server for all protocols"**
   - **No proxy for:** `localhost, 127.0.0.1, *.local`

6. **Click OK** to save

7. **Firefox will prompt for authentication:**
   - A popup will appear asking for username and password
   - **Username:** Paste the **full username** from Machine A
     - Example: `user_70b29b,country_US,region_louisiana,city_neworleans,session_abc123`
   - **Password:** Paste the **password** from Machine A
   - ✅ Check **"Remember password"**
   - Click **OK**

8. **Test the connection:**
   - Go to: `https://ipinfo.io/json`
   - Check if the IP and location match your target

---

### Method 2: Using Firefox Profile (Advanced)

If you want to automate this, you can edit Firefox's `user.js` file:

1. **Find Firefox Profile:**
   - **Windows:** `%APPDATA%\Mozilla\Firefox\Profiles\`
   - **macOS:** `~/Library/Application Support/Firefox/Profiles/`
   - **Linux:** `~/.mozilla/firefox/`

2. **Open the profile folder** (usually ends with `.default-release`)

3. **Create or edit `user.js` file:**

```javascript
// Proxy configuration
user_pref("network.proxy.type", 1);  // 1 = manual proxy
user_pref("network.proxy.http", "portal.anyip.io");
user_pref("network.proxy.http_port", 1080);
user_pref("network.proxy.ssl", "portal.anyip.io");
user_pref("network.proxy.ssl_port", 1080);
user_pref("network.proxy.share_proxy_settings", true);
user_pref("network.proxy.no_proxies_on", "localhost, 127.0.0.1, *.local");
```

4. **Restart Firefox**

5. **Enter credentials when prompted** (same as Method 1, step 7)

---

## Step 3: Verify It's Working

1. **Check your IP:**
   - Go to: `https://ipinfo.io/json`
   - The IP should match the proxy location

2. **Check location:**
   - The location should match your target IP's location

3. **Test a few websites:**
   - Make sure browsing works normally

---

## Important Notes

### When Proxy Changes

If you target a **new IP** on Machine A:
- The **username** will change (it includes session info)
- The **password** stays the same
- You may need to **update Firefox credentials**:
  1. Firefox → Settings → Privacy & Security → Saved Logins
  2. Find the proxy entry
  3. Edit and update the username
  4. Or delete and re-enter when Firefox prompts

### Keeping Session Active

- The router on Machine A must stay running
- Use `--keep-alive` flag to maintain the session
- If router stops, Firefox will lose connection

### Multiple Machines

You can configure **multiple Firefox instances** (on different machines) to use the same proxy:
- All use the same **proxy server** and **port**
- All use the same **username** (connection string)
- All use the same **password**

---

## Troubleshooting

### Firefox Can't Connect

1. **Check proxy server is correct:**
   - Verify on Machine A: `python3 router.py status`
   - Make sure proxy server matches

2. **Check credentials:**
   - Username must be the **full connection string**
   - Password must match your AnyIP.io password
   - No extra spaces or quotes

3. **Test connection from Machine B:**
   ```bash
   # Test if you can reach the proxy server
   ping portal.anyip.io
   
   # Test if port is open
   telnet portal.anyip.io 1080
   # Or on Mac/Linux:
   nc -zv portal.anyip.io 1080
   ```

4. **Clear Firefox proxy cache:**
   - Firefox → Settings → Privacy & Security
   - Clear cookies and cache
   - Restart Firefox

### Authentication Keeps Failing / Keeps Asking for Credentials

**This is a common Firefox issue. Try these solutions in order:**

1. **Clear and Re-enter Credentials:**
   - Firefox → Settings → Privacy & Security → Saved Logins
   - Search for your proxy server (e.g., `portal.anyip.io`)
   - Delete any entries found
   - Clear Firefox cache (Settings → Privacy & Security → Clear Data)
   - **Completely quit Firefox** (not just close window)
   - Reopen Firefox
   - Visit a website (e.g., `https://ipinfo.io/json`)
   - When popup appears:
     - Paste username (full connection string)
     - Paste password
     - ✅ **IMPORTANT:** Check "Remember password"
     - Click OK

2. **If it still asks:**
   - Get fresh credentials from Machine A:
     ```bash
     python3 router.py target <IP> --keep-alive
     ```
   - Double-check username has NO spaces
   - Make sure password is correct

3. **Use Firefox Password Manager:**
   - Type in address bar: `about:logins`
   - Click "Add Login" or "+"
   - **Site:** `http://portal.anyip.io:1080`
   - **Username:** Your full username
   - **Password:** Your password
   - Click "Save"
   - Restart Firefox

4. **Edit Firefox Config (Advanced):**
   - Type in address bar: `about:config`
   - Search for: `signon.autologin.proxy`
   - Set to `true`
   - Search for: `signon.rememberSignons`
   - Set to `true`
   - Restart Firefox

5. **See detailed guide:** Check `FIREFOX_AUTH_FIX.md` for more solutions

### Connection Works But IP Doesn't Match

1. **Check if router session is active:**
   ```bash
   # On Machine A
   python3 router.py status
   ```

2. **Verify proxy is working:**
   ```bash
   # On Machine A
   python3 router.py test
   ```

3. **Reconnect if needed:**
   ```bash
   # On Machine A
   python3 router.py disconnect
   python3 router.py target <IP> --keep-alive
   ```
   Then update Firefox credentials with new username

---

## Quick Reference

### On Machine A (Router):
```bash
# Get connection info
python3 router.py target <IP> --keep-alive

# Check status
python3 router.py status

# Test connection
python3 router.py test
```

### On Machine B (Firefox):
1. Firefox → Settings → Network Settings → Settings
2. Manual proxy: `portal.anyip.io:1080`
3. Enter username (full connection string) and password when prompted
4. Test: `https://ipinfo.io/json`

---

## Example Workflow

**Machine A:**
```bash
$ python3 router.py target 174.203.34.211 --keep-alive

# Output shows:
# Proxy Server: portal.anyip.io:1080
# Username: user_70b29b,country_US,region_louisiana,city_neworleans,session_abc123
# Password: mypassword123
```

**Machine B:**
1. Open Firefox
2. Settings → Network Settings → Settings
3. Manual proxy: `portal.anyip.io` port `1080`
4. When prompted:
   - Username: `user_70b29b,country_US,region_louisiana,city_neworleans,session_abc123`
   - Password: `mypassword123`
5. Test: Visit `https://ipinfo.io/json`

Done! 🎉

