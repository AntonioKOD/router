#!/usr/bin/env python3
"""Diagnostic script to test AnyIP.io proxy connection and identify issues."""

import asyncio
import aiohttp
from geo_router.utils.config import get_config
from geo_router.integrations.anyip_client import AnyIPClient

async def test_connection_strings():
    """Test different connection string formats."""
    config = get_config()
    client = AnyIPClient(config.anyip)
    
    print("=" * 60)
    print("AnyIP.io Proxy Connection Diagnostics")
    print("=" * 60)
    
    # Test 1: Basic connection string (no pool)
    print("\n1. Testing basic connection (no pool)...")
    basic_conn = f"http://{config.anyip.username}:{config.anyip.password}@{config.anyip.proxy_server}:{config.anyip.port}"
    print(f"   Connection: {basic_conn[:50]}...")
    await test_proxy(basic_conn)
    
    # Test 2: With pool_usa
    print("\n2. Testing with pool_usa...")
    pool_conn = client.build_connection_string("US", session_id="test_session_123")
    print(f"   Connection: {pool_conn[:50]}...")
    await test_proxy(pool_conn)
    
    # Test 3: With pool_unitedstates
    print("\n3. Testing with pool_unitedstates...")
    try:
        # Try different pool name
        username_parts = [
            config.anyip.username,
            "pool_unitedstates",
            "type_residential",
            "test_session_123",
        ]
        from urllib.parse import quote
        username_encoded = quote(",".join(username_parts), safe="")
        password_encoded = quote(config.anyip.password, safe="")
        alt_conn = f"http://{username_encoded}:{password_encoded}@{config.anyip.proxy_server}:{config.anyip.port}"
        print(f"   Connection: {alt_conn[:50]}...")
        await test_proxy(alt_conn)
    except Exception as e:
        print(f"   Error: {e}")
    
    # Test 4: Direct connection without authentication
    print("\n4. Testing direct connection (no auth)...")
    direct_conn = f"http://{config.anyip.proxy_server}:{config.anyip.port}"
    print(f"   Connection: {direct_conn}")
    await test_proxy(direct_conn)
    
    # Test 5: Check if proxy server is reachable
    print("\n5. Testing proxy server connectivity...")
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=5)) as session:
            async with session.get(f"http://{config.anyip.proxy_server}:{config.anyip.port}") as resp:
                print(f"   Status: {resp.status}")
    except Exception as e:
        print(f"   Error: {e}")

async def test_proxy(connection_string: str):
    """Test a proxy connection."""
    test_urls = [
        "https://api.ipify.org?format=json",
        "http://httpbin.org/ip",
        "https://ipinfo.io/json",
    ]
    
    async with aiohttp.ClientSession(
        timeout=aiohttp.ClientTimeout(total=10)
    ) as session:
        for test_url in test_urls:
            try:
                print(f"   Trying: {test_url}")
                async with session.get(test_url, proxy=connection_string) as response:
                    if response.status == 200:
                        data = await response.text()
                        print(f"   ✅ SUCCESS! Status: {response.status}")
                        print(f"   Response: {data[:100]}")
                        return True
                    else:
                        print(f"   ❌ Status: {response.status}")
            except aiohttp.ClientProxyConnectionError as e:
                print(f"   ❌ Proxy connection error: {e}")
            except aiohttp.ClientConnectorError as e:
                print(f"   ❌ Connection error: {e}")
            except asyncio.TimeoutError:
                print(f"   ❌ Timeout")
            except Exception as e:
                print(f"   ❌ Error: {type(e).__name__}: {e}")
    
    return False

if __name__ == "__main__":
    print("\nRunning diagnostics...\n")
    asyncio.run(test_connection_strings())
    print("\n" + "=" * 60)
    print("Diagnostics complete!")
    print("=" * 60)
    print("\nNext steps:")
    print("1. Check AnyIP.io dashboard for correct pool names")
    print("2. Verify credentials are correct")
    print("3. Check AnyIP.io documentation for connection string format")
    print("4. Consider trying alternative proxy services (see ALTERNATIVE_PROXY_SERVICES.md)")



