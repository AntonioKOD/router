# Firefox Proxy Configuration Fix

## Problem

Firefox was using `localhost:8888` (likely from a proxy extension like FoxyProxy) instead of the router's fixed proxy. This caused Firefox to rotate proxies independently of the router.

## Solution

The router now includes a Firefox configuration script that:
1. **Locks Firefox to use the router's proxy** - Sets fixed proxy settings
2. **Disables auto-proxy detection** - Prevents Firefox from changing proxy automatically
3. **Disables proxy extensions** - Prevents extensions from overriding settings
4. **Includes authentication** - Sets username for proxy authentication

## Usage

### Configure Firefox Proxy

```bash
python3 router.py configure-firefox
```

Or directly:
```bash
python3 scripts/configure_firefox_proxy.py
```

### What It Does

1. Finds your Firefox profile
2. Reads current router session
3. Configures Firefox to use: `portal-na.anyip.io:1080`
4. Sets username with full connection string (includes session ID)
5. Locks settings to prevent changes

### After Configuration

1. **Restart Firefox** - Settings take effect on restart
2. **Enter password when prompted** - Firefox will ask for proxy password
   - Password: Your AnyIP.io password (from `.env` file)
3. **Verify it's working:**
   - Go to: https://ipinfo.io/json
   - Check if IP matches your target location

## Firefox Settings Configured

The script sets these preferences in `user.js`:

```javascript
network.proxy.type = 1  // Manual proxy
network.proxy.http = "portal-na.anyip.io"
network.proxy.http_port = 1080
network.proxy.ssl = "portal-na.anyip.io"
network.proxy.ssl_port = 1080
network.proxy.share_proxy_settings = true
network.proxy.autoconfig_url = ""  // Disable auto-detect
network.proxy.username = "user_70b29b,country_US,region_louisiana,city_neworleans,session_..."
```

## Preventing Proxy Changes

### What Prevents Changes

1. **Locked proxy type** - Set to manual (type 1)
2. **Disabled auto-detection** - `autoconfig_url` is empty
3. **Disabled proxy extensions** - Extension proxy settings cleared
4. **Fixed host/port** - Locked to router's proxy server

### If Firefox Still Changes Proxy

1. **Check for proxy extensions:**
   - Go to: `about:addons`
   - Disable or remove proxy extensions (FoxyProxy, etc.)

2. **Check Firefox settings:**
   - Go to: `about:preferences#general`
   - Scroll to "Network Settings"
   - Should show "Manual proxy configuration"
   - Should show: `portal-na.anyip.io:1080`

3. **Re-run configuration:**
   ```bash
   python3 router.py configure-firefox
   ```

4. **Check user.js file:**
   ```bash
   tail -20 ~/Library/Application\ Support/Firefox/Profiles/*/user.js | grep proxy
   ```

## Current Configuration

After running the script, Firefox will:
- ✅ Use `portal-na.anyip.io:1080` for all connections
- ✅ Include session ID in username (maintains sticky session)
- ✅ Lock settings to prevent changes
- ✅ Disable auto-proxy detection

## Authentication

Firefox will prompt for proxy password:
- **Username:** Already set (includes session ID)
- **Password:** Enter your AnyIP.io password: `35dfaa`

Firefox may cache credentials, so you might only need to enter it once.

## Troubleshooting

### Firefox Still Uses Different Proxy

1. **Check active proxy extension:**
   ```bash
   # Look for proxy extensions in Firefox
   # about:addons → Extensions → Look for FoxyProxy, Proxy SwitchyOmega, etc.
   ```

2. **Disable proxy extensions:**
   - Remove or disable any proxy management extensions
   - They can override Firefox settings

3. **Check system proxy:**
   ```bash
   networksetup -getwebproxy "Wi-Fi"
   ```
   - If system proxy is set, Firefox might use it instead
   - Use `router target <IP> --system-wide` to set system proxy

### Proxy Authentication Fails

1. **Check username format:**
   - Should include: `user_70b29b,country_US,region_louisiana,city_neworleans,session_...`
   - Full connection string is in the username

2. **Verify password:**
   - Check `.env` file for `ANYIP_PASSWORD`
   - Enter exact password when Firefox prompts

3. **Clear Firefox proxy credentials:**
   - Go to: `about:preferences#privacy`
   - Click "Saved Logins"
   - Remove any proxy credentials
   - Re-enter when prompted

### Settings Not Persisting

1. **Check user.js permissions:**
   ```bash
   ls -la ~/Library/Application\ Support/Firefox/Profiles/*/user.js
   ```

2. **Verify user.js is being read:**
   - Firefox reads `user.js` on startup
   - Settings in `user.js` override `prefs.js`

3. **Check for conflicting settings:**
   ```bash
   grep -i proxy ~/Library/Application\ Support/Firefox/Profiles/*/prefs.js
   ```

## Files Modified

- `~/Library/Application Support/Firefox/Profiles/[profile]/user.js`
  - Contains locked proxy settings
  - Takes precedence over `prefs.js`

## Reverting Changes

To remove router proxy configuration:

1. **Edit user.js:**
   ```bash
   nano ~/Library/Application\ Support/Firefox/Profiles/*/user.js
   ```

2. **Remove router configuration section:**
   - Delete lines between `// Router proxy configuration` comments

3. **Or reset Firefox proxy:**
   - Firefox Settings → Network Settings → Settings
   - Select "No proxy"
   - Click OK

4. **Restart Firefox**



