# Firefox Setup - Quick Command Reference

## Step-by-Step Commands

### 1. Target an IP Address and Get Connection Info

```bash
python3 router.py target <IP_ADDRESS> --keep-alive
```

**Example:**
```bash
python3 router.py target 8.8.8.8 --keep-alive
```

**What this does:**
- ✅ Connects to proxy matching the target IP location
- ✅ Displays connection string and password prominently
- ✅ Auto-configures Firefox proxy settings
- ✅ Starts keep-alive daemon to maintain session

### 2. Configure Firefox (if auto-config didn't work)

```bash
python3 router.py configure-firefox
```

**What this does:**
- ✅ Updates Firefox proxy settings
- ✅ Sets up authentication
- ✅ Shows connection credentials

### 3. Restart Firefox

After running the commands above, **restart Firefox** for changes to take effect:

```bash
# Close Firefox completely, then reopen it
# Or use this command to quit and reopen:
killall Firefox && open -a Firefox
```

### 4. Enter Credentials in Firefox

When Firefox opens, it will show an authentication modal:

1. **Username**: Copy from the terminal output (full connection string)
2. **Password**: Copy from the terminal output
3. Check "Remember password"
4. Click OK

Firefox will remember the password for future connections!

## Quick Reference Commands

### Check Current Status
```bash
python3 router.py status
```

### Test Connection
```bash
python3 router.py test
```

### Disconnect
```bash
python3 router.py disconnect
```

### Check Keep-Alive Status
```bash
python3 router.py keep-alive-status
```

## What Gets Displayed

Every time you run `router.py target`, you'll see:

```
======================================================================
📋 FIREFOX CONNECTION INFO - COPY THESE VALUES
======================================================================

🔗 Connection String (Full URL):
   http://user_70b29b,country_US,region_louisiana,city_neworleans,session_abc123:password@portal.anyip.io:1080

👤 Username (Full Connection String):
   user_70b29b,country_US,region_louisiana,city_neworleans,session_abc123

🔑 Password:
   your_password_here

🌐 Proxy Server:
   portal.anyip.io:1080

📝 Session ID:
   session_us_louisiana_neworleans_abc123

======================================================================
```

## Complete Workflow Example

```bash
# 1. Target an IP
python3 router.py target 24.74.2.27 --keep-alive

# 2. Copy the connection info displayed (username and password)

# 3. Restart Firefox
killall Firefox && open -a Firefox

# 4. When Firefox shows authentication modal:
#    - Paste username (full connection string)
#    - Paste password
#    - Check "Remember password"
#    - Click OK

# 5. Verify it's working
python3 router.py status
```

## Troubleshooting

### Firefox Not Connecting

1. **Check if Firefox is configured:**
   ```bash
   python3 router.py configure-firefox
   ```

2. **Restart Firefox:**
   ```bash
   killall Firefox && open -a Firefox
   ```

3. **Check status:**
   ```bash
   python3 router.py status
   ```

### Credentials Not Working

1. **Get fresh credentials:**
   ```bash
   python3 router.py target <IP> --keep-alive
   ```
   Copy the username and password from the output.

2. **Clear Firefox saved passwords:**
   - Firefox → Preferences → Privacy & Security → Saved Logins
   - Remove any proxy credentials
   - Restart Firefox
   - Enter credentials again when prompted

### Auto-Configuration Failed

Run manually:
```bash
python3 router.py configure-firefox
```

Then restart Firefox.

