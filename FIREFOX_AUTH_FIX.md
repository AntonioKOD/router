# Firefox Keeps Asking for Proxy Credentials - Fix Guide

## Problem

Firefox keeps prompting for username and password even after entering them correctly.

## Common Causes

1. **Firefox password manager not saving proxy credentials**
2. **Username format with commas causing issues**
3. **Credentials being cleared/corrupted**
4. **Firefox not recognizing the proxy authentication realm**

## Solutions (Try in Order)

### Solution 1: Clear and Re-enter Credentials

1. **Clear saved proxy credentials:**
   - Firefox → Settings (Preferences) → Privacy & Security
   - Scroll to "Logins and Passwords"
   - Click "Saved Logins..."
   - Search for your proxy server (e.g., `portal.anyip.io`)
   - Delete any entries found
   - Close the window

2. **Clear Firefox cache:**
   - Firefox → Settings → Privacy & Security
   - Click "Clear Data..."
   - Check "Cookies and Site Data" and "Cached Web Content"
   - Click "Clear"

3. **Restart Firefox completely:**
   - Quit Firefox (not just close window)
   - Reopen Firefox

4. **Visit a website** (e.g., `https://ipinfo.io/json`)
   - When authentication popup appears:
   - **Username:** Paste the FULL username (with all commas)
   - **Password:** Paste the password
   - ✅ **IMPORTANT:** Check "Remember password" checkbox
   - Click OK

5. **If it asks again immediately:**
   - The credentials might be wrong
   - Double-check username and password from router output
   - Make sure no extra spaces before/after

### Solution 2: Use Firefox Password Manager Directly

1. **Open Firefox Password Manager:**
   - Type in address bar: `about:logins`
   - Or: Firefox → Settings → Privacy & Security → Saved Logins

2. **Manually add proxy credentials:**
   - Click "Add Login" or "+" button
   - **Site:** `http://portal.anyip.io:1080` (or your proxy server)
   - **Username:** Your full username with commas
   - **Password:** Your password
   - Click "Save"

3. **Restart Firefox**

### Solution 3: Edit Firefox user.js File

1. **Find Firefox profile:**
   - **Windows:** `%APPDATA%\Mozilla\Firefox\Profiles\`
   - **macOS:** `~/Library/Application Support/Firefox/Profiles/`
   - **Linux:** `~/.mozilla/firefox/`

2. **Open profile folder** (usually ends with `.default-release`)

3. **Edit `user.js` file** (create if doesn't exist):

```javascript
// Force Firefox to remember proxy credentials
user_pref("signon.rememberSignons", true);
user_pref("signon.autologin.proxy", true);
user_pref("signon.storeWhenAutocompleteOff", true);

// Proxy settings (HTTP/HTTPS)
user_pref("network.proxy.type", 1);
user_pref("network.proxy.http", "portal.anyip.io");
user_pref("network.proxy.http_port", 1080);
user_pref("network.proxy.ssl", "portal.anyip.io");
user_pref("network.proxy.ssl_port", 1080);
user_pref("network.proxy.share_proxy_settings", true);
user_pref("network.proxy.username", "YOUR_FULL_USERNAME_HERE");

// OR for SOCKS5 proxy (use this instead of HTTP/HTTPS settings above):
// user_pref("network.proxy.type", 1);
// user_pref("network.proxy.socks", "portal.anyip.io");
// user_pref("network.proxy.socks_port", 1080);
// user_pref("network.proxy.socks_version", 5);
// user_pref("network.proxy.share_proxy_settings", true);
// user_pref("network.proxy.username", "YOUR_FULL_USERNAME_HERE");
```

4. **Replace `YOUR_FULL_USERNAME_HERE`** with your actual username (the long one with commas)

5. **Restart Firefox**

### Solution 4: Use about:config Settings

1. **Open Firefox config:**
   - Type in address bar: `about:config`
   - Click "Accept the Risk and Continue"

2. **Search and set these preferences:**

   - `signon.rememberSignons` → Set to `true`
   - `signon.autologin.proxy` → Set to `true`
   - `signon.storeWhenAutocompleteOff` → Set to `true`
   - `network.proxy.username` → Set to your full username

3. **Restart Firefox**

### Solution 5: Check Username Format

The username might have special characters that Firefox doesn't handle well. Try:

1. **Get fresh credentials from router:**
   ```bash
   python3 router.py target <IP> --keep-alive
   ```

2. **Copy the username EXACTLY** (including all commas, no spaces)

3. **Common mistakes:**
   - ❌ Adding spaces: `user_70b29b, country_US` (wrong)
   - ✅ No spaces: `user_70b29b,country_US` (correct)
   - ❌ Missing parts of the username
   - ✅ Full username with all parts

### Solution 6: Use a Different Authentication Method

If Firefox still won't save credentials, try using a proxy extension:

1. **Install FoxyProxy or Proxy SwitchyOmega:**
   - Firefox → Add-ons → Search for "FoxyProxy" or "Proxy SwitchyOmega"
   - Install the extension

2. **Configure the extension:**
   - Open extension settings
   - Add new proxy:
     - **Host:** `portal.anyip.io`
     - **Port:** `1080`
     - **Username:** Your full username
     - **Password:** Your password
   - Save and activate

3. **Disable Firefox's built-in proxy:**
   - Firefox → Settings → Network Settings
   - Select "No proxy"

## Verification Steps

After trying a solution:

1. **Test connection:**
   - Visit: `https://ipinfo.io/json`
   - Check if it loads without authentication prompt

2. **Check if credentials are saved:**
   - Go to: `about:logins`
   - Search for your proxy server
   - Should see an entry with your username

3. **Test multiple sites:**
   - Visit 3-4 different websites
   - Should NOT prompt for credentials again

## Still Not Working?

### Check These:

1. **Verify credentials are correct:**
   ```bash
   # On router machine
   python3 router.py status
   ```
   Make sure username and password match exactly

2. **Test proxy manually:**
   ```bash
   # On router machine
   curl --proxy "http://USERNAME:PASSWORD@portal.anyip.io:1080" https://ipinfo.io/json
   ```
   Replace USERNAME and PASSWORD with actual values
   - If this works, the credentials are correct
   - If this fails, credentials might be wrong

3. **Check Firefox version:**
   - Old Firefox versions might have bugs
   - Update to latest Firefox version

4. **Try Firefox in safe mode:**
   - Hold Shift while opening Firefox
   - Or: `firefox -safe-mode`
   - This disables extensions that might interfere

5. **Create new Firefox profile:**
   - Close Firefox
   - Run: `firefox -ProfileManager`
   - Create new profile
   - Configure proxy in new profile
   - Test if credentials save

## Alternative: Use Proxy Extension

If Firefox's built-in proxy keeps having issues, use an extension:

**FoxyProxy:**
- More reliable credential storage
- Better proxy management
- Can save multiple proxy configurations

**Proxy SwitchyOmega:**
- Similar to FoxyProxy
- Good for multiple proxy setups

## Quick Checklist

- [ ] Cleared saved logins
- [ ] Cleared Firefox cache
- [ ] Restarted Firefox completely
- [ ] Checked "Remember password" when entering credentials
- [ ] Verified username has no extra spaces
- [ ] Verified password is correct
- [ ] Checked `about:config` settings
- [ ] Updated Firefox to latest version
- [ ] Tried Firefox safe mode
- [ ] Tested credentials manually with curl

## Contact

If none of these solutions work:
1. Check router logs: `.router/router.log`
2. Verify AnyIP.io account is active
3. Try a different browser (Chrome) to isolate if it's Firefox-specific

