# Quick Cursor AI Prompt: Router CLI Script

Create a Python CLI script (`router.py`) that:

1. **Takes a target IP address as input**
2. **Geolocates the IP** using multiple free APIs (ip-api.com, ipinfo.io, bigdatacloud.net) to find its city/state/country
3. **Finds matching AnyIP.io residential proxy** for that location using their location pools (e.g., `pool_germany`, `pool_centralafrica`)
4. **Connects to that proxy** using fixed/sticky session (no rotation)
5. **Configures system proxy** (macOS/Linux) so all browsing goes through it
6. **Verifies connection** by checking current IP matches target location

**Requirements:**
- CLI only (no GUI)
- Single location targeting (no rotation)
- AnyIP.io integration with location-based pools
- Multi-source geolocation verification
- System-wide proxy configuration
- ProtonVPN integration (if CLI available, otherwise manual instructions)
- Store state in JSON files (no database)
- Async/await for network operations
- Proper error handling and logging

**Commands:**
- `router target <IP>` - Target IP and connect
- `router connect <location>` - Connect to location
- `router status` - Show current status
- `router disconnect` - Disconnect
- `router test` - Test connection
- `router geolocate <IP>` - Geolocate IP

**Tech Stack:**
- Python 3.8+
- aiohttp for async requests
- Click or argparse for CLI
- Environment variables for credentials (.env file)

Start with AnyIP.io integration and geolocation engine, then add system proxy configuration.



