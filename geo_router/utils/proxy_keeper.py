"""Proxy session keeper to maintain active connection and prevent rotation."""

import asyncio
import time
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime, timedelta

from geo_router.utils.session_manager import SessionManager
from geo_router.core.connection_tester import ConnectionTester
from geo_router.utils.logger import get_logger
from geo_router.utils.config import get_config
from geo_router.integrations.anyip_client import AnyIPClient
from geo_router.core.proxy_selector import ProxySelector

logger = get_logger(__name__)


class ProxyKeeper:
    """Keep proxy session active and prevent rotation."""

    def __init__(self, router_dir: Optional[Path] = None):
        """
        Initialize proxy keeper.

        Args:
            router_dir: Router directory for session files
        """
        config = get_config(router_dir=router_dir)
        self.router_dir = config.router_dir
        self.session_manager = SessionManager(self.router_dir)
        self.logger = logger
        self.is_running = False
        self.check_interval = 180  # Check every 3 minutes (more frequent)
        self.keep_alive_interval = 300  # Keep-alive request every 5 minutes (more frequent)

    async def verify_session(self) -> bool:
        """
        Verify current session is still active and working.

        Returns:
            True if session is active and working, False otherwise
        """
        session = self.session_manager.load_session()
        if not session or session.get("status") != "active":
            self.logger.warning("No active session found")
            return False

        current_proxy = session.get("current_proxy", {})
        connection_string = current_proxy.get("connection_string")
        
        if not connection_string:
            self.logger.warning("No connection string in session")
            return False

        # Test the connection
        tester = ConnectionTester()
        try:
            test_result = await tester.test_proxy(connection_string, timeout=10)
            
            if test_result.get("working"):
                # Update last verified timestamp
                self.session_manager.update_last_verified()
                
                # Check if IP changed (rotation detection)
                current_ip = test_result.get("ip_address")
                stored_ip = current_proxy.get("ip_address")
                
                if current_ip and stored_ip and current_ip != stored_ip:
                    self.logger.warning(
                        f"IP changed from {stored_ip} to {current_ip} - possible rotation"
                    )
                    # Update stored IP
                    current_proxy["ip_address"] = current_ip
                    self.session_manager.save_session(
                        session_id=session.get("session_id"),
                        target_ip=session.get("target_ip"),
                        target_location=session.get("target_location"),
                        current_proxy=current_proxy,
                        status="active",
                    )
                
                self.logger.info(f"Session verified: IP={current_ip}, Latency={test_result.get('latency', 0):.2f}ms")
                return True
            else:
                self.logger.error(f"Session verification failed: {test_result.get('error', 'Unknown error')}")
                return False
        except Exception as e:
            self.logger.error(f"Error verifying session: {e}")
            return False

    async def keep_alive(self):
        """Send keep-alive request through proxy to maintain session."""
        session = self.session_manager.load_session()
        if not session or session.get("status") != "active":
            return

        current_proxy = session.get("current_proxy", {})
        connection_string = current_proxy.get("connection_string")
        
        if not connection_string:
            return

        try:
            import aiohttp
            async with aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=10)
            ) as http_session:
                # Simple keep-alive request
                async with http_session.get(
                    "https://api.ipify.org?format=json",
                    proxy=connection_string
                ) as response:
                    if response.status == 200:
                        self.logger.debug("Keep-alive request successful")
                    else:
                        self.logger.warning(f"Keep-alive request failed: {response.status}")
        except Exception as e:
            self.logger.debug(f"Keep-alive request error: {e}")

    async def reconnect_if_needed(self) -> bool:
        """
        Reconnect if session is lost or not working.

        Returns:
            True if reconnected, False otherwise
        """
        session = self.session_manager.load_session()
        if not session or session.get("status") != "active":
            return False

        # Try to verify session
        is_working = await self.verify_session()
        
        if not is_working:
            self.logger.warning("Session not working, attempting to reconnect...")
            
            # Get target location from session
            target_location = session.get("target_location")
            target_ip = session.get("target_ip")
            
            if not target_location and not target_ip:
                self.logger.error("Cannot reconnect: no target location or IP in session")
                return False

            # Reconnect using stored session ID to maintain same IP
            config = get_config(router_dir=self.router_dir)
            anyip_client = AnyIPClient(config.anyip)
            proxy_selector = ProxySelector(anyip_client)
            
            try:
                if target_ip:
                    # Reconnect to same IP
                    selected_proxy = await proxy_selector.select_proxy_for_ip(target_ip)
                elif target_location:
                    # Reconnect to same location
                    from geo_router.core.geolocation_engine import LocationData
                    location = LocationData(**target_location)
                    stored_session_id = session.get("session_id", "").replace("session_", "")
                    selected_proxy = await proxy_selector.select_proxy_for_location(
                        location,
                        session_id=stored_session_id,
                    )
                else:
                    return False

                # Update session with new connection
                self.session_manager.save_session(
                    session_id=selected_proxy["session_id"],
                    target_ip=target_ip,
                    target_location=target_location,
                    current_proxy={
                        "connection_string": selected_proxy["connection_string"],
                        "ip_address": selected_proxy["test_result"].get("ip_address"),
                        "location": selected_proxy["test_result"].get("location"),
                    },
                    status="active",
                )

                self.logger.info("Successfully reconnected")
                return True
            except Exception as e:
                self.logger.error(f"Reconnection failed: {e}")
                return False

        return True

    async def monitor_loop(self):
        """Main monitoring loop to keep proxy active."""
        self.is_running = True
        last_keep_alive = time.time()
        
        self.logger.info("Proxy keeper started - monitoring session...")
        
        while self.is_running:
            try:
                # Check if session is still active
                session = self.session_manager.load_session()
                if not session or session.get("status") != "active":
                    self.logger.warning("Session is not active, stopping monitor")
                    break

                # Verify session periodically
                is_working = await self.verify_session()
                
                if not is_working:
                    # Try to reconnect
                    reconnected = await self.reconnect_if_needed()
                    if not reconnected:
                        self.logger.error("Failed to reconnect, stopping monitor")
                        break

                # Send keep-alive request periodically
                current_time = time.time()
                if current_time - last_keep_alive >= self.keep_alive_interval:
                    await self.keep_alive()
                    last_keep_alive = current_time

                # Wait before next check
                await asyncio.sleep(self.check_interval)

            except asyncio.CancelledError:
                self.logger.info("Monitor loop cancelled")
                break
            except Exception as e:
                self.logger.error(f"Error in monitor loop: {e}")
                await asyncio.sleep(self.check_interval)

        self.is_running = False
        self.logger.info("Proxy keeper stopped")

    def stop(self):
        """Stop the monitoring loop."""
        self.is_running = False
        self.logger.info("Stopping proxy keeper...")


async def keep_proxy_active(router_dir: Optional[Path] = None):
    """
    Keep proxy active by monitoring and maintaining session.

    Args:
        router_dir: Router directory for session files
    """
    keeper = ProxyKeeper(router_dir=router_dir)
    await keeper.monitor_loop()

