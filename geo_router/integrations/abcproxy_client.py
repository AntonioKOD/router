"""ABCProxy API client for proxy connection management."""

import asyncio
import hashlib
import aiohttp
from typing import Optional, Dict, Any
from urllib.parse import quote

from geo_router.utils.config import ABCProxyConfig
from geo_router.utils.logger import get_logger

logger = get_logger(__name__)


class ABCProxyClient:
    """Client for ABCProxy residential proxy service."""

    def __init__(self, config: ABCProxyConfig):
        """
        Initialize ABCProxy client.

        Args:
            config: ABCProxy configuration
        """
        self.config = config
        self.logger = logger

    def _generate_session_id(self, country_code: str, city: str = "", state: str = "") -> str:
        """
        Generate a deterministic session ID based on location.

        Args:
            country_code: Country code (e.g., "US")
            city: City name (optional)
            state: State/region name (optional)

        Returns:
            Session ID string
        """
        # Create a hash from location components
        location_str = f"{country_code}_{state}_{city}".lower().replace(" ", "_")
        # Use a short hash to keep session ID reasonable length
        hash_obj = hashlib.md5(location_str.encode())
        hash_hex = hash_obj.hexdigest()[:8]

        # Format: {country}_{state}_{city}_{hash}
        parts = [country_code.lower()]
        if state:
            parts.append(state.lower().replace(" ", "_")[:10])
        if city:
            parts.append(city.lower().replace(" ", "_")[:10])
        parts.append(hash_hex)

        session_id = "_".join(parts)
        return session_id

    def _normalize_location_name(self, name: str) -> str:
        """
        Normalize location name for ABCProxy format.
        
        ABCProxy uses lowercase, with spaces removed.
        Example: "New York" -> "newyork", "California" -> "california"
        
        Args:
            name: Location name
            
        Returns:
            Normalized name (lowercase, no spaces)
        """
        if not name:
            return ""
        # Convert to lowercase, remove spaces and special chars
        normalized = name.lower().strip()
        # Remove spaces, dashes, underscores (ABCProxy uses no separators)
        normalized = normalized.replace(" ", "").replace("-", "").replace("_", "")
        return normalized

    def build_connection_string(
        self,
        country_code: str = "",
        city: str = "",
        state: str = "",
        session_id: Optional[str] = None,
        protocol: str = "http",
        session_time: Optional[int] = None,
    ) -> str:
        """
        Build ABCProxy connection string.
        
        ABCProxy format:
        - Basic: [account]-zone-abc:[password]
        - With region: [account]-zone-abc-region-{country}:[password]
        - With state: [account]-zone-abc-region-{country}-{state}:[password]
        - With city: [account]-zone-abc-region-{country}-{state}-city-{city}:[password]
        - With session: [account]-zone-abc-region-{country}-{state}-city-{city}-session-{id}:[password]
        - With session time: ...-session-{id}-SessTime-{minutes}:[password]
        
        Args:
            country_code: Country code (e.g., "US") - ISO 3166-1 alpha-2 (optional)
            city: City name (optional)
            state: State/region name (optional)
            session_id: Custom session ID (optional, default 5 minutes if not specified)
            protocol: Protocol ("http" or "socks5")
            session_time: Session duration in minutes (optional, max 120, requires session_id)

        Returns:
            Connection string
        """
        # Handle username format
        # Username might be:
        # 1. Just account name: "abc5617084_pi4b"
        # 2. Full format from dashboard: "abc5617084_pi4b-zone-duration-region-US-session-xxx-sessTime-xxx"
        username_input = self.config.username
        
        # Check if username already has zone parameters
        if "-zone-" in username_input:
            # Username already has full format from dashboard
            # Extract account and zone type
            parts = username_input.split("-zone-", 1)
            base_account = parts[0]  # e.g., "abc5617084_pi4b"
            existing_zone_part = parts[1] if len(parts) > 1 else ""
            
            # Extract zone type (first part after "zone-")
            zone_parts = existing_zone_part.split("-") if existing_zone_part else []
            zone_type = zone_parts[0] if zone_parts else "abc"  # e.g., "duration" or "abc"
            
            # Check if location targeting is requested
            if country_code:
                # Check if existing region matches target (case-insensitive)
                existing_region_match = False
                if "region-" in existing_zone_part:
                    # Extract existing region from username
                    region_idx = existing_zone_part.find("region-")
                    if region_idx >= 0:
                        region_part = existing_zone_part[region_idx + len("region-"):]
                        # Get region code (everything until next dash or end)
                        existing_region = region_part.split("-")[0].upper()
                        if existing_region == country_code.upper():
                            # Region matches - ALWAYS use username as-is (zone-duration format works!)
                            # Even if city/state are specified, use as-is because rebuilding might fail
                            username = username_input
                            self.logger.info(f"Region matches target ({country_code}), using username as-is from dashboard (zone-duration format)")
                            self.logger.debug(f"Using username as-is: {username[:100]}...")
                            existing_region_match = True
                
                if not existing_region_match:
                    # Need to modify location - preserve original zone type (zone-duration)
                    # Don't change to zone-abc - keep the original zone type
                    self.logger.info(f"Rebuilding username with original zone type '{zone_type}' for new location")
                    
                    username_parts = [base_account, f"zone-{zone_type}"]  # Keep original zone type
                    
                    country_lower = country_code.lower()
                    username_parts.append(f"region-{country_lower}")
                    
                    # Add state if provided
                    if state:
                        state_normalized = self._normalize_location_name(state)
                        username_parts.append(state_normalized)
                        
                        # Add city if provided
                        if city:
                            city_normalized = self._normalize_location_name(city)
                            username_parts.append(f"city-{city_normalized}")
                    
                    # Generate session ID for new location
                    if session_id is None:
                        session_id = self._generate_session_id(country_code, city, state)
                    username_parts.append(f"session-{session_id}")
                    
                    # Preserve original session time if it exists, or use provided/default
                    if session_time is not None:
                        session_time = min(120, max(1, session_time))
                        username_parts.append(f"SessTime-{session_time}")
                    elif "sessTime-" in existing_zone_part.lower() or "SessTime-" in existing_zone_part:
                        # Extract and preserve original session time
                        import re
                        sess_time_match = re.search(r'(?i)sessTime-(\d+)', existing_zone_part)
                        if sess_time_match:
                            orig_time = int(sess_time_match.group(1))
                            # Keep original time (don't clamp if it's > 120, it might be valid for zone-duration)
                            username_parts.append(f"SessTime-{orig_time}")
                    
                    username = "-".join(username_parts)
                    self.logger.debug(f"Modified username for location targeting: {username[:100]}...")
            else:
                # No location change requested - use username as-is from dashboard
                username = username_input
                self.logger.debug(f"Using username as-is from dashboard: {username[:100]}...")
        else:
            # Username is just account name - build from scratch
            username_parts = [username_input, "zone-abc"]
            
            # Add region (country) if provided
            if country_code:
                country_lower = country_code.lower()
                username_parts.append(f"region-{country_lower}")
                
                # Add state if provided
                if state:
                    state_normalized = self._normalize_location_name(state)
                    username_parts.append(state_normalized)
                    
                    # Add city if provided
                    if city:
                        city_normalized = self._normalize_location_name(city)
                        username_parts.append(f"city-{city_normalized}")
            
            # Add session ID
            if session_id is None and country_code:
                session_id = self._generate_session_id(country_code, city, state)
            
            if session_id:
                username_parts.append(f"session-{session_id}")
                if session_time is not None:
                    session_time = min(120, max(1, session_time))
                    username_parts.append(f"SessTime-{session_time}")
            
            username = "-".join(username_parts)
            self.logger.debug(f"Built username from account name: {username[:100]}...")

        # URL encode username and password
        username_encoded = quote(username, safe="")
        password_encoded = quote(self.config.password, safe="")

        # Build connection string
        if protocol == "socks5":
            connection_string = (
                f"socks5://{username_encoded}:{password_encoded}@"
                f"{self.config.proxy_server}:{self.config.port}"
            )
        else:
            connection_string = (
                f"http://{username_encoded}:{password_encoded}@"
                f"{self.config.proxy_server}:{self.config.port}"
            )

        # Log the connection string for debugging (mask password)
        masked_conn = connection_string.replace(password_encoded, "***")
        self.logger.info(f"Built connection string: {masked_conn}")
        self.logger.info(f"Proxy server: {self.config.proxy_server}:{self.config.port}")

        return connection_string

    def _extract_session_id_from_username(self, username: str) -> Optional[str]:
        """
        Extract session ID from username if it contains zone parameters.
        
        Args:
            username: Username string that may contain session ID
            
        Returns:
            Session ID if found, None otherwise
        """
        if "-session-" in username:
            try:
                # Extract session ID from username format: ...-session-{id}-...
                session_part = username.split("-session-", 1)[1]
                # Session ID is until next dash or end
                session_id = session_part.split("-")[0]
                return session_id if session_id else None
            except:
                return None
        return None

    def get_proxy_url(
        self,
        country_code: str = "",
        city: str = "",
        state: str = "",
        session_id: Optional[str] = None,
        protocol: str = "http",
        session_time: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Get proxy URL and metadata.

        Args:
            country_code: Country code (ISO 3166-1 alpha-2, optional)
            city: City name (optional)
            state: State/region name (optional)
            session_id: Custom session ID (optional, generates if country_code provided)
            protocol: Protocol ("http" or "socks5")
            session_time: Session duration in minutes (optional, max 120)

        Returns:
            Dictionary with connection_string, session_id, and metadata
        """
        # If using username as-is (empty country_code), extract session ID from username
        if not country_code and "-zone-" in self.config.username:
            extracted_session_id = self._extract_session_id_from_username(self.config.username)
            if extracted_session_id:
                session_id = extracted_session_id
                self.logger.debug(f"Extracted session ID from username: {session_id}")
        elif session_id is None and country_code:
            session_id = self._generate_session_id(country_code, city, state)

        connection_string = self.build_connection_string(
            country_code=country_code,
            city=city,
            state=state,
            session_id=session_id,
            protocol=protocol,
            session_time=session_time,
        )

        return {
            "connection_string": connection_string,
            "url": connection_string,
            "session_id": session_id,
            "country_code": country_code,
            "city": city,
            "state": state,
            "protocol": protocol,
            "server": self.config.proxy_server,
        }

    async def test_connection(
        self, connection_string: str, timeout: int = 15
    ) -> Dict[str, Any]:
        """
        Test a proxy connection by making a request through it.

        Args:
            connection_string: Proxy connection string
            timeout: Request timeout in seconds

        Returns:
            Dictionary with test results
        """
        import time
        start_time = time.time()

        try:
            # Parse connection string to get proxy URL
            proxy_url = connection_string

            async with aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=timeout)
            ) as session:
                # Test with a simple IP check service
                test_urls = [
                    "https://api.ipify.org?format=json",
                    "https://ipinfo.io/json",
                    "http://ip-api.com/json",
                ]

                for test_url in test_urls:
                    try:
                        async with session.get(
                            test_url, proxy=proxy_url
                        ) as response:
                            if response.status == 200:
                                data = await response.json()
                                latency = (time.time() - start_time) * 1000

                                ip_address = data.get("ip") or data.get("query", "")

                                return {
                                    "working": True,
                                    "ip_address": ip_address,
                                    "latency": latency,
                                    "response_data": data,
                                }
                    except Exception as e:
                        self.logger.debug(
                            f"Test URL {test_url} failed: {e}, trying next..."
                        )
                        continue

                return {
                    "working": False,
                    "error": "All test URLs failed",
                    "latency": (time.time() - start_time) * 1000,
                }

        except asyncio.TimeoutError:
            return {
                "working": False,
                "error": "Connection timeout",
                "latency": (time.time() - start_time) * 1000,
            }
        except Exception as e:
            self.logger.error(f"Error testing connection: {e}")
            return {
                "working": False,
                "error": str(e),
                "latency": (time.time() - start_time) * 1000,
            }
