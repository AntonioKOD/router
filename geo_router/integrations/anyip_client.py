"""AnyIP.io API client for proxy connection management."""

import asyncio
import hashlib
import aiohttp
from typing import Optional, Dict, Any
from urllib.parse import quote

from geo_router.utils.config import AnyIPConfig
from geo_router.utils.logger import get_logger

logger = get_logger(__name__)


class AnyIPClient:
    """Client for AnyIP.io residential proxy service."""

    # Regional entry nodes for better performance
    # See: https://anyip.io/docs/guides/location-targeting/
    REGIONAL_SERVERS = {
        "US": "portal-na.anyip.io",
        "CA": "portal-na.anyip.io",
        "MX": "portal-na.anyip.io",
        "BR": "portal-na.anyip.io",
        "AR": "portal-na.anyip.io",
        "GB": "portal-eu.anyip.io",
        "DE": "portal-eu.anyip.io",
        "FR": "portal-eu.anyip.io",
        "IT": "portal-eu.anyip.io",
        "ES": "portal-eu.anyip.io",
        "NL": "portal-eu.anyip.io",
        "JP": "portal-as.anyip.io",
        "CN": "portal-as.anyip.io",
        "IN": "portal-as.anyip.io",
        "AU": "portal-as.anyip.io",
        "SG": "portal-as.anyip.io",
    }

    def __init__(self, config: AnyIPConfig):
        """
        Initialize AnyIP.io client.

        Args:
            config: AnyIP.io configuration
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

        # Format: {country}_{state}_{city}_{hash} (without "session_" prefix)
        # The "session_" prefix is added when building connection string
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
        Normalize location name for AnyIP.io format.
        
        AnyIP.io requires lowercase, spaces replaced with underscores.
        Example: "New York" -> "newyork", "Los Angeles" -> "losangeles"
        
        Args:
            name: Location name
            
        Returns:
            Normalized name
        """
        if not name:
            return ""
        # Convert to lowercase, replace spaces and special chars with underscores
        normalized = name.lower().strip()
        # Remove common separators and replace with nothing (AnyIP.io format)
        normalized = normalized.replace(" ", "").replace("-", "").replace("_", "")
        return normalized
    
    def _get_regional_server(self, country_code: str) -> str:
        """
        Get regional server for better performance.
        
        Args:
            country_code: ISO country code
            
        Returns:
            Server hostname (defaults to portal.anyip.io)
        """
        return self.REGIONAL_SERVERS.get(country_code.upper(), "portal.anyip.io")

    def build_connection_string(
        self,
        country_code: str,
        city: str = "",
        state: str = "",
        session_id: Optional[str] = None,
        protocol: str = "http",
        use_regional_server: bool = True,
    ) -> str:
        """
        Build AnyIP.io connection string using correct format.
        
        Format per AnyIP.io docs: https://anyip.io/docs/guides/location-targeting/
        - Country: country_[ISO]
        - Region: region_[name] (must specify country first)
        - City: city_[name] (must specify country and region first)
        - Session: session_[name]

        Args:
            country_code: Country code (e.g., "US")
            city: City name (optional)
            state: State/region name (optional)
            session_id: Custom session ID (if None, generates deterministic one)
            protocol: Protocol ("http" or "socks5")
            use_regional_server: Use regional server for better performance

        Returns:
            Connection string
        """
        if session_id is None:
            session_id = self._generate_session_id(country_code, city, state)

        # Build username parts according to AnyIP.io format
        username_parts = [self.config.username]
        
        # Add country (required)
        country_code_upper = country_code.upper()
        username_parts.append(f"country_{country_code_upper}")
        
        # Add region if provided (must come after country)
        if state:
            region_name = self._normalize_location_name(state)
            username_parts.append(f"region_{region_name}")
        
        # Add city if provided (must come after country and region)
        if city:
            city_name = self._normalize_location_name(city)
            username_parts.append(f"city_{city_name}")
        
        # Add session ID
        username_parts.append(f"session_{session_id}")
        
        username = ",".join(username_parts)

        # URL encode username and password
        username_encoded = quote(username, safe="")
        password_encoded = quote(self.config.password, safe="")

        # Choose server (regional for better performance, or default)
        server = self._get_regional_server(country_code) if use_regional_server else self.config.proxy_server

        # Build connection string
        if protocol == "socks5":
            connection_string = (
                f"socks5://{username_encoded}:{password_encoded}@"
                f"{server}:{self.config.port}"
            )
        else:
            connection_string = (
                f"http://{username_encoded}:{password_encoded}@"
                f"{server}:{self.config.port}"
            )

        return connection_string

    def get_proxy_url(
        self,
        country_code: str,
        city: str = "",
        state: str = "",
        session_id: Optional[str] = None,
        protocol: str = "http",
        use_regional_server: bool = True,
    ) -> Dict[str, Any]:
        """
        Get proxy URL and metadata.

        Args:
            country_code: Country code
            city: City name (optional)
            state: State/region name (optional)
            session_id: Custom session ID (optional)
            protocol: Protocol ("http" or "socks5")
            use_regional_server: Use regional server for better performance

        Returns:
            Dictionary with connection_string, session_id, and metadata
        """
        if session_id is None:
            session_id = self._generate_session_id(country_code, city, state)

        connection_string = self.build_connection_string(
            country_code=country_code,
            city=city,
            state=state,
            session_id=session_id,
            protocol=protocol,
            use_regional_server=use_regional_server,
        )

        server = self._get_regional_server(country_code) if use_regional_server else self.config.proxy_server

        return {
            "connection_string": connection_string,
            "url": connection_string,
            "session_id": session_id,
            "country_code": country_code,
            "city": city,
            "state": state,
            "protocol": protocol,
            "server": server,
        }

    async def invalidate_session(
        self, session_id: str, session_name: str
    ) -> bool:
        """
        Invalidate a session using the AnyIP.io API.

        Args:
            session_id: Session ID to invalidate
            session_name: Session name

        Returns:
            True if successful, False otherwise
        """
        try:
            url = self.config.session_invalidate_url_template.format(
                account_id=self.config.account_id,
                session_id=session_id,
                session_name=session_name,
            )

            async with aiohttp.ClientSession() as session:
                async with session.post(url) as response:
                    if response.status == 200:
                        self.logger.info(
                            f"Successfully invalidated session: {session_name}"
                        )
                        return True
                    else:
                        self.logger.warning(
                            f"Failed to invalidate session: {response.status}"
                        )
                        return False
        except Exception as e:
            self.logger.error(f"Error invalidating session: {e}")
            return False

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
