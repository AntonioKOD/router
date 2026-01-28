# Worldwide Proxy Router CLI

A lightweight Python CLI tool to route your browsing traffic through residential proxies from AnyIP.io, targeting specific IP address locations worldwide.

## Features

- 🎯 **Single Location Targeting** - Target one IP/location, no rotation
- 🌍 **Worldwide Coverage** - Access proxies from cities worldwide via AnyIP.io
- 🔍 **Multi-Source Geolocation** - Verify locations using multiple APIs (ip-api.com, ipinfo.io, bigdatacloud.net)
- 🔒 **Fixed Sessions** - Maintain the same IP with sticky sessions
- ⚙️ **System-Wide Configuration** - Automatically configure system proxy (macOS/Linux)
- 🚀 **Lightweight CLI** - Simple command-line interface
- 🔐 **ProtonVPN Integration** - Optional ProtonVPN support for hybrid routing

## Installation

1. **Clone or download this repository:**
   ```bash
   cd router
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up credentials:**
   ```bash
   cp .env.example .env
   # Edit .env and add your AnyIP.io credentials
   ```

4. **Make router executable (optional):**
   ```bash
   chmod +x router.py
   ```

## Configuration

Create a `.env` file in the project root with your credentials:

```env
ANYIP_USERNAME=user_70b29b
ANYIP_PASSWORD=your_password
ANYIP_PROXY_SERVER=portal.anyip.io
ANYIP_PORT=1080
ANYIP_ACCOUNT_ID=69458566ed3944be9b0f6f0a
ANYIP_SESSION_INVALIDATE_URL=https://dashboard.anyip.io/api/proxy_accounts/69458566ed3944be9b0f6f0a/invalidate/{session_id}/session/{session_name}

# Optional: ProtonVPN
PROTONVPN_USERNAME=
PROTONVPN_PASSWORD=
```

## Usage

### Basic Commands

```bash
# Target a specific IP address and connect
python router.py target 8.8.8.8

# Connect to a specific location
python router.py connect "New York" --country US

# Show current status
python router.py status

# Test current connection
python router.py test

# Geolocate an IP address
python router.py geolocate 8.8.8.8

# Disconnect and restore direct connection
python router.py disconnect
```

### System-Wide Proxy (macOS)

To configure system-wide proxy settings (requires admin permissions):

```bash
python router.py target 8.8.8.8 --system-wide
```

**Note:** On macOS, system-wide proxy configuration may require administrator privileges. If it fails, the router will still set environment variables for the current process.

### Examples

**Example 1: Target an IP and connect**
```bash
$ python router.py target 24.74.2.27

🔍 Geolocating IP: 24.74.2.27

✅ Proxy selected:
   Location: Rockingham, North Carolina
   Country: US
   Score: 0.85
   IP: 71.139.38.57

🔧 Configuring proxy...
   ✅ Environment variables set

🌍 Router is now ACTIVE
📡 All traffic is routed through: US

💡 Use 'router status' to check connection
💡 Use 'router disconnect' to disconnect
```

**Example 2: Connect to a specific country**
```bash
$ python router.py connect "Berlin" --country DE

🔍 Connecting to: Berlin, , DE

🔧 Configuring proxy...
   ✅ Environment variables set

🌍 Router is now ACTIVE
📡 Connected to: DE
```

**Example 3: Check status**
```bash
$ python router.py status

🌍 Router Status
═══════════════
✅ Status: ACTIVE
📍 Session ID: session_de_berlin_abc123
🎯 Target IP: 24.74.2.27
📍 Target Location:
   City: Rockingham
   State: North Carolina
   Country: United States of America (the)

🔗 Current Proxy:
   IP: 71.139.38.57
   Location: Rockingham, United States of America (the)

⏱️  Connected: 2024-01-15T10:30:00
```

## How It Works

1. **Geolocation**: When you provide a target IP, the router geolocates it using multiple free APIs to determine its city, state, and country.

2. **Proxy Selection**: The router finds matching AnyIP.io proxy pools for that location and tests them for:
   - Location match (city > state > country)
   - Latency and speed
   - Connection reliability

3. **Fixed Session**: A deterministic session ID is generated based on the target location, ensuring the same IP is maintained (no rotation).

4. **System Configuration**: The router configures:
   - Environment variables (`HTTP_PROXY`, `HTTPS_PROXY`)
   - System-wide proxy settings (macOS/Linux, if requested)

## Project Structure

```
router/
├── router.py                      # Main CLI entry point
├── requirements.txt               # Python dependencies
├── .env.example                   # Environment variables template
├── .env                           # Your credentials (gitignored)
├── README.md                      # This file
├── geo_router/                    # Main package
│   ├── core/                      # Core functionality
│   │   ├── geolocation_engine.py  # Multi-source geolocation
│   │   ├── proxy_selector.py      # Proxy selection logic
│   │   └── connection_tester.py   # Connection testing
│   ├── integrations/              # External service clients
│   │   ├── anyip_client.py        # AnyIP.io client
│   │   └── protonvpn_client.py    # ProtonVPN wrapper
│   └── utils/                     # Utilities
│       ├── config.py              # Configuration loader
│       ├── logger.py              # Logging setup
│       ├── system_proxy.py        # System proxy config
│       └── session_manager.py     # Session management
└── .router/                       # Runtime directory
    ├── session.json               # Current session state
    ├── active_proxy.json         # Active proxy info
    └── router.log                 # Application logs
```

## Troubleshooting

### Proxy Connection Fails

1. **Check credentials**: Verify your AnyIP.io credentials in `.env`
2. **Check network**: Ensure you have internet connectivity
3. **Check logs**: View `.router/router.log` for detailed error messages

### System Proxy Configuration Fails (macOS)

- The router will still set environment variables even if system-wide config fails
- To manually configure system proxy:
  1. System Preferences → Network → Advanced → Proxies
  2. Set HTTP/HTTPS proxy to `portal.anyip.io:1080`
  3. Enter your AnyIP.io username and password

### Geolocation Fails

- The router uses multiple free APIs with rate limits
- If all APIs fail, try again after a few seconds
- Check `.router/router.log` for API errors

### Location Match is Poor

- The router tries to match at city, state, and country levels
- If city-level match fails, it falls back to state, then country
- Some locations may not have exact matches - this is normal

## ProtonVPN Integration

ProtonVPN integration is optional and requires the ProtonVPN CLI tool:

**Linux:**
```bash
sudo apt install proton-vpn-cli  # Debian/Ubuntu
sudo dnf install proton-vpn-cli  # Fedora
```

**macOS:**
- ProtonVPN CLI is not officially available for macOS
- Use the ProtonVPN app manually, then run router commands
- This creates hybrid routing: ProtonVPN → AnyIP.io proxy

## Rate Limits

The router uses free geolocation APIs with the following limits:
- **ip-api.com**: 45 requests/minute
- **ipinfo.io**: 50,000 requests/month
- **bigdatacloud.net**: Free tier available

The router implements automatic retry and fallback logic.

## License

This project is provided as-is for personal use.

## Support

For issues or questions:
1. Check `.router/router.log` for error details
2. Verify your `.env` configuration
3. Ensure all dependencies are installed: `pip install -r requirements.txt`
# router
# router
