"""Connection tester for proxy connections with latency and location verification."""

import asyncio
import time
from typing import Dict, Any, Optional

import aiohttp

from geo_router.core.geolocation_engine import GeolocationEngine, LocationData
from geo_router.utils.logger import get_logger

logger = get_logger(__name__)


class ConnectionTester:
    """Test proxy connections for latency, reliability, and location verification."""

    def __init__(self):
        self.logger = logger

    async def test_proxy(
        self,
        connection_string: str,
        target_location: Optional[LocationData] = None,
        timeout: int = 15,
    ) -> Dict[str, Any]:
        """
        Test a proxy connection comprehensively.

        Args:
            connection_string: Proxy connection string
            target_location: Target location to match against (optional)
            timeout: Request timeout in seconds

        Returns:
            Dictionary with test results including:
            - working: bool
            - latency: float (milliseconds)
            - ip_address: str
            - location: LocationData
            - location_match_score: float (0.0-1.0)
        """
        self.logger.info(f"Testing proxy connection: {connection_string[:50]}...")

        start_time = time.time()

        # Test connection and get IP
        ip_result = await self._get_ip_through_proxy(connection_string, timeout)
        if not ip_result.get("working"):
            return {
                "working": False,
                "latency": (time.time() - start_time) * 1000,
                "ip_address": "",
                "location": None,
                "location_match_score": 0.0,
                "error": ip_result.get("error", "Connection failed"),
            }

        ip_address = ip_result.get("ip_address", "")
        latency = ip_result.get("latency", 0.0)

        # Geolocate the proxy IP
        location = None
        try:
            async with GeolocationEngine() as geo_engine:
                location = await geo_engine.geolocate(ip_address)
        except Exception as e:
            self.logger.warning(f"Failed to geolocate proxy IP: {e}")

        # Calculate location match score if target location provided
        location_match_score = 0.0
        if target_location and location:
            location_match_score = self._calculate_location_match(
                target_location, location
            )

        result = {
            "working": True,
            "latency": latency,
            "ip_address": ip_address,
            "location": location.to_dict() if location else None,
            "location_match_score": location_match_score,
        }

        self.logger.info(
            f"Proxy test complete: IP={ip_address}, Latency={latency:.2f}ms, "
            f"Match={location_match_score:.2f}"
        )

        return result

    async def _get_ip_through_proxy(
        self, connection_string: str, timeout: int
    ) -> Dict[str, Any]:
        """
        Get IP address through proxy.

        Args:
            connection_string: Proxy connection string
            timeout: Request timeout

        Returns:
            Dictionary with working status, ip_address, and latency
        """
        test_urls = [
            "https://api.ipify.org?format=json",
            "https://ipinfo.io/json",
            "http://ip-api.com/json",
        ]

        start_time = time.time()

        errors = []
        # Parse connection string to log server info
        from urllib.parse import urlparse
        try:
            parsed = urlparse(connection_string)
            self.logger.debug(f"Connecting to proxy server: {parsed.hostname}:{parsed.port}")
        except:
            pass
        
        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=timeout)
        ) as session:
            for test_url in test_urls:
                try:
                    async with session.get(
                        test_url, proxy=connection_string
                    ) as response:
                        if response.status == 200:
                            data = await response.json()
                            latency = (time.time() - start_time) * 1000

                            # Extract IP from different response formats
                            ip_address = (
                                data.get("ip")
                                or data.get("query")
                                or data.get("origin", "").split(",")[0].strip()
                            )

                            if ip_address:
                                return {
                                    "working": True,
                                    "ip_address": ip_address,
                                    "latency": latency,
                                }
                        else:
                            error_msg = f"HTTP {response.status} from {test_url}"
                            errors.append(error_msg)
                            self.logger.warning(f"Proxy test failed: {error_msg}")
                except asyncio.TimeoutError:
                    error_msg = f"Timeout connecting to {test_url} (>{timeout}s)"
                    errors.append(error_msg)
                    self.logger.warning(f"Proxy test timeout: {test_url}")
                    continue
                except aiohttp.ClientProxyConnectionError as e:
                    error_msg = f"Proxy connection error: {str(e)}"
                    errors.append(error_msg)
                    self.logger.warning(f"Proxy connection failed: {error_msg}")
                    continue
                except aiohttp.ClientConnectorError as e:
                    error_msg = f"Connection error: {str(e)}"
                    errors.append(error_msg)
                    self.logger.warning(f"Connection failed: {error_msg}")
                    continue
                except aiohttp.ClientError as e:
                    error_msg = f"Client error: {str(e)}"
                    errors.append(error_msg)
                    # Log more details for connection reset errors
                    if "Connection reset" in str(e) or "Errno 54" in str(e):
                        try:
                            parsed = urlparse(connection_string)
                            self.logger.warning(f"Connection reset by proxy server {parsed.hostname}:{parsed.port}")
                            self.logger.warning("This usually means:")
                            self.logger.warning("  1. Proxy server is rejecting the connection")
                            self.logger.warning("  2. IP address needs to be whitelisted")
                            self.logger.warning("  3. Wrong proxy server address/port")
                            self.logger.warning("  4. Invalid credentials")
                        except:
                            pass
                    self.logger.warning(f"Client error: {error_msg}")
                    continue
                except Exception as e:
                    error_msg = f"Unexpected error: {type(e).__name__}: {str(e)}"
                    errors.append(error_msg)
                    self.logger.warning(f"Proxy test error: {error_msg}")
                    continue

        # Return detailed error information
        error_summary = "All test URLs failed"
        if errors:
            # Get the most common or first error
            error_summary = errors[0] if len(errors) == 1 else f"{errors[0]} (and {len(errors)-1} more)"
        
        return {
            "working": False,
            "error": error_summary,
            "errors": errors,
            "latency": (time.time() - start_time) * 1000,
        }

    def _calculate_location_match(
        self, target: LocationData, actual: LocationData
    ) -> float:
        """
        Calculate location match score between target and actual locations.

        Args:
            target: Target location
            actual: Actual proxy location

        Returns:
            Match score (0.0-1.0)
        """
        score = 0.0

        # Country match (required, 0.4 points)
        if (
            target.country_code
            and actual.country_code
            and target.country_code.upper() == actual.country_code.upper()
        ):
            score += 0.4
        else:
            # Different country = no match
            return 0.0

        # State match (0.3 points)
        if target.state and actual.state:
            if target.state.lower() == actual.state.lower():
                score += 0.3
            elif target.state.lower() in actual.state.lower() or actual.state.lower() in target.state.lower():
                score += 0.15  # Partial match

        # City match (0.3 points)
        if target.city and actual.city:
            if target.city.lower() == actual.city.lower():
                score += 0.3
            elif target.city.lower() in actual.city.lower() or actual.city.lower() in target.city.lower():
                score += 0.15  # Partial match

        # Distance bonus (if coordinates available)
        if target.latitude and target.longitude and actual.latitude and actual.longitude:
            distance = self._calculate_distance(
                target.latitude,
                target.longitude,
                actual.latitude,
                actual.longitude,
            )
            # Bonus for proximity (within 50km = full bonus, 500km = no bonus)
            if distance < 50:
                score += 0.1
            elif distance < 100:
                score += 0.05
            elif distance < 200:
                score += 0.02

        return min(1.0, score)

    def _calculate_distance(
        self, lat1: float, lon1: float, lat2: float, lon2: float
    ) -> float:
        """
        Calculate distance between two coordinates using Haversine formula.

        Args:
            lat1, lon1: First point coordinates
            lat2, lon2: Second point coordinates

        Returns:
            Distance in kilometers
        """
        from math import radians, sin, cos, sqrt, atan2

        # Convert to radians
        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])

        # Haversine formula
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
        c = 2 * atan2(sqrt(a), sqrt(1 - a))
        distance_km = 6371 * c  # Earth radius in km

        return distance_km


async def test_proxy_connection(
    connection_string: str,
    target_location: Optional[LocationData] = None,
    timeout: int = 15,
) -> Dict[str, Any]:
    """
    Convenience function to test a proxy connection.

    Args:
        connection_string: Proxy connection string
        target_location: Target location to match (optional)
        timeout: Request timeout

    Returns:
        Test results dictionary
    """
    tester = ConnectionTester()
    return await tester.test_proxy(connection_string, target_location, timeout)
