# Automatic Proxy Authentication

## Overview

The router now automatically configures Firefox to use proxy authentication for every new IP address you target. This means you won't need to manually enter credentials each time.

## How It Works

### 1. Auto-Configuration on Target Change

When you run:
```bash
python3 router.py target <IP> --keep-alive
```

The router automatically:
1. ✅ Configures Firefox proxy settings
2. ✅ Enables auto-login (`signon.autologin.proxy`)
3. ✅ Stores credentials for reference
4. ✅ Locks proxy to prevent changes

### 2. Firefox Auto-Authentication

Firefox is configured with:
- **`signon.autologin.proxy`**: Enables automatic proxy authentication
- **`signon.rememberSignons`**: Remembers credentials
- **`signon.autofillForms`**: Auto-fills authentication forms

### 3. Credential Storage

Credentials are stored in:
- **Firefox user.js**: Proxy settings and auto-login preferences
- **`.proxy_credentials.txt`**: Reference file with credentials (in Firefox profile)

## Usage

### First Time Setup

1. **Target an IP:**
   ```bash
   python3 router.py target 174.203.34.211 --keep-alive
   ```

2. **Firefox will be auto-configured** - No manual setup needed!

3. **Restart Firefox** - Settings take effect on restart

4. **First authentication prompt:**
   - Firefox will prompt for proxy password **once**
   - Enter password: `35dfaa` (from your `.env` file)
   - Firefox will remember it for future connections

### Subsequent Connections

When you target a **new IP address**:
```bash
python3 router.py target <NEW_IP> --keep-alive
```

Firefox will:
- ✅ Automatically update proxy settings
- ✅ Use stored credentials (if same proxy server)
- ✅ Prompt only if credentials changed

### Manual Configuration

If auto-configuration fails, run manually:
```bash
python3 router.py configure-firefox
```

## Credentials

Your AnyIP.io credentials are:
- **Username**: Includes full connection string with session ID
  - Format: `user_70b29b,country_US,region_louisiana,city_neworleans,session_...`
- **Password**: `35dfaa` (stored in `.env` file)

## How Auto-Authentication Works

1. **First Connection:**
   - Firefox prompts for password
   - User enters password once
   - Firefox saves to password manager

2. **Subsequent Connections:**
   - Firefox uses saved credentials
   - No prompt needed (if same proxy server)
   - Auto-authenticates automatically

3. **New IP Address:**
   - Router updates Firefox proxy settings
   - Firefox uses same credentials (if proxy server unchanged)
   - May prompt if credentials format changed

## Troubleshooting

### Firefox Still Prompts for Password

1. **Check auto-login is enabled:**
   ```bash
   grep signon.autologin.proxy ~/Library/Application\ Support/Firefox/Profiles/*/user.js
   ```
   Should show: `user_pref("signon.autologin.proxy", true);`

2. **Clear saved credentials and re-enter:**
   - Firefox: `about:preferences#privacy` → Saved Logins
   - Remove proxy credentials
   - Restart Firefox
   - Enter credentials when prompted

3. **Re-run configuration:**
   ```bash
   python3 router.py configure-firefox
   ```

### Credentials Not Working

1. **Check username format:**
   - Should include full connection string
   - Format: `user_70b29b,country_US,region_louisiana,city_neworleans,session_...`

2. **Verify password:**
   - Check `.env` file for `ANYIP_PASSWORD`
   - Should be: `35dfaa`

3. **Check AnyIP.io account:**
   - Verify account is active
   - Check dashboard for any issues

### Auto-Configuration Not Running

1. **Check if script exists:**
   ```bash
   ls -la scripts/configure_firefox_proxy.py
   ```

2. **Run manually:**
   ```bash
   python3 router.py configure-firefox
   ```

3. **Check logs:**
   ```bash
   tail -f .router/router.log | grep -i firefox
   ```

## Files Modified

- `~/Library/Application Support/Firefox/Profiles/[profile]/user.js`
  - Proxy settings
  - Auto-login preferences
  
- `~/Library/Application Support/Firefox/Profiles/[profile]/.proxy_credentials.txt`
  - Reference file with credentials (for your reference)

## Security Notes

- Credentials are stored in Firefox's encrypted password manager
- `.proxy_credentials.txt` is a plain text reference file (keep secure)
- Auto-login only works for the configured proxy server
- Firefox will still prompt if credentials are invalid

## Keep-Alive Daemon

The keep-alive daemon now starts successfully on macOS:
- ✅ Fixed `preexec_fn` error (macOS doesn't support `os.setsid`)
- ✅ Uses `start_new_session=True` instead
- ✅ Runs in background and monitors session

Check daemon status:
```bash
python3 router.py keep-alive-status
```



