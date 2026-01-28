#!/usr/bin/env python3
"""Comprehensive ABCProxy diagnostic to identify the exact issue."""

import asyncio
import aiohttp
import os
from urllib.parse import quote
from geo_router.utils.config import get_config

async def test_connection(description, connection_string):
    """Test a single connection string."""
    print(f"\n{'='*70}")
    print(f"TEST: {description}")
    print(f"{'='*70}")
    print(f"Connection: {connection_string[:100]}...")
    
    try:
        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30)
        ) as session:
            test_urls = [
                "http://httpbin.org/ip",  # HTTP (not HTTPS) - simpler
                "https://api.ipify.org?format=json",
            ]
            
            for test_url in test_urls:
                try:
                    print(f"  Trying: {test_url}")
                    async with session.get(test_url, proxy=connection_string) as response:
                        if response.status == 200:
                            data = await response.text() if 'httpbin' in test_url else await response.json()
                            print(f"  ✅ SUCCESS! Response: {str(data)[:200]}")
                            return True
                        else:
                            print(f"  ❌ HTTP {response.status}")
                            # Try to read error
                            try:
                                error_text = await response.text()
                                print(f"  Error: {error_text[:200]}")
                            except:
                                pass
                except aiohttp.ClientProxyConnectionError as e:
                    print(f"  ❌ Proxy connection error: {str(e)[:150]}")
                except aiohttp.ClientConnectorError as e:
                    print(f"  ❌ Connection error: {str(e)[:150]}")
                except asyncio.TimeoutError:
                    print(f"  ❌ Timeout (>30s)")
                except Exception as e:
                    print(f"  ❌ Error: {type(e).__name__}: {str(e)[:150]}")
            
            return False
    except Exception as e:
        print(f"  ❌ Fatal error: {type(e).__name__}: {str(e)[:150]}")
        return False

async def comprehensive_test():
    """Run comprehensive tests."""
    config = get_config()
    
    if not config.abcproxy.is_configured():
        print("❌ ABCProxy not configured")
        return
    
    print("="*70)
    print("COMPREHENSIVE ABCProxy Diagnostic")
    print("="*70)
    print(f"\nCurrent Configuration:")
    print(f"  Username: {config.abcproxy.username}")
    print(f"  Password: {'*' * len(config.abcproxy.password) if config.abcproxy.password else 'NOT SET'}")
    print(f"  Server: {config.abcproxy.proxy_server}")
    print(f"  Port: {config.abcproxy.port}")
    
    # Extract base account
    if "-zone-" in config.abcproxy.username:
        base_account = config.abcproxy.username.split("-zone-")[0]
    else:
        base_account = config.abcproxy.username
    
    print(f"\n  Base Account: {base_account}")
    
    username_encoded = quote(config.abcproxy.username, safe="")
    password_encoded = quote(config.abcproxy.password, safe="")
    
    # Test 1: Current username as-is
    conn1 = f"http://{username_encoded}:{password_encoded}@{config.abcproxy.proxy_server}:{config.abcproxy.port}"
    await test_connection("Current username as-is", conn1)
    
    # Test 2: Base account + zone-abc (no location)
    base_abc = f"{base_account}-zone-abc"
    base_abc_encoded = quote(base_abc, safe="")
    conn2 = f"http://{base_abc_encoded}:{password_encoded}@{config.abcproxy.proxy_server}:{config.abcproxy.port}"
    await test_connection("Base account + zone-abc (no location)", conn2)
    
    # Test 3: Base account + zone-abc + region-us
    base_abc_region = f"{base_account}-zone-abc-region-us"
    base_abc_region_encoded = quote(base_abc_region, safe="")
    conn3 = f"http://{base_abc_region_encoded}:{password_encoded}@{config.abcproxy.proxy_server}:{config.abcproxy.port}"
    await test_connection("Base account + zone-abc + region-us", conn3)
    
    # Test 4: Just base account (no zone)
    base_only_encoded = quote(base_account, safe="")
    conn4 = f"http://{base_only_encoded}:{password_encoded}@{config.abcproxy.proxy_server}:{config.abcproxy.port}"
    await test_connection("Just base account (no zone)", conn4)
    
    # Test 5: Try SOCKS5 instead of HTTP
    conn5 = f"socks5://{base_abc_region_encoded}:{password_encoded}@{config.abcproxy.proxy_server}:{config.abcproxy.port}"
    await test_connection("SOCKS5 protocol (base + zone-abc + region-us)", conn5)
    
    # Test 6: Try default proxy server
    if config.abcproxy.proxy_server != "proxy.abcproxy.com":
        default_conn = f"http://{base_abc_region_encoded}:{password_encoded}@proxy.abcproxy.com:4951"
        await test_connection("Default server (proxy.abcproxy.com:4951)", default_conn)
    
    # Test 7: Try different port (if not already 4951)
    if config.abcproxy.port != 4951:
        alt_port_conn = f"http://{base_abc_region_encoded}:{password_encoded}@{config.abcproxy.proxy_server}:4951"
        await test_connection(f"Different port (4951 instead of {config.abcproxy.port})", alt_port_conn)
    
    print("\n" + "="*70)
    print("DIAGNOSTIC SUMMARY")
    print("="*70)
    print("\nIf ALL tests failed with 'Connection reset':")
    print("  1. ❌ Account credentials might be incorrect")
    print("  2. ❌ Account might be suspended or inactive")
    print("  3. ❌ Account might not support API/programmatic access")
    print("  4. ❌ Proxy server address might be wrong")
    print("  5. ❌ Account might require different authentication method")
    print("\nNext steps:")
    print("  1. Contact ABCProxy support with:")
    print(f"     - Account: {base_account}")
    print(f"     - Proxy server: {config.abcproxy.proxy_server}:{config.abcproxy.port}")
    print(f"     - Error: Connection reset by peer")
    print("  2. Ask them:")
    print("     - Is the account active?")
    print("     - What is the correct proxy server address?")
    print("     - What is the correct username format for API connections?")
    print("     - Does the account support programmatic access?")
    print("     - Is there IP whitelisting or other restrictions?")

if __name__ == "__main__":
    asyncio.run(comprehensive_test())
