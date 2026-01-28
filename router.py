#!/usr/bin/env python3
"""Worldwide Proxy Router CLI - Main entry point."""

import sys
import asyncio
import signal
import click
from pathlib import Path

from geo_router.utils.config import get_config
from geo_router.utils.logger import get_logger
from geo_router.utils.session_manager import SessionManager
from geo_router.utils.system_proxy import SystemProxyManager
from geo_router.utils.proxy_keeper import ProxyKeeper
from geo_router.integrations.anyip_client import AnyIPClient
from geo_router.integrations.abcproxy_client import ABCProxyClient
from geo_router.core.proxy_selector import ProxySelector
from geo_router.core.geolocation_engine import GeolocationEngine
from geo_router.core.connection_tester import ConnectionTester

logger = get_logger(__name__)


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """Worldwide Proxy Router - Route traffic through residential proxies."""
    pass


@cli.command()
@click.argument("ip_address")
@click.option(
    "--system-wide",
    is_flag=True,
    default=False,
    help="Configure system-wide proxy (requires admin on macOS)",
)
@click.option(
    "--keep-alive",
    is_flag=True,
    default=False,
    help="Keep proxy active and monitor session (runs in background)",
)
@click.option(
    "--provider",
    type=click.Choice(["anyip", "abcproxy"], case_sensitive=False),
    default="anyip",
    help="Proxy provider to use (default: anyip)",
)
def target(ip_address: str, system_wide: bool, keep_alive: bool, provider: str):
    """Target a specific IP address and connect to matching proxy."""
    asyncio.run(_target_async(ip_address, system_wide, keep_alive, provider))


async def _target_async(ip_address: str, system_wide: bool, keep_alive: bool, provider: str = "anyip"):
    """Async implementation of target command."""
    try:
        logger.info(f"Targeting IP: {ip_address} with provider: {provider}")

        # Load configuration
        config = get_config()
        router_dir = config.router_dir

        # Initialize proxy client based on provider
        provider_lower = provider.lower()
        if provider_lower == "abcproxy":
            if not config.abcproxy.is_configured():
                raise ValueError(
                    "ABCProxy is not configured. Please set ABCPROXY_USERNAME and ABCPROXY_PASSWORD in your .env file."
                )
            proxy_client = ABCProxyClient(config.abcproxy)
            provider_name = "ABCProxy"
        else:  # default to anyip
            proxy_client = AnyIPClient(config.anyip)
            provider_name = "AnyIP"
        
        click.echo(f"📡 Using provider: {provider_name}")
        
        proxy_selector = ProxySelector(proxy_client)
        session_manager = SessionManager(router_dir)
        system_proxy = SystemProxyManager()

        # Select proxy for target IP
        click.echo(f"🔍 Geolocating IP: {ip_address}")
        selected_proxy = await proxy_selector.select_proxy_for_ip(ip_address)

        # Get target and proxy locations for distance calculation
        target_location = selected_proxy.get("target_location", {})
        proxy_location = selected_proxy.get("test_result", {}).get("location", {})
        
        # Calculate distance if coordinates available
        distance_km = None
        if (target_location.get("latitude") and target_location.get("longitude") and
            proxy_location.get("latitude") and proxy_location.get("longitude")):
            from math import radians, sin, cos, sqrt, atan2
            lat1, lon1 = radians(target_location["latitude"]), radians(target_location["longitude"])
            lat2, lon2 = radians(proxy_location["latitude"]), radians(proxy_location["longitude"])
            dlat = lat2 - lat1
            dlon = lon2 - lon1
            a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
            c = 2 * atan2(sqrt(a), sqrt(1 - a))
            distance_km = 6371 * c  # Earth radius in km

        # Display target location
        click.echo(f"\n🎯 Target Location:")
        click.echo(f"   IP: {ip_address}")
        if target_location:
            click.echo(f"   City: {target_location.get('city', 'N/A')}")
            click.echo(f"   State: {target_location.get('state', 'N/A')}")
            click.echo(f"   Country: {target_location.get('country', 'N/A')} ({target_location.get('country_code', 'N/A')})")
            if target_location.get("latitude") and target_location.get("longitude"):
                click.echo(f"   Coordinates: {target_location['latitude']:.4f}, {target_location['longitude']:.4f}")

        # Display proxy location and distance
        click.echo(f"\n✅ Proxy Selected:")
        click.echo(f"   Location: {selected_proxy.get('city', 'N/A')}, {selected_proxy.get('state', 'N/A')}")
        click.echo(f"   Country: {selected_proxy.get('country_code', 'N/A')}")
        if proxy_location:
            proxy_city = proxy_location.get('city', selected_proxy.get('city', 'N/A'))
            proxy_state = proxy_location.get('state', selected_proxy.get('state', 'N/A'))
            if proxy_city != 'N/A' or proxy_state != 'N/A':
                click.echo(f"   Actual Location: {proxy_city}, {proxy_state}")
            if proxy_location.get("latitude") and proxy_location.get("longitude"):
                click.echo(f"   Coordinates: {proxy_location['latitude']:.4f}, {proxy_location['longitude']:.4f}")
        
        # Show distance if calculated
        if distance_km is not None:
            if distance_km < 10:
                proximity = "Very Close"
            elif distance_km < 50:
                proximity = "Close"
            elif distance_km < 100:
                proximity = "Nearby"
            elif distance_km < 500:
                proximity = "Moderate Distance"
            else:
                proximity = "Far"
            
            click.echo(f"   Distance from target: {distance_km:.1f} km ({proximity})")
        
        click.echo(f"   Match Score: {selected_proxy.get('score', 0):.2f}")
        click.echo(f"   IP: {selected_proxy['test_result'].get('ip_address', 'N/A')}")
        click.echo(f"   Latency: {selected_proxy['test_result'].get('latency', 0):.2f}ms")

        # Configure system proxy
        proxy_url = selected_proxy["connection_string"]
        click.echo(f"\n🔧 Configuring proxy...")

        # Set environment variables
        system_proxy.set_environment_variables(proxy_url)
        click.echo("   ✅ Environment variables set")

        # Configure system-wide if requested
        if system_wide:
            if system_proxy.configure(proxy_url):
                click.echo("   ✅ System-wide proxy configured")
            else:
                click.echo("   ⚠️  System-wide proxy configuration failed (check permissions)")

        # Save session
        session_manager.save_session(
            session_id=selected_proxy["session_id"],
            target_ip=ip_address,
            target_location=selected_proxy.get("target_location"),
            current_proxy={
                "connection_string": proxy_url,
                "ip_address": selected_proxy["test_result"].get("ip_address"),
                "location": selected_proxy["test_result"].get("location"),
            },
            status="active",
            provider=provider_name.lower(),
        )

        session_manager.save_active_proxy(selected_proxy)

        click.echo(f"\n🌍 Router is now ACTIVE")
        click.echo(f"📡 All traffic is routed through: {selected_proxy.get('country_code', 'N/A')}")
        
        # Display proxy connection info
        from urllib.parse import urlparse, unquote
        parsed = urlparse(proxy_url)
        username_full = unquote(parsed.username) if parsed.username else ""
        password_full = unquote(parsed.password) if parsed.password else ""
        
        click.echo(f"\n📋 Proxy Configuration:")
        click.echo(f"   Server: {parsed.hostname}")
        click.echo(f"   Port: {parsed.port}")
        click.echo(f"   Session ID: {selected_proxy['session_id']}")
        click.echo(f"   Username (full connection string): {username_full}")
        click.echo(f"   Password: {password_full}")
        
        # Start keep-alive monitor if requested
        if keep_alive:
            click.echo(f"\n🔄 Starting proxy keeper (monitoring session)...")
            import subprocess
            import os
            
            # Start keep-alive daemon as separate process
            daemon_script = Path(__file__).parent / "keep_alive_daemon.py"
            pid_file = router_dir / "keep_alive.pid"
            
            # Check if already running and kill it
            if pid_file.exists():
                try:
                    with open(pid_file, 'r') as f:
                        old_pid = int(f.read().strip())
                    # Check if process is still running
                    try:
                        os.kill(old_pid, 0)  # Check if process exists
                        # Process exists, kill it
                        try:
                            os.kill(old_pid, signal.SIGTERM)
                            import time
                            time.sleep(0.5)
                            # Force kill if still running
                            try:
                                os.kill(old_pid, 0)
                                os.kill(old_pid, signal.SIGKILL)
                            except OSError:
                                pass
                            click.echo(f"   ✅ Stopped previous keep-alive daemon (PID: {old_pid})")
                        except OSError:
                            pass
                    except OSError:
                        # Process doesn't exist, remove stale PID file
                        pass
                    # Remove PID file
                    pid_file.unlink()
                except Exception:
                    pass
            
            # Start daemon
            try:
                import sys
                import platform
                log_file = router_dir / "keep_alive.log"
                
                # Use nohup-like behavior: redirect to log file and detach
                # On macOS, we can't use os.setsid, so use start_new_session instead
                popen_kwargs = {
                    "stdout": open(log_file, 'a'),
                    "stderr": subprocess.STDOUT,
                    "stdin": subprocess.DEVNULL,
                    "start_new_session": True,  # Create new session (works on macOS)
                }
                
                # Only use preexec_fn on Linux (os.setsid not available on macOS)
                if platform.system() == "Linux" and hasattr(os, 'setsid'):
                    popen_kwargs["preexec_fn"] = os.setsid
                
                process = subprocess.Popen(
                    [sys.executable, str(daemon_script)],
                    **popen_kwargs
                )
                
                # Don't wait for process, let it run in background
                process.poll()  # Check if started (non-blocking)
                
                # Save PID
                with open(pid_file, 'w') as f:
                    f.write(str(process.pid))
                
                # Give it a moment to start
                import time
                time.sleep(0.5)
                
                # Verify it's still running
                if process.poll() is None:  # None means still running
                    click.echo(f"   ✅ Proxy keeper daemon started (PID: {process.pid})")
                    click.echo(f"   💡 Session will be monitored and kept active")
                    click.echo(f"   💡 Logs: {log_file}")
                    click.echo(f"   💡 Use 'router disconnect' or 'router keep-alive-status' to check")
                else:
                    click.echo(f"   ⚠️  Daemon started but exited immediately (check logs)")
                    click.echo(f"   💡 Logs: {log_file}")
            except Exception as e:
                logger.error(f"Failed to start keep-alive daemon: {e}", exc_info=True)
                click.echo(f"   ⚠️  Failed to start daemon: {e}")
                click.echo(f"   💡 Session is still saved and will persist")
                click.echo(f"   💡 You can manually start: python3 keep_alive_daemon.py")
        else:
            click.echo(f"\n💡 Tip: Use --keep-alive flag to monitor and maintain session")
        
        # Firefox will connect directly to proxy and show authentication modal
        click.echo(f"\n🌐 Firefox will show authentication modal for proxy...")
        
        # Display credentials info (FULL - not hidden)
        from urllib.parse import urlparse, unquote
        parsed_proxy = urlparse(proxy_url)
        username_full = unquote(parsed_proxy.username) if parsed_proxy.username else ""
        password_full = unquote(parsed_proxy.password) if parsed_proxy.password else ""
        
        click.echo(f"\n📋 Credentials for Firefox Authentication Modal (FULL):")
        click.echo(f"   Username (full connection string): {username_full}")
        click.echo(f"   Password: {password_full}")
        click.echo(f"   ✅ Username will be pre-filled in authentication modal")
        click.echo(f"   ✅ Enter password when Firefox shows authentication modal")
        click.echo(f"   ✅ Firefox will remember password after first entry")
        
        # Auto-configure Firefox with new proxy (automatic authentication)
        click.echo(f"\n🌐 Auto-configuring Firefox with automatic authentication...")
        try:
            import subprocess
            firefox_script = Path(__file__).parent / "scripts" / "configure_firefox_proxy.py"
            if firefox_script.exists():
                result = subprocess.run(
                    [sys.executable, str(firefox_script)],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                if result.returncode == 0:
                    # Extract key messages
                    output = result.stdout
                    if "✅ Firefox proxy configured" in output:
                        click.echo(f"   ✅ Firefox configured to connect directly to proxy")
                        click.echo(f"   ✅ Username pre-filled: {username_full[:60]}..." if len(username_full) > 60 else f"   ✅ Username pre-filled: {username_full}")
                        click.echo(f"   ✅ Authentication modal will appear on first connection")
                        click.echo(f"   💡 Enter password: {password_full} when prompted")
                        click.echo(f"   💡 Restart Firefox to apply changes")
                    else:
                        click.echo(f"   ⚠️  Firefox configuration may need manual setup")
                else:
                    click.echo(f"   ⚠️  Firefox auto-configuration skipped")
                    if result.stderr:
                        logger.debug(f"Firefox config error: {result.stderr}")
            else:
                click.echo(f"   ⚠️  Firefox configuration script not found")
        except Exception as e:
            logger.debug(f"Firefox auto-configuration error: {e}")
            click.echo(f"   ⚠️  Firefox auto-configuration failed (run 'router configure-firefox' manually)")
        
        # Display prominent connection info box
        click.echo(f"\n{'='*70}")
        click.echo(f"📋 FIREFOX CONNECTION INFO - COPY THESE VALUES")
        click.echo(f"{'='*70}")
        click.echo(f"\n🔗 COMPLETE PROXY URL (Copy this entire line):")
        click.echo(f"   {proxy_url}")
        click.echo(f"\n📋 For Firefox Manual Configuration:")
        click.echo(f"   Proxy Server: {parsed_proxy.hostname}")
        click.echo(f"   Port: {parsed_proxy.port}")
        click.echo(f"   Username: {username_full}")
        click.echo(f"   Password: {password_full}")
        click.echo(f"\n📝 Session ID:")
        click.echo(f"   {selected_proxy['session_id']}")
        click.echo(f"\n{'='*70}")
        click.echo(f"\n💡 Use 'router status' to check connection")
        click.echo(f"💡 Use 'router disconnect' to disconnect")
        click.echo(f"\n⚠️  IMPORTANT: If Firefox is on another machine, update Firefox with new username!")
        click.echo(f"   The username changed because the IP changed.")
        click.echo(f"   See UPDATE_FIREFOX_WHEN_IP_CHANGES.md for instructions.")
        click.echo(f"\n⚠️  IMPORTANT: If Firefox is on another machine, update Firefox with new username!")
        click.echo(f"   The username changed because the IP changed.")
        click.echo(f"   See UPDATE_FIREFOX_WHEN_IP_CHANGES.md for instructions.")

    except RuntimeError as e:
        error_msg = str(e)
        logger.error(f"Error in target command: {error_msg}", exc_info=True)
        click.echo(f"❌ Error: {error_msg}", err=True)
        
        # If it's a proxy connection error, provide troubleshooting tips
        if "No working proxies found" in error_msg or "All proxy tests failed" in error_msg:
            # Check if it's an authentication error (407)
            is_auth_error = "407" in error_msg or "Proxy Authentication Required" in error_msg or "your_password" in error_msg
            
            if is_auth_error:
                click.echo(f"\n🔐 AUTHENTICATION ERROR DETECTED:", err=True)
                click.echo(f"   The proxy is rejecting your credentials.", err=True)
                click.echo(f"\n   Common causes:", err=True)
                click.echo(f"   1. ❌ Password in .env file is still 'your_password' (placeholder)", err=True)
                click.echo(f"   2. ❌ Wrong username or password", err=True)
                click.echo(f"   3. ❌ Account suspended or expired", err=True)
                click.echo(f"\n   Fix:", err=True)
                click.echo(f"   1. Open your .env file:", err=True)
                click.echo(f"      nano .env", err=True)
                click.echo(f"   2. Replace 'your_password' with your actual AnyIP.io password", err=True)
                click.echo(f"   3. Make sure ANYIP_USERNAME matches your AnyIP.io username", err=True)
                click.echo(f"   4. Save and try again", err=True)
            else:
                click.echo(f"\n💡 Troubleshooting:", err=True)
                click.echo(f"   1. Check your internet connection", err=True)
                click.echo(f"   2. Verify AnyIP.io credentials in .env file", err=True)
                click.echo(f"   3. Check if AnyIP.io service is accessible", err=True)
                click.echo(f"   4. Try increasing timeout or testing manually:", err=True)
                click.echo(f"      python3 diagnose_proxy.py", err=True)
            
            if "errors" in error_msg.lower() or "failed" in error_msg.lower() and not is_auth_error:
                # Extract and show specific errors if available
                lines = error_msg.split('\n')
                if len(lines) > 1:
                    click.echo(f"\n   Detailed errors:", err=True)
                    for line in lines[1:]:
                        click.echo(f"     {line}", err=True)
        
        import sys
        sys.exit(1)
    except Exception as e:
        logger.error(f"Error in target command: {e}", exc_info=True)
        click.echo(f"❌ Error: {e}", err=True)
        import sys
        sys.exit(1)


@cli.command()
@click.argument("location")
@click.option(
    "--country",
    help="Country code (e.g., US, DE, FR)",
)
@click.option(
    "--system-wide",
    is_flag=True,
    default=False,
    help="Configure system-wide proxy (requires admin on macOS)",
)
@click.option(
    "--provider",
    type=click.Choice(["anyip", "abcproxy"], case_sensitive=False),
    default="anyip",
    help="Proxy provider to use (default: anyip)",
)
def connect(location: str, country: str, system_wide: bool, provider: str):
    """Connect to a specific location (city/country)."""
    asyncio.run(_connect_async(location, country, system_wide, provider))


async def _connect_async(location: str, country: str, system_wide: bool, provider: str = "anyip"):
    """Async implementation of connect command."""
    try:
        logger.info(f"Connecting to location: {location} with provider: {provider}")

        # Load configuration
        config = get_config()
        router_dir = config.router_dir

        # Initialize proxy client based on provider
        provider_lower = provider.lower()
        if provider_lower == "abcproxy":
            if not config.abcproxy.is_configured():
                raise ValueError(
                    "ABCProxy is not configured. Please set ABCPROXY_USERNAME and ABCPROXY_PASSWORD in your .env file."
                )
            proxy_client = ABCProxyClient(config.abcproxy)
            provider_name = "ABCProxy"
        else:  # default to anyip
            proxy_client = AnyIPClient(config.anyip)
            provider_name = "AnyIP"
        
        click.echo(f"📡 Using provider: {provider_name}")
        
        proxy_selector = ProxySelector(proxy_client)
        session_manager = SessionManager(router_dir)
        system_proxy = SystemProxyManager()

        # Parse location
        if country:
            country_code = country.upper()
            # Assume location is city or state
            parts = location.split(",")
            city = parts[0].strip() if len(parts) > 0 else ""
            state = parts[1].strip() if len(parts) > 1 else ""
        else:
            # Try to infer from location string
            # Simple heuristic: if it's a 2-letter code, treat as country
            if len(location) == 2:
                country_code = location.upper()
                city = ""
                state = ""
            else:
                # Assume it's a city/state, need country
                click.echo("❌ Please specify country code with --country")
                sys.exit(1)

        click.echo(f"🔍 Connecting to: {city or 'N/A'}, {state or 'N/A'}, {country_code}")

        # Select proxy
        selected_proxy = await proxy_selector.select_proxy_manual(
            country_code=country_code,
            city=city,
            state=state,
        )

        # Configure proxy
        proxy_url = selected_proxy["connection_string"]
        click.echo(f"\n🔧 Configuring proxy...")

        system_proxy.set_environment_variables(proxy_url)
        click.echo("   ✅ Environment variables set")

        if system_wide:
            if system_proxy.configure(proxy_url):
                click.echo("   ✅ System-wide proxy configured")
            else:
                click.echo("   ⚠️  System-wide proxy configuration failed")

        # Save session
        session_manager.save_session(
            session_id=selected_proxy["session_id"],
            target_location={
                "city": city,
                "state": state,
                "country_code": country_code,
            },
            current_proxy={
                "connection_string": proxy_url,
                "ip_address": selected_proxy["test_result"].get("ip_address"),
                "location": selected_proxy["test_result"].get("location"),
            },
            status="active",
            provider=provider_name.lower(),
        )

        session_manager.save_active_proxy(selected_proxy)

        click.echo(f"\n🌍 Router is now ACTIVE")
        click.echo(f"📡 Connected to: {country_code}")
        
        # Display prominent connection info box
        from urllib.parse import urlparse, unquote
        parsed_proxy = urlparse(proxy_url)
        username_full = unquote(parsed_proxy.username) if parsed_proxy.username else ""
        password_full = unquote(parsed_proxy.password) if parsed_proxy.password else ""
        
        click.echo(f"\n{'='*70}")
        click.echo(f"📋 FIREFOX CONNECTION INFO - COPY THESE VALUES")
        click.echo(f"{'='*70}")
        click.echo(f"\n🔗 COMPLETE PROXY URL (Copy this entire line):")
        click.echo(f"   {proxy_url}")
        click.echo(f"\n📋 For Firefox Manual Configuration:")
        click.echo(f"   Proxy Server: {parsed_proxy.hostname}")
        click.echo(f"   Port: {parsed_proxy.port}")
        click.echo(f"   Username: {username_full}")
        click.echo(f"   Password: {password_full}")
        click.echo(f"\n📝 Session ID:")
        click.echo(f"   {selected_proxy['session_id']}")
        click.echo(f"\n{'='*70}")
        click.echo(f"\n⚠️  IMPORTANT: If Firefox is on another machine, update Firefox with new username!")
        click.echo(f"   The username changed because the location changed.")
        click.echo(f"   See UPDATE_FIREFOX_WHEN_IP_CHANGES.md for instructions.")

    except Exception as e:
        logger.error(f"Error in connect command: {e}", exc_info=True)
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)


@cli.command()
def status():
    """Show current router status."""
    asyncio.run(_status_async())


async def _status_async():
    """Async implementation of status command."""
    try:
        config = get_config()
        router_dir = config.router_dir
        session_manager = SessionManager(router_dir)

        session = session_manager.load_session()
        active_proxy = session_manager.load_active_proxy()

        click.echo("🌍 Router Status")
        click.echo("═══════════════")

        if session and session.get("status") == "active":
            click.echo("✅ Status: ACTIVE")
            click.echo(f"📍 Session ID: {session.get('session_id', 'N/A')}")

            if session.get("target_ip"):
                click.echo(f"🎯 Target IP: {session.get('target_ip')}")

            target_location = session.get("target_location", {})
            if target_location:
                click.echo(f"📍 Target Location:")
                click.echo(f"   City: {target_location.get('city', 'N/A')}")
                click.echo(f"   State: {target_location.get('state', 'N/A')}")
                click.echo(f"   Country: {target_location.get('country', 'N/A')}")

            current_proxy = session.get("current_proxy", {})
            if current_proxy:
                click.echo(f"\n🔗 Current Proxy:")
                click.echo(f"   IP: {current_proxy.get('ip_address', 'N/A')}")
                proxy_location = current_proxy.get("location", {})
                if proxy_location:
                    click.echo(f"   Location: {proxy_location.get('city', 'N/A')}, {proxy_location.get('country', 'N/A')}")
                    
                    # Show distance if both target and proxy locations have coordinates
                    target_location = session.get("target_location", {})
                    if (target_location.get("latitude") and target_location.get("longitude") and
                        proxy_location.get("latitude") and proxy_location.get("longitude")):
                        from math import radians, sin, cos, sqrt, atan2
                        lat1, lon1 = radians(target_location["latitude"]), radians(target_location["longitude"])
                        lat2, lon2 = radians(proxy_location["latitude"]), radians(proxy_location["longitude"])
                        dlat = lat2 - lat1
                        dlon = lon2 - lon1
                        a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
                        c = 2 * atan2(sqrt(a), sqrt(1 - a))
                        distance_km = 6371 * c
                        
                        if distance_km < 10:
                            proximity = "Very Close"
                        elif distance_km < 50:
                            proximity = "Close"
                        elif distance_km < 100:
                            proximity = "Nearby"
                        elif distance_km < 500:
                            proximity = "Moderate Distance"
                        else:
                            proximity = "Far"
                        
                        click.echo(f"   Distance from target: {distance_km:.1f} km ({proximity})")

            click.echo(f"\n⏱️  Connected: {session.get('connected_at', 'N/A')}")
            if session.get("last_verified"):
                click.echo(f"   Last Verified: {session.get('last_verified', 'N/A')}")
            
            # Verify session is still working
            click.echo(f"\n🔍 Verifying connection...")
            connection_string = current_proxy.get("connection_string")
            if connection_string:
                tester = ConnectionTester()
                test_result = await tester.test_proxy(connection_string, timeout=10)
                if test_result.get("working"):
                    current_ip = test_result.get("ip_address")
                    stored_ip = current_proxy.get("ip_address")
                    if current_ip == stored_ip:
                        click.echo(f"   ✅ Connection working - IP unchanged: {current_ip}")
                    else:
                        click.echo(f"   ⚠️  IP changed: {stored_ip} → {current_ip} (possible rotation)")
                else:
                    click.echo(f"   ❌ Connection failed: {test_result.get('error', 'Unknown error')}")
        else:
            click.echo("❌ Status: INACTIVE")
            click.echo("   No active proxy connection")

    except Exception as e:
        logger.error(f"Error in status command: {e}", exc_info=True)
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)


@cli.command()
def disconnect():
    """Disconnect router and restore direct connection."""
    try:
        config = get_config()
        router_dir = config.router_dir
        session_manager = SessionManager(router_dir)
        system_proxy = SystemProxyManager()

        click.echo("🔄 Disconnecting router...")

        # Stop any running proxy keeper daemon
        pid_file = router_dir / "keep_alive.pid"
        if pid_file.exists():
            try:
                with open(pid_file, 'r') as f:
                    daemon_pid = int(f.read().strip())
                import os
                try:
                    os.kill(daemon_pid, signal.SIGTERM)
                    click.echo("   ✅ Keep-alive daemon stopped")
                except OSError:
                    click.echo("   ⚠️  Keep-alive daemon not running")
                pid_file.unlink()
            except Exception as e:
                logger.debug(f"Error stopping daemon: {e}")

        # Disconnect system proxy
        system_proxy.disconnect()
        click.echo("   ✅ System proxy disconnected")

        # Clear session
        session_manager.clear_session()
        click.echo("   ✅ Session cleared")

        click.echo("\n✅ Router disconnected")
        click.echo("📡 All traffic is now DIRECT (no proxy)")

    except Exception as e:
        logger.error(f"Error in disconnect command: {e}", exc_info=True)
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)


@cli.command()
def test():
    """Test current proxy connection."""
    asyncio.run(_test_async())


async def _test_async():
    """Async implementation of test command."""
    try:
        config = get_config()
        router_dir = config.router_dir
        session_manager = SessionManager(router_dir)

        session = session_manager.load_session()
        if not session or session.get("status") != "active":
            click.echo("❌ No active proxy connection")
            click.echo("   Use 'router target <IP>' or 'router connect <location>' first")
            sys.exit(1)

        current_proxy = session.get("current_proxy", {})
        connection_string = current_proxy.get("connection_string")

        if not connection_string:
            click.echo("❌ No proxy connection string found")
            sys.exit(1)

        click.echo("🔍 Testing proxy connection...")

        tester = ConnectionTester()
        test_result = await tester.test_proxy(connection_string)

        if test_result.get("working"):
            click.echo("✅ Connection working")
            click.echo(f"   IP: {test_result.get('ip_address', 'N/A')}")
            click.echo(f"   Latency: {test_result.get('latency', 0):.2f}ms")

            location = test_result.get("location")
            if location:
                click.echo(f"   Location: {location.get('city', 'N/A')}, {location.get('country', 'N/A')}")

            # Update last verified
            session_manager.update_last_verified()
        else:
            click.echo("❌ Connection failed")
            click.echo(f"   Error: {test_result.get('error', 'Unknown error')}")

    except Exception as e:
        logger.error(f"Error in test command: {e}", exc_info=True)
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)


@cli.command(name="configure-firefox")
def configure_firefox():
    """Configure Firefox to use the active proxy (locks proxy settings)."""
    try:
        # Check current session first
        config = get_config()
        router_dir = config.router_dir
        session_manager = SessionManager(router_dir)
        session = session_manager.load_session()
        
        if session:
            provider = session.get("provider", "anyip")
            click.echo(f"📡 Current session provider: {provider.upper()}")
            connection_string = session.get("current_proxy", {}).get("connection_string", "")
            if connection_string:
                from urllib.parse import urlparse
                parsed = urlparse(connection_string)
                click.echo(f"   Proxy server: {parsed.hostname}:{parsed.port}")
                if provider == "abcproxy" and "abcproxy" not in connection_string.lower():
                    click.echo("\n   ⚠️  WARNING: Provider mismatch detected!")
                    click.echo("   The session shows ABCProxy but connection string is for a different provider.")
                    click.echo("   Please re-run: router target <IP> --provider abcproxy")
                    click.echo("   Then run: router configure-firefox")
                    sys.exit(1)
                elif provider == "anyip" and "anyip" not in connection_string.lower():
                    click.echo("\n   ⚠️  WARNING: Provider mismatch detected!")
                    click.echo("   The session shows AnyIP but connection string is for a different provider.")
                    click.echo("   Please re-run: router target <IP> --provider anyip")
                    click.echo("   Then run: router configure-firefox")
                    sys.exit(1)
        else:
            click.echo("❌ No active session found.")
            click.echo("   Run: router target <IP> --provider <provider>")
            click.echo("   Then run: router configure-firefox")
            sys.exit(1)
        
        import subprocess
        script_path = Path(__file__).parent / "scripts" / "configure_firefox_proxy.py"
        
        if not script_path.exists():
            click.echo("❌ Firefox configuration script not found")
            sys.exit(1)
        
        click.echo("\n🔧 Configuring Firefox with current proxy settings...")
        result = subprocess.run(
            [sys.executable, str(script_path)],
            capture_output=True,
            text=True
        )
        
        click.echo(result.stdout)
        if result.stderr:
            click.echo(result.stderr, err=True)
        
        if result.returncode != 0:
            sys.exit(result.returncode)
        
        click.echo("\n💡 IMPORTANT: If Firefox still asks for old AnyIP credentials:")
        click.echo("   1. Firefox → Preferences → Privacy & Security → Saved Logins")
        click.echo("   2. Search for 'proxy' or 'anyip'")
        click.echo("   3. Remove all saved proxy passwords")
        click.echo("   4. Restart Firefox")
        click.echo("   5. Enter the new password when Firefox prompts")
            
    except Exception as e:
        logger.error(f"Error configuring Firefox: {e}", exc_info=True)
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.argument("ip_address")
def geolocate(ip_address: str):
    """Geolocate an IP address."""
    asyncio.run(_geolocate_async(ip_address))


async def _geolocate_async(ip_address: str):
    """Async implementation of geolocate command."""
    try:
        click.echo(f"🔍 Geolocating IP: {ip_address}")

        async with GeolocationEngine() as geo_engine:
            location = await geo_engine.geolocate(ip_address)

        click.echo(f"\n📍 Location Information:")
        click.echo(f"   IP: {location.ip}")
        click.echo(f"   City: {location.city or 'N/A'}")
        click.echo(f"   State: {location.state or 'N/A'}")
        click.echo(f"   Country: {location.country or 'N/A'} ({location.country_code or 'N/A'})")
        click.echo(f"   Coordinates: {location.latitude:.4f}, {location.longitude:.4f}")
        click.echo(f"   ISP: {location.isp or 'N/A'}")
        click.echo(f"   Timezone: {location.timezone or 'N/A'}")
        click.echo(f"   Postal Code: {location.postal_code or 'N/A'}")
        click.echo(f"   Confidence: {location.confidence:.2f}")
        click.echo(f"   Sources: {', '.join(location.sources) if location.sources else 'N/A'}")

    except Exception as e:
        logger.error(f"Error in geolocate command: {e}", exc_info=True)
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)


@cli.command(name="firefox-credentials")
def firefox_credentials():
    """Get current Firefox credentials for updating remote Firefox."""
    try:
        config = get_config()
        router_dir = config.router_dir
        session_manager = SessionManager(router_dir)

        session = session_manager.load_session()
        if not session or session.get("status") != "active":
            click.echo("❌ No active proxy connection")
            click.echo("   Use 'router target <IP>' or 'router connect <location>' first")
            return

        current_proxy = session.get("current_proxy", {})
        connection_string = current_proxy.get("connection_string")

        if not connection_string:
            click.echo("❌ No proxy connection string found")
            return

        from urllib.parse import urlparse, unquote
        parsed = urlparse(connection_string)
        username_full = unquote(parsed.username) if parsed.username else ""
        password_full = unquote(parsed.password) if parsed.password else ""

        click.echo("\n" + "="*70)
        click.echo("📋 FIREFOX CREDENTIALS - Copy to Update Firefox")
        click.echo("="*70)
        click.echo(f"\nProxy Server: {parsed.hostname}")
        click.echo(f"Port: {parsed.port}")
        click.echo(f"\nUsername (UPDATE THIS in Firefox):")
        click.echo(f"   {username_full}")
        click.echo(f"\nPassword (stays the same):")
        click.echo(f"   {password_full}")
        click.echo("\n" + "="*70)
        click.echo("\n💡 To update Firefox:")
        click.echo("   1. Go to: about:logins")
        click.echo("   2. Find proxy entry")
        click.echo("   3. Edit username → Paste new username above")
        click.echo("   4. Save and restart Firefox")
        click.echo("\n   Or see: UPDATE_FIREFOX_WHEN_IP_CHANGES.md")

    except Exception as e:
        logger.error(f"Error getting Firefox credentials: {e}", exc_info=True)
        click.echo(f"❌ Error: {e}", err=True)


@cli.command(name="keep-alive-status")
def keep_alive_status():
    """Check status of keep-alive daemon."""
    try:
        config = get_config()
        router_dir = config.router_dir
        pid_file = router_dir / "keep_alive.pid"
        log_file = router_dir / "keep_alive.log"

        click.echo("🔄 Keep-Alive Daemon Status")
        click.echo("═══════════════════════════")

        if not pid_file.exists():
            click.echo("❌ Keep-alive daemon not running")
            click.echo("   Use 'router target <IP> --keep-alive' to start")
            return

        try:
            with open(pid_file, 'r') as f:
                daemon_pid = int(f.read().strip())
            
            import os
            if os.path.exists(f"/proc/{daemon_pid}") or os.kill(daemon_pid, 0) == None:
                click.echo(f"✅ Keep-alive daemon running (PID: {daemon_pid})")
                if log_file.exists():
                    click.echo(f"   Log file: {log_file}")
                    # Show last few lines
                    try:
                        with open(log_file, 'r') as f:
                            lines = f.readlines()
                            if lines:
                                click.echo(f"   Last log entry:")
                                for line in lines[-3:]:
                                    click.echo(f"     {line.strip()}")
                    except Exception:
                        pass
            else:
                click.echo(f"⚠️  Keep-alive daemon PID file exists but process not running")
                click.echo(f"   Removing stale PID file...")
                pid_file.unlink()
        except OSError:
            click.echo(f"⚠️  Keep-alive daemon not running (stale PID file)")
            pid_file.unlink()
        except Exception as e:
            click.echo(f"❌ Error checking daemon status: {e}")

    except Exception as e:
        logger.error(f"Error in keep-alive-status command: {e}", exc_info=True)
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)


@cli.command(name="switch-provider")
@click.option(
    "--provider",
    type=click.Choice(["anyip", "abcproxy"], case_sensitive=False),
    required=True,
    help="Provider to switch to (anyip or abcproxy)",
)
@click.option(
    "--keep-alive",
    is_flag=True,
    default=False,
    help="Keep proxy active and monitor session (runs in background)",
)
def switch_provider(provider: str, keep_alive: bool):
    """Switch between AnyIP and ABCProxy providers using current session target."""
    asyncio.run(_switch_provider_async(provider, keep_alive))


async def _switch_provider_async(provider: str, keep_alive: bool):
    """Async implementation of switch-provider command."""
    try:
        config = get_config()
        router_dir = config.router_dir
        session_manager = SessionManager(router_dir)
        
        # Load current session
        session = session_manager.load_session()
        if not session or session.get("status") != "active":
            click.echo("❌ No active session found")
            click.echo("   Use 'router target <IP> --provider <provider>' first")
            sys.exit(1)
        
        current_provider = session.get("provider", "anyip")
        target_provider = provider.lower()
        
        if current_provider == target_provider:
            click.echo(f"ℹ️  Already using {target_provider.upper()} provider")
            click.echo("   No switch needed")
            return
        
        click.echo(f"🔄 Switching from {current_provider.upper()} to {target_provider.upper()}...")
        
        # Get target from current session
        target_ip = session.get("target_ip")
        target_location = session.get("target_location", {})
        
        if target_ip:
            # Re-target the same IP with new provider
            click.echo(f"   Re-targeting IP: {target_ip} with {target_provider.upper()}")
            await _target_async(target_ip, False, keep_alive, target_provider)
        elif target_location:
            # Re-connect to the same location with new provider
            country_code = target_location.get("country_code", "")
            city = target_location.get("city", "")
            state = target_location.get("state", "")
            
            if country_code:
                location_str = city if city else state if state else country_code
                click.echo(f"   Re-connecting to: {location_str}, {country_code} with {target_provider.upper()}")
                await _connect_async(location_str, country_code, False, target_provider)
            else:
                click.echo("❌ Cannot switch: No valid target location found in session")
                sys.exit(1)
        else:
            click.echo("❌ Cannot switch: No target IP or location found in session")
            click.echo("   Use 'router target <IP> --provider <provider>' or 'router connect <location> --provider <provider>'")
            sys.exit(1)
        
        click.echo(f"\n✅ Successfully switched to {target_provider.upper()} provider")
        
    except Exception as e:
        logger.error(f"Error in switch-provider command: {e}", exc_info=True)
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)


if __name__ == "__main__":
    cli()
