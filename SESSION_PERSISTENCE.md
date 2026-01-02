# Session Persistence - Keep Proxy Active

## Quick Start

### Basic Usage (Session Persists)
```bash
python3 router.py target <IP>
```
- Session is saved automatically
- Proxy stays active until you disconnect
- Session ID is deterministic (same location = same session)

### With Keep-Alive Monitoring
```bash
python3 router.py target <IP> --keep-alive
```
- Starts background monitoring
- Verifies connection every 5 minutes
- Sends keep-alive requests every 10 minutes
- Automatically reconnects if session is lost

## How Session Persistence Works

### 1. Deterministic Session IDs

The router generates session IDs based on location:
- **Format:** `[country]_[state]_[city]_[hash]`
- **Example:** `us_louisiana_neworleans_abc123`
- **Same location = Same session ID = Same IP**

### 2. Session Storage

Session is saved to `.router/session.json`:
- Persists across CLI invocations
- Contains connection string, IP, location
- Used to maintain same proxy

### 3. Keep-Alive Monitoring (Optional)

When using `--keep-alive` flag:
- Background thread monitors session
- Verifies connection every 5 minutes
- Sends keep-alive requests every 10 minutes
- Detects IP rotation
- Automatically reconnects if needed

## Commands

### Connect with Keep-Alive
```bash
python3 router.py target 174.203.34.211 --keep-alive
```

### Check Status
```bash
python3 router.py status
```
- Shows current session
- Verifies connection is working
- Checks if IP has changed

### Disconnect
```bash
python3 router.py disconnect
```
- Stops keep-alive monitor (if running)
- Disconnects proxy
- Clears session

## Preventing Rotation

### ✅ What Prevents Rotation

1. **Deterministic Session IDs** - Same location always uses same session
2. **Session Persistence** - Session saved to file, reused on reconnect
3. **Keep-Alive Requests** - Maintains session activity
4. **Sticky Sessions** - AnyIP.io maintains same IP for active sessions

### ❌ What Causes Rotation

1. **Session Expiration** - Inactive sessions expire
2. **Disconnecting** - Clearing session resets everything
3. **Changing Location** - New location = new session = new IP
4. **AnyIP.io Limits** - Provider may rotate after certain time/usage

## Monitoring

### Check if IP Changed
```bash
python3 router.py status
```

Output:
```
✅ Connection working - IP unchanged: 97.177.141.23
```

Or if rotated:
```
⚠️  IP changed: 97.177.141.23 → 98.123.45.67 (possible rotation)
```

### View Session File
```bash
cat .router/session.json
```

### View Logs
```bash
tail -f .router/router.log
```

## Best Practices

1. **Use `--keep-alive` for long sessions** - Prevents expiration
2. **Don't disconnect unnecessarily** - Keep session active
3. **Check status regularly** - Monitor for rotation
4. **Use same target location** - Ensures same session ID
5. **Reconnect if IP changes** - Get fresh session

## Troubleshooting

### IP Keeps Rotating

1. Check session ID is consistent:
   ```bash
   cat .router/session.json | grep session_id
   ```

2. Verify connection string includes session:
   ```bash
   cat .router/active_proxy.json | grep connection_string
   ```

3. Use `--keep-alive` to maintain session:
   ```bash
   python3 router.py target <IP> --keep-alive
   ```

### Session Not Persisting

1. Check `.router/` directory exists and is writable
2. Check file permissions
3. Check logs for errors

### Keep-Alive Not Working

1. Check if process is running:
   ```bash
   ps aux | grep router
   ```

2. Check logs:
   ```bash
   tail -f .router/router.log
   ```

3. Restart with keep-alive:
   ```bash
   python3 router.py target <IP> --keep-alive
   ```

## Summary

- **Session persists automatically** - No special action needed
- **Use `--keep-alive` for monitoring** - Optional but recommended
- **Check status regularly** - Verify IP hasn't changed
- **Disconnect only when needed** - Keep session active

The proxy will stay active and maintain the same IP as long as:
1. You don't disconnect
2. Session remains active (use `--keep-alive`)
3. You use the same target location



