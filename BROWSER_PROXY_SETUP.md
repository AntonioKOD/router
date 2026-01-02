# Browser Proxy Configuration Guide

## Why Browser Configuration is Needed

The router sets environment variables (`HTTP_PROXY`, `HTTPS_PROXY`) which work for:
- ✅ Command-line tools (curl, wget, python requests)
- ✅ Terminal-based applications
- ❌ **NOT for browsers** (Chrome, Firefox, Safari)

Browsers need to be configured separately because they don't inherit shell environment variables.

## Quick Setup

### Option 1: Use the Helper Script
```bash
./configure_browser.sh
```
This will show you the exact proxy settings to use.

### Option 2: System-Wide Proxy (Recommended)
```bash
python3 router.py target <IP> --system-wide
```
This configures macOS system proxy, which browsers will inherit.

**Note:** Requires admin permissions on macOS.

## Manual Browser Configuration

### Chrome/Chromium/Edge

**Method 1: Launch with proxy flag**
```bash
# Close all Chrome windows first, then:
open -a "Google Chrome" --args --proxy-server="http://portal-na.anyip.io:1080"
```

**Method 2: Chrome Settings**
1. Install a proxy extension (e.g., "Proxy SwitchyOmega")
2. Configure it to use: `portal-na.anyip.io:1080`
3. Enable authentication with your AnyIP.io credentials

**Method 3: Use System Proxy**
- Configure system-wide proxy (see below)
- Chrome will automatically use it

### Firefox

1. Open Firefox
2. Go to: **Preferences → General → Network Settings → Settings**
3. Select **"Manual proxy configuration"**
4. Enter:
   - **HTTP Proxy:** `portal-na.anyip.io`
   - **Port:** `1080`
   - Check **"Use this proxy server for all protocols"**
5. Click **OK**

**For Authentication:**
- Firefox will prompt for credentials when needed
- Username: Your AnyIP.io username (e.g., `user_70b29b`)
- Password: Your AnyIP.io password

### Safari

Safari uses system proxy settings:

1. **System Preferences → Network → Advanced → Proxies**
2. Check **"Web Proxy (HTTP)"** and **"Secure Web Proxy (HTTPS)"**
3. Enter:
   - **Server:** `portal-na.anyip.io`
   - **Port:** `1080`
4. Click **OK**

### System-Wide Proxy (macOS)

This makes ALL applications (including browsers) use the proxy:

```bash
# Run router with --system-wide flag
python3 router.py target <IP> --system-wide
```

Or manually:
1. **System Preferences → Network**
2. Select your network interface (Wi-Fi or Ethernet)
3. Click **"Advanced" → "Proxies"**
4. Configure HTTP/HTTPS proxy:
   - **Server:** `portal-na.anyip.io`
   - **Port:** `1080`
5. Click **OK**

## Verifying Proxy is Working

### Test in Browser
1. Go to: https://ipinfo.io/json
2. Check if the IP matches your target location
3. Check if the location matches your target

### Test in Terminal
```bash
curl --proxy http://portal-na.anyip.io:1080 https://ipinfo.io/json
```

## Preventing Proxy Rotation

To ensure the proxy stays fixed (no rotation):

1. **Use the same session ID** - The router generates a deterministic session ID based on location
2. **Don't disconnect/reconnect** - Keep the same session active
3. **Check session status:**
   ```bash
   python3 router.py status
   ```

The session ID format is: `session_[country]_[state]_[city]_[hash]`

Example: `session_us_louisiana_neworleans_abc123`

## Troubleshooting

### Browser Still Shows Different IP

1. **Check if browser is using proxy:**
   - Firefox: Check Network Settings
   - Chrome: Check proxy extension or launch flags
   - Safari: Check System Preferences → Network

2. **Clear browser cache:**
   - Sometimes browsers cache IP lookups

3. **Check for other proxy tools:**
   - VPN software
   - Other proxy extensions
   - Corporate proxies

### Proxy Authentication Fails

1. **Verify credentials in `.env` file**
2. **Check AnyIP.io dashboard** for account status
3. **Try reconnecting:**
   ```bash
   python3 router.py disconnect
   python3 router.py target <IP>
   ```

### IP Keeps Changing (Rotation)

1. **Check session ID is consistent:**
   ```bash
   cat .router/session.json | grep session_id
   ```

2. **Verify connection string includes session:**
   ```bash
   cat .router/active_proxy.json | grep connection_string
   ```
   Should include: `session_[name]`

3. **AnyIP.io sticky sessions:**
   - Make sure you're using the `session_` parameter
   - Session should remain active as long as you keep using it

## Current Session Info

To see your current proxy configuration:
```bash
python3 router.py status
```

Or check the session file:
```bash
cat .router/session.json
```



