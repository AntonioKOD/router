# Troubleshooting "No Working Proxies Found" Error

## What This Error Means

When you see `❌ Error: No working proxies found`, it means:
- The router successfully geolocated your target IP
- It generated proxy connection strings for that location
- But **all proxy connection tests failed**

## Common Causes

### 1. **Network Connectivity Issues**
- Your internet connection might be down or unstable
- Firewall blocking proxy connections
- Corporate network restrictions

**Solution:**
```bash
# Test basic connectivity
ping portal.anyip.io
curl https://ipinfo.io/json
```

### 2. **Invalid Credentials**
- Wrong username or password in `.env` file
- Account suspended or expired
- Credentials changed but `.env` not updated

**Solution:**
1. Check your `.env` file:
   ```bash
   cat .env
   ```
2. Verify credentials match your AnyIP.io dashboard
3. Test credentials manually:
   ```bash
   python3 diagnose_proxy.py
   ```

### 3. **Proxy Server Issues**
- AnyIP.io service might be down
- Proxy server unreachable
- Port blocked by firewall

**Solution:**
```bash
# Test if proxy server is reachable
telnet portal.anyip.io 1080
# Or
nc -zv portal.anyip.io 1080
```

### 4. **Connection Timeout**
- Proxy responses too slow
- Network latency too high
- Default timeout (15 seconds) too short

**Solution:**
- Check your internet speed
- Try again (might be temporary network issue)
- Check if you're behind a VPN that's slowing things down

### 5. **Authentication Format Issues**
- Connection string format incorrect
- Special characters in password not properly encoded
- Session ID format issues

**Solution:**
```bash
# Run diagnostics to see exact error
python3 diagnose_proxy.py
```

## How to Get Detailed Error Information

The updated code now shows **detailed error messages**. When you run:

```bash
python3 router.py target <IP> --keep-alive
```

You'll now see specific errors like:
- `Proxy connection error: ...`
- `Timeout connecting to ...`
- `Connection error: ...`
- `HTTP 407 Proxy Authentication Required`

## Step-by-Step Troubleshooting

### Step 1: Check Your `.env` File

```bash
cat .env
```

Make sure you have:
```env
ANYIP_USERNAME=your_username
ANYIP_PASSWORD=your_password
ANYIP_ACCOUNT_ID=your_account_id
ANYIP_PROXY_SERVER=portal.anyip.io
ANYIP_PORT=1080
```

### Step 2: Run Diagnostics

```bash
python3 diagnose_proxy.py
```

This will test:
- Basic connection without pool
- Connection with pool
- Direct server connectivity
- Different connection string formats

### Step 3: Test Manual Connection

Try connecting manually with curl:

```bash
# Get your credentials from .env
source .env

# Test basic connection
curl --proxy "http://${ANYIP_USERNAME}:${ANYIP_PASSWORD}@${ANYIP_PROXY_SERVER}:${ANYIP_PORT}" https://ipinfo.io/json
```

### Step 4: Check AnyIP.io Dashboard

1. Log into your AnyIP.io dashboard
2. Verify your account is active
3. Check if there are any service alerts
4. Verify your proxy pools are available for the target location

### Step 5: Check Network/Firewall

```bash
# Test if you can reach the proxy server
ping portal.anyip.io

# Test if port 1080 is accessible
nc -zv portal.anyip.io 1080

# Check if you're behind a corporate proxy
echo $HTTP_PROXY
echo $HTTPS_PROXY
```

### Step 6: Try Different Location

If one location fails, try another:

```bash
# Try a different IP in a different location
python3 router.py target 8.8.8.8 --keep-alive
```

## Understanding the Error Messages

### "Proxy connection error"
- **Meaning**: Can't establish connection to proxy server
- **Causes**: Server down, network issue, firewall
- **Fix**: Check network, verify server is up

### "Timeout connecting to ..."
- **Meaning**: Proxy didn't respond within 15 seconds
- **Causes**: Slow network, server overloaded, network issues
- **Fix**: Check internet speed, try again, check for network issues

### "Connection error: ..."
- **Meaning**: Network-level connection failure
- **Causes**: DNS issues, network unreachable, firewall
- **Fix**: Check DNS, network connectivity, firewall settings

### "HTTP 407 Proxy Authentication Required"
- **Meaning**: Authentication failed
- **Causes**: Wrong username/password, account issues
- **Fix**: Verify credentials in `.env`, check AnyIP.io account

### "HTTP 403 Forbidden"
- **Meaning**: Access denied
- **Causes**: Account restrictions, IP blocked
- **Fix**: Check AnyIP.io account status, contact support

## Quick Fixes

### Fix 1: Restart and Retry
```bash
# Disconnect first
python3 router.py disconnect

# Try again
python3 router.py target <IP> --keep-alive
```

### Fix 2: Verify Credentials
```bash
# Check .env file
cat .env | grep ANYIP

# Make sure no extra spaces or quotes
```

### Fix 3: Test with Simpler Connection
```bash
# Try connecting to a well-known location first
python3 router.py connect "New York" --country US
```

### Fix 4: Check Logs
```bash
# View detailed logs
tail -f .router/router.log

# Or view last 50 lines
tail -50 .router/router.log
```

## Still Not Working?

1. **Check AnyIP.io Status**: Visit their status page or dashboard
2. **Contact Support**: Reach out to AnyIP.io support with:
   - Your account ID
   - The exact error message
   - Output from `diagnose_proxy.py`
3. **Try Alternative**: See `ALTERNATIVE_PROXY_SERVICES.md` for other options

## Prevention

- Keep your `.env` file up to date
- Monitor your AnyIP.io account status
- Test connections regularly with `diagnose_proxy.py`
- Keep the router updated

