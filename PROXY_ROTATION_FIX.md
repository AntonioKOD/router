# Proxy Rotation Issue - Diagnosis & Fix

## Issues Found

### 1. **System Proxy Not Configured**
- **Status:** System proxy shows "Enabled: No"
- **Impact:** Browsers won't use the proxy automatically
- **Solution:** Use `--system-wide` flag or configure manually

### 2. **Environment Variables Not Persisting**
- **Status:** HTTP_PROXY/HTTPS_PROXY only set in Python process
- **Impact:** Only command-line tools work, browsers don't
- **Solution:** Configure system-wide proxy or browser manually

### 3. **Browser Not Using Proxy**
- **Status:** Browsers don't inherit shell environment variables
- **Impact:** Browser traffic goes direct, not through proxy
- **Solution:** Configure browser proxy settings manually

### 4. **Session ID Format (Fixed)**
- **Issue:** Duplicate "session_" prefix in connection string
- **Status:** ✅ Fixed in code
- **Impact:** May cause AnyIP.io to not recognize sticky session

## Solutions

### Quick Fix: System-Wide Proxy

```bash
# Reconnect with system-wide flag
python3 router.py target <IP> --system-wide
```

This configures macOS system proxy, which browsers will inherit.

### Manual Browser Configuration

See `BROWSER_PROXY_SETUP.md` for detailed instructions.

**Quick reference:**
- **Chrome:** Launch with `--proxy-server` flag
- **Firefox:** Settings → Network Settings → Manual proxy
- **Safari:** Uses system proxy (configure in System Preferences)

### Verify Proxy is Working

**Test in browser:**
1. Go to: https://ipinfo.io/json
2. Check if IP matches target location
3. Check if location matches target

**Test:**
```bash
curl --proxy http://portal-na.anyip.io:1080 https://ipinfo.io/json
```

## Preventing Rotation

### How Sticky Sessions Work

1. **Session ID is deterministic** - Same location = same session ID
2. **Session ID format:** `[country]_[state]_[city]_[hash]`
3. **AnyIP.io maintains same IP** as long as session is active

### Check Current Session

```bash
# View session info
python3 router.py status

# View session file
cat .router/session.json | grep session_id

# View connection string
cat .router/active_proxy.json | grep connection_string
```

### Ensure No Rotation

1. **Don't disconnect/reconnect** - Keep session active
2. **Use same session ID** - Router generates deterministic IDs
3. **Check session consistency:**
   ```bash
   # Session should be same across multiple status checks
   python3 router.py status
   python3 router.py status  # Should show same session_id
   ```

## Current Configuration

**Active Session:**
- Session ID: `session_us_louisiana_new_orlean_571781d6`
- Proxy IP: `97.177.141.23`
- Location: New Orleans, Louisiana

**Connection String Format:**
```
http://user_70b29b,country_US,region_louisiana,city_neworleans,session_[session_id]:password@portal-na.anyip.io:1080
```

## Next Steps

1. **Configure browser proxy** (see `BROWSER_PROXY_SETUP.md`)
2. **Or use system-wide proxy:**
   ```bash
   python3 router.py target <IP> --system-wide
   ```
3. **Test in browser:**
   - Visit https://ipinfo.io/json
   - Verify IP matches target location
4. **Monitor for rotation:**
   - Check IP multiple times
   - Should stay the same if session is sticky

## Troubleshooting

### IP Still Rotating

1. **Check session ID is consistent:**
   ```bash
   cat .router/session.json | grep session_id
   ```

2. **Verify connection string:**
   ```bash
   cat .router/active_proxy.json | grep connection_string
   ```
   Should include: `session_[name]` (not `session_session_...`)

3. **Check AnyIP.io session:**
   - Session should remain active
   - If session expires, reconnect to get new one

### Browser Not Using Proxy

1. **Check browser proxy settings**
2. **Check for other proxy tools** (VPN, extensions)
3. **Clear browser cache**
4. **Try system-wide proxy** instead

### System Proxy Fails

1. **Check permissions** - May need admin/sudo
2. **Check network interface:**
   ```bash
   networksetup -listallnetworkservices
   ```
3. **Configure manually** in System Preferences



