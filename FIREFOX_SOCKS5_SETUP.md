# Manual Firefox SOCKS5 Proxy Configuration Guide

This guide shows you how to manually configure Firefox to use a SOCKS5 proxy with authentication.

## Step 1: Get Your Proxy Information

First, get your proxy connection details from the router:

```bash
# Run the router to get connection info
python3 router.py target <IP>

# Or check current session
python3 router.py status
```

You'll need:
- **Proxy Server:** (e.g., `portal.anyip.io` or `portal-na.anyip.io`)
- **Port:** (usually `1080`)
- **Username:** (full connection string with session, e.g., `user_70b29b,country_US,session_abc123`)
- **Password:** (your AnyIP.io password)

The router will display this information when you connect. Look for the "FIREFOX CONNECTION INFO" section.

## Step 2: Configure Firefox via GUI (Easiest Method)

### Method A: Firefox Settings UI

1. **Open Firefox Settings:**
   - Click the menu (☰) → **Settings** (or **Preferences** on macOS)
   - Or type `about:preferences` in the address bar

2. **Navigate to Network Settings:**
   - Scroll down to **Network Settings**
   - Click **Settings...** button

3. **Configure SOCKS5 Proxy:**
   - Select **"Manual proxy configuration"**
   - In the **SOCKS Host** field, enter your proxy server:
     - Example: `portal.anyip.io`
   - In the **Port** field, enter: `1080`
   - Select **SOCKS v5** from the dropdown
   - ✅ **Important:** Check **"Proxy DNS when using SOCKS v5"**
   - Leave HTTP Proxy, SSL Proxy, and FTP Proxy fields **empty** (SOCKS5 handles all protocols)

4. **Click OK** to save

5. **Authentication:**
   - Firefox will prompt for credentials when you visit a website
   - Enter your **full username** (with all commas, e.g., `user_70b29b,country_US,session_abc123`)
   - Enter your **password**
   - ✅ **Check "Remember password"**
   - Click **OK**

### Method B: Using about:config (Advanced)

1. **Open about:config:**
   - Type `about:config` in the address bar
   - Click **"Accept the Risk and Continue"**

2. **Set proxy type:**
   - Search for: `network.proxy.type`
   - Double-click and set value to: `1` (Manual proxy)

3. **Configure SOCKS5:**
   - Search for: `network.proxy.socks`
   - Double-click and enter your proxy server: `portal.anyip.io`
   
   - Search for: `network.proxy.socks_port`
   - Double-click and enter: `1080`
   
   - Search for: `network.proxy.socks_version`
   - Double-click and set to: `5`

4. **Enable DNS over SOCKS5:**
   - Search for: `network.proxy.socks_remote_dns`
   - Double-click and set to: `true`

5. **Disable HTTP/HTTPS proxies (since we're using SOCKS5):**
   - Search for: `network.proxy.http`
   - Double-click and clear the value (set to empty)
   
   - Search for: `network.proxy.http_port`
   - Double-click and set to: `0`
   
   - Search for: `network.proxy.ssl`
   - Double-click and clear the value
   
   - Search for: `network.proxy.ssl_port`
   - Double-click and set to: `0`

6. **Set username (optional, helps with auto-fill):**
   - Search for: `network.proxy.username`
   - Double-click and enter your full username

7. **Enable password saving:**
   - Search for: `signon.rememberSignons`
   - Set to: `true`
   
   - Search for: `signon.autologin.proxy`
   - Set to: `true`

8. **Restart Firefox** for changes to take effect

## Step 3: Configure via user.js File (Persistent)

This method creates a permanent configuration file that Firefox will use:

1. **Find your Firefox profile:**
   - **macOS:** `~/Library/Application Support/Firefox/Profiles/`
   - **Windows:** `%APPDATA%\Mozilla\Firefox\Profiles\`
   - **Linux:** `~/.mozilla/firefox/`

2. **Open your profile folder** (usually ends with `.default-release`)

3. **Create or edit `user.js` file** in the profile folder:

```javascript
// SOCKS5 Proxy Configuration
user_pref("network.proxy.type", 1);  // 1 = manual proxy

// SOCKS5 Proxy Settings
user_pref("network.proxy.socks", "portal.anyip.io");
user_pref("network.proxy.socks_port", 1080);
user_pref("network.proxy.socks_version", 5);
user_pref("network.proxy.socks_remote_dns", true);  // Route DNS through SOCKS5

// Disable HTTP/HTTPS proxies (using SOCKS5 for everything)
user_pref("network.proxy.http", "");
user_pref("network.proxy.http_port", 0);
user_pref("network.proxy.ssl", "");
user_pref("network.proxy.ssl_port", 0);

// Use SOCKS5 for all protocols
user_pref("network.proxy.share_proxy_settings", true);

// No proxy exceptions (except localhost)
user_pref("network.proxy.no_proxies_on", "localhost, 127.0.0.1, *.local");

// Store username for auto-fill
user_pref("network.proxy.username", "YOUR_FULL_USERNAME_HERE");

// Enable password saving and auto-login
user_pref("signon.rememberSignons", true);
user_pref("signon.autologin.proxy", true);
user_pref("signon.storeWhenAutocompleteOff", true);
user_pref("signon.autofillForms", true);
user_pref("signon.autofillForms.http", true);

// Additional settings
user_pref("signon.privateBrowsingCapture.enabled", false);
user_pref("network.auth.subresource-http-auth-allow", true);
```

4. **Replace `YOUR_FULL_USERNAME_HERE`** with your actual username (the full connection string with commas)

5. **Save the file** and restart Firefox

## Step 4: Verify Configuration

1. **Test the connection:**
   - Visit: `https://ipinfo.io/json`
   - Check if it shows your proxy IP and location

2. **Check proxy settings:**
   - Go to: `about:preferences#general`
   - Scroll to Network Settings → Settings
   - Verify SOCKS5 is configured correctly

3. **Check if credentials are saved:**
   - Go to: `about:logins`
   - Search for your proxy server
   - Should see saved credentials

## Step 5: Authentication

When Firefox first connects through the proxy:

1. **Authentication dialog appears**
2. **Username field:** Should be pre-filled (if you set `network.proxy.username`)
3. **Password field:** Enter your password
4. **✅ Check "Remember password"**
5. **Click OK**

Firefox will remember the password for future connections.

## Troubleshooting

### Firefox Still Uses Direct Connection

1. **Check proxy is enabled:**
   - Go to `about:config`
   - Verify `network.proxy.type` is set to `1`

2. **Check SOCKS5 settings:**
   - Verify `network.proxy.socks` has your server
   - Verify `network.proxy.socks_port` is `1080`
   - Verify `network.proxy.socks_version` is `5`

3. **Restart Firefox completely** (quit and reopen)

### Authentication Keeps Failing

1. **Verify username format:**
   - Must include all parts: `user_70b29b,country_US,session_abc123`
   - No extra spaces
   - All commas present

2. **Clear saved credentials:**
   - Go to: `about:logins`
   - Delete any entries for your proxy server
   - Re-enter credentials when prompted

3. **Check password:**
   - Get fresh password from router: `python3 router.py status`
   - Make sure no extra spaces or characters

### DNS Resolution Issues

1. **Enable DNS over SOCKS5:**
   - In `about:config`, set `network.proxy.socks_remote_dns` to `true`
   - This routes DNS queries through the proxy

2. **Test DNS:**
   ```bash
   # Should resolve through proxy
   nslookup google.com
   ```

### Connection Timeout

1. **Check proxy server is correct:**
   - Verify server name (e.g., `portal.anyip.io`)
   - Check if you should use regional server (`portal-na.anyip.io`, `portal-eu.anyip.io`, etc.)

2. **Check port:**
   - Default is `1080`
   - Verify in router output

3. **Test proxy manually:**
   ```bash
   # Test SOCKS5 connection
   curl --socks5 portal.anyip.io:1080 --socks5-user "USERNAME:PASSWORD" https://ipinfo.io/json
   ```

## Quick Reference: Settings Summary

| Setting | Value | Description |
|---------|-------|-------------|
| `network.proxy.type` | `1` | Manual proxy configuration |
| `network.proxy.socks` | `portal.anyip.io` | SOCKS5 server hostname |
| `network.proxy.socks_port` | `1080` | SOCKS5 port |
| `network.proxy.socks_version` | `5` | SOCKS version (5) |
| `network.proxy.socks_remote_dns` | `true` | Route DNS through proxy |
| `network.proxy.http` | `""` | Empty (using SOCKS5) |
| `network.proxy.http_port` | `0` | Disabled |
| `network.proxy.ssl` | `""` | Empty (using SOCKS5) |
| `network.proxy.ssl_port` | `0` | Disabled |
| `network.proxy.username` | `your_username` | Full username with session |

## Benefits of SOCKS5

- ✅ **Better Performance** - Lower overhead than HTTP proxy
- ✅ **All Protocols** - Handles HTTP, HTTPS, TCP, UDP
- ✅ **Better Stealth** - Some services prefer SOCKS5
- ✅ **DNS Routing** - Can route DNS queries through proxy

## Switching Back to HTTP Proxy

If you want to switch back to HTTP/HTTPS proxy:

1. In Firefox Settings → Network Settings:
   - Set **HTTP Proxy** and **Port**
   - Set **SSL Proxy** and **Port**
   - Clear **SOCKS Host**

Or in `about:config`:
- Set `network.proxy.type` to `1`
- Set `network.proxy.http` to your server
- Set `network.proxy.http_port` to `1080`
- Set `network.proxy.ssl` to your server
- Set `network.proxy.ssl_port` to `1080`
- Clear `network.proxy.socks`
- Set `network.proxy.socks_port` to `0`

## Need Help?

- Check router status: `python3 router.py status`
- View session info: `cat .router/session.json`
- Check router logs: `cat .router/router.log`

