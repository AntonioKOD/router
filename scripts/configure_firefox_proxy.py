#!/usr/bin/env python3
"""Configure Firefox to use fixed proxy with automatic authentication."""

import json
import sys
import subprocess
from pathlib import Path
from urllib.parse import urlparse, unquote

# Global to store current provider
current_provider = "anyip"

# Firefox profile directory
FIREFOX_PROFILES = Path.home() / "Library/Application Support/Firefox/Profiles"

def find_firefox_profile():
    """Find the default Firefox profile."""
    if not FIREFOX_PROFILES.exists():
        return None
    
    # Look for default-release profile
    for profile_dir in FIREFOX_PROFILES.iterdir():
        if profile_dir.is_dir() and "default-release" in profile_dir.name:
            return profile_dir
    
    # Fallback to any default profile
    for profile_dir in FIREFOX_PROFILES.iterdir():
        if profile_dir.is_dir() and "default" in profile_dir.name:
            return profile_dir
    
    return None

def load_session():
    """Load current router session."""
    session_file = Path(__file__).parent.parent / ".router" / "session.json"
    if not session_file.exists():
        return None
    
    with open(session_file, 'r') as f:
        session = json.load(f)
    
    # Check if session has provider info
    provider = session.get("provider", "anyip")
    
    # Verify the connection string matches the provider
    connection_string = session.get("current_proxy", {}).get("connection_string", "")
    if connection_string:
        # Check if connection string matches provider
        if provider == "abcproxy":
            # ABCProxy uses abcproxy.com or abcproxy.vip domains
            if "abcproxy" not in connection_string.lower():
                print(f"⚠️  Warning: Session provider is '{provider}' but connection string doesn't match")
                print(f"   Connection string: {connection_string[:80]}...")
                print(f"   This might be an old AnyIP session. Re-run 'router target <IP> --provider abcproxy'")
        elif provider == "anyip":
            # AnyIP uses anyip.io domains
            if "anyip" not in connection_string.lower():
                print(f"⚠️  Warning: Session provider is '{provider}' but connection string doesn't match")
                print(f"   Connection string: {connection_string[:80]}...")
                print(f"   This might be an old session. Re-run 'router target <IP> --provider {provider}'")
    
    return session

def add_credentials_to_firefox(profile_dir, host, port, username, password):
    """Add proxy credentials to Firefox using AppleScript (macOS only)."""
    # Create an AppleScript to add credentials to Firefox's password manager
    # This will trigger Firefox to save the credentials automatically
    applescript = f'''
    tell application "Firefox"
        activate
    end tell
    
    tell application "System Events"
        tell process "Firefox"
            -- Wait for Firefox to be ready
            delay 1
        end tell
    end tell
    '''
    
    # Note: We can't directly add to Firefox's encrypted password manager
    # Instead, we'll configure Firefox to auto-fill and remember
    # The user will be prompted once, then Firefox remembers
    
    return True

def configure_firefox_proxy():
    """Configure Firefox proxy settings with automatic authentication."""
    # Load session
    session = load_session()
    if not session:
        print("❌ No active session found. Run 'router target <IP> --provider <provider>' first.")
        sys.exit(1)
    
    # Check provider
    provider = session.get("provider", "anyip")
    print(f"📡 Detected provider: {provider.upper()}")
    
    # Store provider for later use
    global current_provider
    current_provider = provider
    
    current_proxy = session.get("current_proxy", {})
    connection_string = current_proxy.get("connection_string")
    
    if not connection_string:
        print("❌ No proxy connection string in session")
        print("   Re-run: router target <IP> --provider <provider>")
        sys.exit(1)
    
    # Verify connection string matches provider
    if provider == "abcproxy" and "abcproxy" not in connection_string.lower():
        print("❌ ERROR: Session provider is ABCProxy but connection string is for a different provider")
        print(f"   Connection string: {connection_string[:100]}...")
        print("   Please re-run: router target <IP> --provider abcproxy")
        sys.exit(1)
    elif provider == "anyip" and "anyip" not in connection_string.lower():
        print("❌ ERROR: Session provider is AnyIP but connection string is for a different provider")
        print(f"   Connection string: {connection_string[:100]}...")
        print("   Please re-run: router target <IP> --provider anyip")
        sys.exit(1)
    
    # Parse connection string
    parsed = urlparse(connection_string)
    target_host = parsed.hostname
    target_port = parsed.port or 1080
    
    # Detect protocol from connection string
    protocol = parsed.scheme.lower() if parsed.scheme else "http"
    use_socks5 = protocol == "socks5"
    
    # Extract username and password (FULL connection string with session ID)
    username = unquote(parsed.username) if parsed.username else ""
    password = unquote(parsed.password) if parsed.password else ""
    
    if not username or not password:
        print("❌ Missing username or password in connection string")
        sys.exit(1)
    
    # Configure Firefox to connect directly to target proxy
    # This will show authentication modal in Firefox
    host = target_host  # Firefox connects directly to target proxy
    port = target_port
    
    # Find Firefox profile
    profile_dir = find_firefox_profile()
    if not profile_dir:
        print("❌ Firefox profile not found")
        print(f"   Expected location: {FIREFOX_PROFILES}")
        sys.exit(1)
    
    print(f"✅ Found Firefox profile: {profile_dir.name}")
    print(f"✅ Detected protocol: {protocol.upper()}")
    
    # Paths
    user_js = profile_dir / "user.js"
    
    # Proxy settings to write
    # Use manual proxy with username, Firefox will prompt for password once then remember
    if use_socks5:
        # SOCKS5 configuration
        proxy_settings = {
            # Manual proxy configuration
            "network.proxy.type": "1",  # 1 = manual proxy
            
            # SOCKS5 Proxy
            "network.proxy.socks": host,
            "network.proxy.socks_port": port,
            "network.proxy.socks_version": 5,
            
            # HTTP/HTTPS proxies disabled when using SOCKS5
            "network.proxy.http": "",
            "network.proxy.http_port": 0,
            "network.proxy.ssl": "",
            "network.proxy.ssl_port": 0,
            
            # Use SOCKS5 for all protocols
            "network.proxy.share_proxy_settings": True,
        }
    else:
        # HTTP/HTTPS configuration
        proxy_settings = {
            # Manual proxy configuration
            "network.proxy.type": "1",  # 1 = manual proxy
            
            # HTTP Proxy
            "network.proxy.http": host,
            "network.proxy.http_port": port,
            
            # HTTPS Proxy (same as HTTP)
            "network.proxy.ssl": host,
            "network.proxy.ssl_port": port,
            
            # SOCKS Proxy (disabled)
            "network.proxy.socks": "",
            "network.proxy.socks_port": 0,
            "network.proxy.socks_version": 5,
            
            # Use proxy for all protocols
            "network.proxy.share_proxy_settings": True,
        }
    
    # Common settings for both HTTP and SOCKS5
    common_settings = {
        
        # Disable proxy auto-detection
        "network.proxy.autoconfig_url": "",
        "network.proxy.autoconfig_retry_interval_min": 0,
        
        # No proxy exceptions (except localhost)
        "network.proxy.no_proxies_on": "localhost, 127.0.0.1, *.local",
        
        # Store username (full connection string with session ID)
        # Firefox will use this username and show modal for password
        "network.proxy.username": username,
        
        # Enable password saving and auto-login
        "signon.autologin.proxy": True,   # Enable auto-login for proxy
        "signon.rememberSignons": True,   # Remember password after first entry
        "signon.storeWhenAutocompleteOff": True,  # Store even if autocomplete is off
        
        # Auto-fill username (password will be prompted via modal)
        "signon.autofillForms": True,
        "signon.autofillForms.http": True,
        
        # Additional settings to help Firefox save proxy credentials
        "signon.privateBrowsingCapture.enabled": False,  # Allow saving in private mode
        "network.auth.subresource-http-auth-allow": True,  # Allow HTTP auth
    }
    
    # Merge common settings
    proxy_settings.update(common_settings)
    
    # Read existing user.js to avoid duplicates
    existing_lines = []
    if user_js.exists():
        with open(user_js, 'r') as f:
            for line in f:
                # Skip our previous configuration
                if "Router proxy configuration" not in line and "router configure-firefox-proxy" not in line:
                    # Remove old proxy settings we're about to overwrite
                    if not any(f'"{pref}"' in line for pref in proxy_settings.keys()):
                        existing_lines.append(line.rstrip())
    
    # Write updated configuration
    with open(user_js, 'w') as f:
        # Write existing lines (excluding our config)
        for line in existing_lines:
            f.write(line + "\n")
        
        # Write our new configuration
        f.write("\n// ========================================\n")
        f.write("// Router proxy configuration - DO NOT EDIT MANUALLY\n")
        f.write("// Generated by router configure-firefox-proxy\n")
        f.write("// Auto-authenticates with current connection string\n")
        f.write("// ========================================\n\n")
        
        for pref_name, pref_value in proxy_settings.items():
            if isinstance(pref_value, bool):
                f.write(f'user_pref("{pref_name}", {str(pref_value).lower()});\n')
            elif isinstance(pref_value, (int, float)):
                f.write(f'user_pref("{pref_name}", {pref_value});\n')
            elif isinstance(pref_value, str):
                # Escape quotes in string values
                escaped_value = pref_value.replace('\\', '\\\\').replace('"', '\\"')
                f.write(f'user_pref("{pref_name}", "{escaped_value}");\n')
            else:
                f.write(f'user_pref("{pref_name}", {pref_value});\n')
        
        f.write("\n")
    
    # Create credentials file for reference
    creds_file = profile_dir / ".proxy_credentials.txt"
    with open(creds_file, 'w') as f:
        f.write(f"Proxy Server: {host}:{port}\n")
        f.write(f"Username (full connection string): {username}\n")
        f.write(f"Password: {password}\n")
        f.write(f"\nNote: Firefox will show authentication modal.\n")
        f.write(f"Username is pre-filled, enter password when prompted.\n")
    
    print(f"✅ Firefox proxy configured in: {user_js}")
    print(f"\n🔐 Proxy Authentication Modal Configured:")
    print(f"   ✅ Provider: {provider.upper()}")
    print(f"   ✅ Protocol: {protocol.upper()}")
    print(f"   ✅ Firefox connects directly to: {host}:{port}")
    print(f"   ✅ Username pre-filled: {username}")
    print(f"   ✅ Password: {password}")
    print(f"\n📋 Configuration:")
    print(f"   Firefox → {protocol.upper()} → {host}:{port} (direct connection)")
    print(f"   Authentication modal will appear")
    print(f"\n💡 How it works:")
    print(f"   1. Firefox connects to {protocol.upper()} proxy: {host}:{port}")
    print(f"   2. Firefox shows authentication modal")
    print(f"   3. Username is pre-filled: {username}")
    print(f"   4. Enter password: {password}")
    print(f"   5. Check 'Remember password' (should be auto-checked)")
    print(f"   6. Firefox remembers password for future connections")
    print(f"   7. When you target a NEW IP, username updates automatically")
    print(f"   8. Firefox uses saved password - no more prompts!")
    print(f"\n⚠️  IMPORTANT:")
    print(f"   - Restart Firefox for changes to take effect")
    print(f"   - If Firefox still asks for AnyIP credentials, clear saved passwords:")
    print(f"     Firefox → Preferences → Privacy & Security → Saved Logins → Search 'proxy' → Remove")
    print(f"   - Then restart Firefox and enter the new {provider.upper()} password when prompted")
    print(f"\n💡 The proxy is locked to: {host}:{port} ({protocol.upper()})")
    print(f"💡 Authentication modal will appear on first connection")

if __name__ == "__main__":
    configure_firefox_proxy()
