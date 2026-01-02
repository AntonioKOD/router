# Keeping Proxy Active - Session Persistence Guide

## Overview

The router now includes features to keep your proxy session active and prevent rotation:

1. **Deterministic Session IDs** - Same location = same session = same IP
2. **Session Persistence** - Session state saved to `.router/session.json`
3. **Proxy Keeper** - Optional background monitoring (with `--keep-alive` flag)
4. **Automatic Reconnection** - Reconnects if session is lost

## How It Works

### Session ID Generation

The router generates a **deterministic session ID** based on location:
- Format: `[country]_[state]_[city]_[hash]`
- Example: `us_louisiana_neworleans_abc123`
- **Same location always = same session ID = same IP**

### Session Persistence

When you connect, the router saves:
- Session ID
- Target IP and location
- Current proxy connection string
- Proxy IP address
- Connection timestamp

This is stored in `.router/session.json` and persists across CLI invocations.

## Usage

### Basic (Session Persists, No Monitoring)

```bash
python3 router.py target <IP>
```

- Session is saved and will be reused
- Proxy stays active as long as you keep using it
- No background monitoring

### With Keep-Alive Monitoring

```bash
python3 router.py target <IP> --keep-alive
```

- Starts background monitoring
- Verifies connection every 5 minutes
- Sends keep-alive requests every 10 minutes
- Automatically reconnects if session is lost
- Runs until you run `router disconnect`

### Check Status

```bash
python3 router.py status
```

Shows:
- Current session ID
- Proxy IP address
- Connection status
- Last verified timestamp
- **Verifies connection is still working**

### Disconnect

```bash
python3 router.py disconnect
```

- Stops proxy keeper (if running)
- Disconnects system proxy
- Clears session files

## Preventing Rotation

### 1. Use Same Session ID

The router automatically uses the same session ID for the same location:

```bash
# First connection
python3 router.py target 174.203.34.211
# Session ID: us_louisiana_neworleans_abc123

# Later, same location
python3 router.py target 174.203.34.211
# Session ID: us_louisiana_neworleans_abc123 (SAME!)
```

### 2. Keep Session Active

- **Don't disconnect** unless you want to change location
- **Use keep-alive** flag for long-running sessions
- **Check status** periodically to verify IP hasn't changed

### 3. Monitor for Rotation

```bash
# Check if IP changed
python3 router.py status

# Should show:
# ✅ Connection working - IP unchanged: 97.177.141.23
```

If you see:
```
⚠️  IP changed: 97.177.141.23 → 98.123.45.67 (possible rotation)
```

This means:
- Session may have expired
- AnyIP.io rotated the IP
- Reconnect to get new session

## Session File Structure

`.router/session.json`:
```json
{
  "session_id": "us_louisiana_neworleans_abc123",
  "target_ip": "174.203.34.211",
  "target_location": {...},
  "current_proxy": {
    "connection_string": "http://...",
    "ip_address": "97.177.141.23",
    "location": {...}
  },
  "status": "active",
  "connected_at": "2025-12-31T22:34:46",
  "last_verified": "2025-12-31T22:39:46"
}
```

## Troubleshooting

### IP Keeps Changing

1. **Check session ID is consistent:**
   ```bash
   cat .router/session.json | grep session_id
   ```

2. **Verify connection string includes session:**
   ```bash
   cat .router/active_proxy.json | grep connection_string
   ```
   Should include: `session_[name]`

3. **Check AnyIP.io session:**
   - Session may have expired
   - Reconnect to get fresh session

### Session Not Persisting

1. **Check `.router/` directory exists:**
   ```bash
   ls -la .router/
   ```

2. **Check file permissions:**
   ```bash
   chmod 755 .router/
   chmod 644 .router/*.json
   ```

### Keep-Alive Not Working

1. **Check if process is running:**
   ```bash
   ps aux | grep router
   ```

2. **Check logs:**
   ```bash
   tail -f .router/router.log
   ```

3. **Restart with keep-alive:**
   ```bash
   python3 router.py target <IP> --keep-alive
   ```

## Best Practices

1. **Use `--keep-alive` for long sessions** - Keeps connection active
2. **Check status regularly** - Verify IP hasn't changed
3. **Don't disconnect unnecessarily** - Keep session active
4. **Use same target location** - Ensures same session ID
5. **Monitor logs** - Check `.router/router.log` for issues

## Technical Details

### Session ID Format

```
[country]_[state]_[city]_[hash]
```

- Country: 2-letter code (e.g., `us`)
- State: Normalized state name (e.g., `louisiana`)
- City: Normalized city name (e.g., `neworleans`)
- Hash: 8-character MD5 hash of location

### Keep-Alive Mechanism

- **Check interval:** 5 minutes
- **Keep-alive request:** Every 10 minutes
- **Reconnection:** Automatic if session lost
- **IP monitoring:** Detects rotation

### AnyIP.io Sticky Sessions

The router uses AnyIP.io's sticky session feature:
- Format: `session_[name]` in connection string
- Maintains same IP as long as session is active
- Session expires if inactive for too long
- Keep-alive prevents expiration



