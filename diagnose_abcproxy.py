#!/usr/bin/env python3
"""Diagnostic script to test ABCProxy connection and identify the correct format."""

import asyncio
import os
import aiohttp
from geo_router.utils.config import get_config
from geo_router.integrations.abcproxy_client import ABCProxyClient
from urllib.parse import quote

async def test_proxy(connection_string: str, description: str):
    """Test a proxy connection string."""
    print(f"\n{description}")
    print(f"   Full Connection String: {connection_string}")
    
    try:
        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=15)
        ) as session:
            test_urls = [
                "https://api.ipify.org?format=json",
                "https://ipinfo.io/json",
            ]
            
            for test_url in test_urls:
                try:
                    async with session.get(test_url, proxy=connection_string) as response:
                        if response.status == 200:
                            data = await response.json()
                            ip = data.get("ip") or data.get("query", "")
                            location = data.get("city", "") + ", " + data.get("region", "") + ", " + data.get("country", "")
                            print(f"   ✅ SUCCESS! IP: {ip}, Location: {location}")
                            return True
                        else:
                            print(f"   ❌ HTTP {response.status} from {test_url}")
                            # Try to get error details
                            try:
                                error_text = await response.text()
                                print(f"   Error details: {error_text[:200]}")
                            except:
                                pass
                except Exception as e:
                    error_msg = str(e)
                    print(f"   ⚠️  Error with {test_url}: {error_msg}")
                    continue
            
            print(f"   ❌ All test URLs failed")
            return False
    except Exception as e:
        print(f"   ❌ Connection error: {str(e)}")
        return False

async def test_connection_strings():
    """Test different ABCProxy connection string formats."""
    config = get_config()
    
    if not config.abcproxy.is_configured():
        print("❌ ABCProxy is not configured. Please set ABCPROXY_USERNAME and ABCPROXY_PASSWORD in .env")
        return
    
    print("=" * 70)
    print("ABCProxy Connection Diagnostics")
    print("=" * 70)
    print(f"\nUsername: {config.abcproxy.username}")
    print(f"Server: {config.abcproxy.proxy_server}:{config.abcproxy.port}")
    print(f"\n⚠️  IMPORTANT: If you have an account-specific proxy server,")
    print(f"   make sure ABPROXY_PROXY_SERVER is set in .env file.")
    print(f"   Example: ABCPROXY_PROXY_SERVER=57b2c51da2f87012.abcproxy.vip:7980")
    
    client = ABCProxyClient(config.abcproxy)
    
    # Test 0: Try with account-specific server if provided via env
    account_specific_server = os.getenv("ABCPROXY_PROXY_SERVER")
    if account_specific_server and account_specific_server != config.abcproxy.proxy_server:
        print("\n" + "=" * 70)
        print("TEST 0: Testing with account-specific server from env")
        print("=" * 70)
        # Parse server:port if provided
        if ":" in account_specific_server:
            server, port = account_specific_server.rsplit(":", 1)
            port = int(port)
        else:
            server = account_specific_server
            port = int(os.getenv("ABCPROXY_PORT", "4951"))
        
        username_encoded = quote(config.abcproxy.username, safe="")
        password_encoded = quote(config.abcproxy.password, safe="")
        account_conn = f"http://{username_encoded}:{password_encoded}@{server}:{port}"
        await test_proxy(account_conn, f"Using account-specific server: {server}:{port}")
    
    # Test 1: Use username EXACTLY as-is from .env (no modifications)
    print("\n" + "=" * 70)
    print("TEST 1: Username AS-IS from .env (no modifications)")
    print("=" * 70)
    username_encoded = quote(config.abcproxy.username, safe="")
    password_encoded = quote(config.abcproxy.password, safe="")
    basic_conn = f"http://{username_encoded}:{password_encoded}@{config.abcproxy.proxy_server}:{config.abcproxy.port}"
    await test_proxy(basic_conn, "Username exactly as provided in .env")
    
    # Test 1b: Try with account-specific server if different
    if config.abcproxy.proxy_server != "proxy.abcproxy.com" or config.abcproxy.port != 4951:
        print("\n" + "=" * 70)
        print("TEST 1b: Testing with account-specific server")
        print("=" * 70)
        await test_proxy(basic_conn, "Using account-specific server from config")
    
    # Test 2: With country in username - USERNAME-COUNTRY:PASSWORD
    print("\n" + "=" * 70)
    print("TEST 2: With country (USERNAME-COUNTRY:PASSWORD)")
    print("=" * 70)
    username_with_country = f"{config.abcproxy.username}-US"
    username_encoded = quote(username_with_country, safe="")
    country_conn = f"http://{username_encoded}:{password_encoded}@{config.abcproxy.proxy_server}:{config.abcproxy.port}"
    await test_proxy(country_conn, "With country code (US)")
    
    # Test 3: Using client's build_connection_string with country
    print("\n" + "=" * 70)
    print("TEST 3: Using client.build_connection_string (with country)")
    print("=" * 70)
    client_conn = client.build_connection_string(country_code="US")
    await test_proxy(client_conn, "Client method with country")
    
    # Test 4: Using client's build_connection_string without country
    print("\n" + "=" * 70)
    print("TEST 4: Using client.build_connection_string (no country)")
    print("=" * 70)
    client_basic_conn = client.build_connection_string(country_code="")
    await test_proxy(client_basic_conn, "Client method without country")
    
    # Test 5: Try extracting base account and rebuilding with zone-abc
    print("\n" + "=" * 70)
    print("TEST 5: Extract base account, rebuild with zone-abc")
    print("=" * 70)
    # Extract just the account name (before first -zone-)
    if "-zone-" in config.abcproxy.username:
        base_account = config.abcproxy.username.split("-zone-")[0]
        print(f"   Extracted base account: {base_account}")
        
        # Test 5a: Just base account with zone-abc (no location)
        print("\n   TEST 5a: Base account + zone-abc (no location)")
        simple_username = f"{base_account}-zone-abc"
        simple_encoded = quote(simple_username, safe="")
        simple_conn = f"http://{simple_encoded}:{password_encoded}@{config.abcproxy.proxy_server}:{config.abcproxy.port}"
        await test_proxy(simple_conn, "Base account + zone-abc (no location)")
        
        # Test 5b: Base account + zone-abc + region-us
        print("\n   TEST 5b: Base account + zone-abc + region-us")
        rebuilt_username = f"{base_account}-zone-abc-region-us"
        rebuilt_encoded = quote(rebuilt_username, safe="")
        rebuilt_conn = f"http://{rebuilt_encoded}:{password_encoded}@{config.abcproxy.proxy_server}:{config.abcproxy.port}"
        await test_proxy(rebuilt_conn, "Base account + zone-abc + region-us")
        
        # Test 5c: Just base account (no zone at all)
        print("\n   TEST 5c: Just base account (no zone)")
        base_only_encoded = quote(base_account, safe="")
        base_only_conn = f"http://{base_only_encoded}:{password_encoded}@{config.abcproxy.proxy_server}:{config.abcproxy.port}"
        await test_proxy(base_only_conn, "Just base account (no zone parameters)")
    
    # Test 6: Try without URL encoding (unlikely but worth testing)
    print("\n" + "=" * 70)
    print("TEST 6: Without URL encoding")
    print("=" * 70)
    no_encode_conn = f"http://{config.abcproxy.username}:{config.abcproxy.password}@{config.abcproxy.proxy_server}:{config.abcproxy.port}"
    await test_proxy(no_encode_conn, "Username/password without URL encoding")
    
    print("\n" + "=" * 70)
    print("Diagnostics Complete")
    print("=" * 70)
    print("\n💡 If all tests failed:")
    print("   1. Check if your IP needs to be whitelisted in ABCProxy dashboard")
    print("   2. Verify your credentials are correct")
    print("   3. Check if your ABCProxy plan supports location targeting")
    print("   4. Contact ABCProxy support for the exact connection string format")

if __name__ == "__main__":
    asyncio.run(test_connection_strings())
