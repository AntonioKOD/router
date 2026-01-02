# Cursor AI Project Plan: Worldwide Proxy Router CLI

## Project Overview
Create a lightweight Python CLI script and command-line application that allows targeting a single IP address location and routing all browsing traffic through a residential proxy from AnyIP.io to match that location. The application should integrate with ProtonVPN for additional routing capabilities and support geolocation-based proxy selection for cities worldwide.

## Core Requirements

### 1. **Single Location Targeting (No Rotation)**
- The script must target **exactly one IP address** at a time
- Once a location is selected, the proxy should remain **fixed** to that location
- No automatic rotation or IP changes unless explicitly requested by the user
- Use sticky sessions with AnyIP.io to maintain the same IP for extended periods

### 2. **AnyIP.io Integration**
- Integrate with AnyIP.io residential proxy service
- Support location-based proxy pools (e.g., `pool_centralafrica`, `pool_germany`, etc.)
- Use AnyIP.io's API or connection string format:
  ```
  http://username,pool_LOCATION,type_residential,session_STICKY_SESSION:password@portal.anyip.io:1080
  ```
- Support both HTTP/HTTPS and SOCKS5 protocols
- Implement proper authentication with username and password
- Load credentials from environment variables (`.env` file)
- Support fixed/sticky sessions to prevent IP rotation

### 3. **ProtonVPN Integration**
- Research and integrate ProtonVPN CLI tool (`protonvpn-cli`) if available
- If ProtonVPN CLI is not available, provide instructions for manual setup
- Route traffic through ProtonVPN before routing through AnyIP.io proxy (hybrid routing)
- Support connecting to ProtonVPN servers in specific countries/regions
- Provide fallback if ProtonVPN integration is not possible programmatically

### 4. **Geolocation Engine**
- Implement multi-source IP geolocation verification:
  - Use free APIs: `ip-api.com`, `ipinfo.io`, `ipgeolocation.io`, `bigdatacloud.net`
  - Use MaxMind GeoIP2 database (GeoLite2) for offline lookups
  - Cross-reference results from multiple sources for accuracy
- Support geolocating:
  - Target IP addresses (to find their location)
  - Current proxy IP addresses (to verify location match)
  - User's real IP address
- Return detailed location data:
  - City, State/Region, Country, Country Code
  - Latitude/Longitude coordinates
  - ISP, Timezone, Postal Code
  - Confidence score based on source agreement

### 5. **Proxy Selection & Matching**
- When a target IP is provided:
  1. Geolocate the target IP to determine its city/state/country
  2. Query AnyIP.io for available proxy pools matching that location
  3. Test multiple proxies from the matching pool for:
     - Latency/speed
     - Actual IP geolocation (verify it matches target)
     - Connection reliability
  4. Select the best matching proxy (highest location match score)
  5. Use a fixed session ID to maintain the same IP
- Support manual location selection if target IP geolocation fails
- Provide fallback to country-level matching if city-level is unavailable

### 6. **System-Wide Proxy Configuration**
- Configure system proxy settings for:
  - **macOS**: Use `networksetup` command or System Preferences API
  - **Linux**: Configure via environment variables, `gsettings`, or `/etc/environment`
  - **Windows**: Use registry or `netsh` commands (optional, focus on macOS/Linux first)
- Set HTTP/HTTPS proxy environment variables:
  - `HTTP_PROXY`, `HTTPS_PROXY`, `http_proxy`, `https_proxy`
- Support browser-specific proxy configuration:
  - Chrome/Chromium: `--proxy-server` flag
  - Firefox: Auto-config via PAC file or manual settings
  - Safari: System proxy (inherits from macOS settings)
- Provide instructions for manual browser configuration if automatic fails

### 7. **CLI Interface**
Create a simple command-line interface with the following commands:

```bash
# Main entry point (router.py or router command)
router target <IP_ADDRESS>          # Target a specific IP and connect
router connect <LOCATION>           # Connect to a specific location (city/country)
router status                        # Show current connection status
router disconnect                     # Disconnect and restore direct connection
router test                          # Test current proxy connection
router list                          # List available locations/pools
router geolocate <IP>               # Geolocate an IP address
```

### 8. **Project Structure**
```
router/
├── router.py                 # Main CLI entry point
├── requirements.txt         # Python dependencies
├── .env.example            # Example environment variables
├── README.md               # Usage instructions
├── geo_router/            # Main package
│   ├── __init__.py
│   ├── core/
│   │   ├── geolocation_engine.py    # Multi-source geolocation
│   │   ├── proxy_selector.py        # Proxy selection logic
│   │   └── connection_tester.py     # Test proxy connections
│   ├── integrations/
│   │   ├── anyip_client.py          # AnyIP.io API client
│   │   └── protonvpn_client.py      # ProtonVPN CLI wrapper (if possible)
│   └── utils/
│       ├── config.py                 # Configuration loader
│       ├── system_proxy.py           # System proxy configuration
│       └── logger.py                 # Logging setup
└── scripts/
    └── setup.sh            # Installation script (optional)
```

### 9. **Technical Requirements**
- **Python 3.8+** with async/await support
- Use `aiohttp` for asynchronous HTTP requests
- Use `asyncio` for concurrent proxy testing
- Implement proper error handling and retry logic
- Use structured logging (not just print statements)
- Support both interactive and non-interactive modes
- Store session state in a JSON file (`.router/session.json`)
- No database required (local file-based storage only)

### 10. **Configuration**
- Load AnyIP.io credentials from environment variables:
  - `ANYIP_USERNAME`
  - `ANYIP_PASSWORD`
- Load ProtonVPN credentials (if applicable):
  - `PROTONVPN_USERNAME`
  - `PROTONVPN_PASSWORD`
- Support configuration file (optional): `~/.router/config.json`
- Store active proxy connection info in: `.router/active_proxy.json`

### 11. **Error Handling & Logging**
- Comprehensive error handling for:
  - Network failures
  - Authentication failures
  - Geolocation API failures
  - Proxy connection failures
  - System proxy configuration failures
- Structured logging to file: `.router/router.log`
- Console output with clear status indicators (✅ ❌ ⚠️ 🔍 📍 🌍)

### 12. **Testing & Verification**
- Test proxy connection after setup
- Verify IP geolocation matches target location
- Display current IP and location after connection
- Provide test command to verify connection: `router test`

## Implementation Priority

1. **Phase 1: Core Geolocation & AnyIP.io**
   - Implement geolocation engine with multiple sources
   - Create AnyIP.io client with location-based pool selection
   - Build proxy selection and testing logic
   - Implement fixed session management

2. **Phase 2: CLI & System Integration**
   - Create CLI interface with Click or argparse
   - Implement system-wide proxy configuration
   - Add session management and state persistence

3. **Phase 3: ProtonVPN Integration**
   - Research ProtonVPN CLI availability
   - Implement ProtonVPN wrapper (if possible)
   - Add hybrid routing (ProtonVPN → AnyIP.io)
   - Provide fallback instructions if not programmable

4. **Phase 4: Polish & Documentation**
   - Add comprehensive error handling
   - Create installation and usage documentation
   - Add example usage scenarios
   - Test on macOS and Linux

## Key Constraints

- **No GUI**: This is a CLI-only application
- **No Database**: Use local JSON files for state management
- **Single Location**: Always target one location, no rotation
- **Lightweight**: Keep dependencies minimal, focus on core functionality
- **Cross-Platform**: Primary focus on macOS, secondary on Linux

## Success Criteria

The application is successful when:
1. User can input a target IP address
2. System geolocates the IP and finds matching AnyIP.io proxy
3. System configures proxy to match that exact location
4. All browsing traffic routes through the proxy
5. Proxy remains fixed to that location (no rotation)
6. User can verify their IP matches the target location
7. User can easily disconnect and restore direct connection

## Additional Notes

- Research AnyIP.io's full API documentation for available location pools
- Verify ProtonVPN CLI tool availability and capabilities
- Consider rate limiting for geolocation API calls
- Implement connection health monitoring (optional)
- Support for SOCKS5 proxies in addition to HTTP/HTTPS
- Consider adding a daemon mode for background proxy management (optional)

---

**Start by setting up the project structure and implementing the core proxy management system. Use async/await for all network operations, implement proper error handling, and include comprehensive logging. Focus on getting the AnyIP.io integration working first, then add ProtonVPN support if possible.**



