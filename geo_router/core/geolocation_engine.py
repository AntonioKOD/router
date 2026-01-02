"""Multi-source IP geolocation engine with cross-referencing and confidence scoring."""

import asyncio
import aiohttp
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
import time

from geo_router.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class LocationData:
    """Structured location data from geolocation APIs."""
    ip: str
    city: str = ""
    state: str = ""
    country: str = ""
    country_code: str = ""
    latitude: float = 0.0
    longitude: float = 0.0
    isp: str = ""
    timezone: str = ""
    postal_code: str = ""
    confidence: float = 0.0
    sources: List[str] = None

    def __post_init__(self):
        if self.sources is None:
            self.sources = []

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "ip": self.ip,
            "city": self.city,
            "state": self.state,
            "country": self.country,
            "country_code": self.country_code,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "isp": self.isp,
            "timezone": self.timezone,
            "postal_code": self.postal_code,
            "confidence": self.confidence,
            "sources": self.sources,
        }


class GeolocationEngine:
    """Multi-source geolocation engine with retry logic and confidence scoring."""

    def __init__(self):
        self.logger = logger
        self.session: Optional[aiohttp.ClientSession] = None
        self.rate_limits = {
            "ip-api.com": {"count": 0, "reset_time": time.time()},
            "ipinfo.io": {"count": 0, "reset_time": time.time()},
            "bigdatacloud.net": {"count": 0, "reset_time": time.time()},
            "ipgeolocation.io": {"count": 0, "reset_time": time.time()},
        }

    async def __aenter__(self):
        """Async context manager entry."""
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=10)
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.session:
            await self.session.close()

    async def _geolocate_ip_api(self, ip: str) -> Optional[LocationData]:
        """Geolocate IP using ip-api.com."""
        try:
            url = f"http://ip-api.com/json/{ip}"
            async with self.session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get("status") == "success":
                        return LocationData(
                            ip=ip,
                            city=data.get("city", ""),
                            state=data.get("regionName", ""),
                            country=data.get("country", ""),
                            country_code=data.get("countryCode", ""),
                            latitude=float(data.get("lat", 0.0)),
                            longitude=float(data.get("lon", 0.0)),
                            isp=data.get("isp", ""),
                            timezone=data.get("timezone", ""),
                            postal_code=data.get("zip", ""),
                            sources=["ip-api.com"],
                        )
        except Exception as e:
            self.logger.warning(f"ip-api.com geolocation failed: {e}")
        return None

    async def _geolocate_ipinfo(self, ip: str) -> Optional[LocationData]:
        """Geolocate IP using ipinfo.io."""
        try:
            url = f"https://ipinfo.io/{ip}/json"
            async with self.session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    loc = data.get("loc", "").split(",")
                    lat = float(loc[0]) if len(loc) > 0 and loc[0] else 0.0
                    lon = float(loc[1]) if len(loc) > 1 and loc[1] else 0.0

                    return LocationData(
                        ip=ip,
                        city=data.get("city", ""),
                        state=data.get("region", ""),
                        country=data.get("country_name", ""),
                        country_code=data.get("country", ""),
                        latitude=lat,
                        longitude=lon,
                        isp=data.get("org", ""),
                        timezone=data.get("timezone", ""),
                        postal_code=data.get("postal", ""),
                        sources=["ipinfo.io"],
                    )
        except Exception as e:
            self.logger.warning(f"ipinfo.io geolocation failed: {e}")
        return None

    async def _geolocate_bigdatacloud(self, ip: str) -> Optional[LocationData]:
        """Geolocate IP using bigdatacloud.net."""
        try:
            url = f"https://api.bigdatacloud.net/data/ip-geolocation-full?ip={ip}"
            async with self.session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    location = data.get("location", {})
                    country_info = data.get("country", {})
                    city_info = data.get("city", {})

                    return LocationData(
                        ip=ip,
                        city=city_info.get("name", ""),
                        state=location.get("principalSubdivision", ""),
                        country=country_info.get("name", ""),
                        country_code=country_info.get("isoAlpha2", ""),
                        latitude=float(location.get("latitude", 0.0)),
                        longitude=float(location.get("longitude", 0.0)),
                        isp=data.get("network", {}).get("organisation", ""),
                        timezone=location.get("timeZone", {}).get("name", ""),
                        postal_code=location.get("postcode", ""),
                        sources=["bigdatacloud.net"],
                    )
        except Exception as e:
            self.logger.warning(f"bigdatacloud.net geolocation failed: {e}")
        return None

    async def _geolocate_ipgeolocation(self, ip: str) -> Optional[LocationData]:
        """Geolocate IP using ipgeolocation.io (requires API key, skip if not available)."""
        # Skip for now - requires API key
        return None

    def _calculate_confidence(self, results: List[LocationData]) -> float:
        """Calculate confidence score based on source agreement."""
        if not results:
            return 0.0

        if len(results) == 1:
            return 0.5  # Single source, moderate confidence

        # Check agreement on key fields
        cities = [r.city.lower() for r in results if r.city]
        countries = [r.country_code.lower() for r in results if r.country_code]
        states = [r.state.lower() for r in results if r.state]

        city_agreement = len(set(cities)) == 1 if cities else False
        country_agreement = len(set(countries)) == 1 if countries else False
        state_agreement = len(set(states)) == 1 if states else False

        # Calculate confidence based on agreement
        confidence = 0.0
        if country_agreement:
            confidence += 0.4
        if state_agreement:
            confidence += 0.3
        if city_agreement:
            confidence += 0.3

        # Boost confidence with more sources
        source_bonus = min(0.2, (len(results) - 1) * 0.1)
        confidence = min(1.0, confidence + source_bonus)

        return confidence

    def _merge_results(self, results: List[LocationData]) -> LocationData:
        """Merge multiple geolocation results into a single LocationData."""
        if not results:
            raise ValueError("No geolocation results to merge")

        # Use the first result as base
        merged = LocationData(ip=results[0].ip)
        all_sources = []

        # Collect all sources
        for result in results:
            all_sources.extend(result.sources)

        # Use most common or first non-empty value for each field
        cities = [r.city for r in results if r.city]
        states = [r.state for r in results if r.state]
        countries = [r.country for r in results if r.country]
        country_codes = [r.country_code for r in results if r.country_code]

        merged.city = cities[0] if cities else ""
        merged.state = states[0] if states else ""
        merged.country = countries[0] if countries else ""
        merged.country_code = country_codes[0] if country_codes else ""

        # Average coordinates
        lats = [r.latitude for r in results if r.latitude]
        lons = [r.longitude for r in results if r.longitude]
        merged.latitude = sum(lats) / len(lats) if lats else 0.0
        merged.longitude = sum(lons) / len(lons) if lons else 0.0

        # Use first non-empty value for other fields
        isps = [r.isp for r in results if r.isp]
        timezones = [r.timezone for r in results if r.timezone]
        postal_codes = [r.postal_code for r in results if r.postal_code]

        merged.isp = isps[0] if isps else ""
        merged.timezone = timezones[0] if timezones else ""
        merged.postal_code = postal_codes[0] if postal_codes else ""

        merged.sources = list(set(all_sources))
        merged.confidence = self._calculate_confidence(results)

        return merged

    async def geolocate(
        self, ip: str, retries: int = 2
    ) -> LocationData:
        """
        Geolocate an IP address using multiple sources.

        Args:
            ip: IP address to geolocate
            retries: Number of retries for failed requests

        Returns:
            LocationData with merged results and confidence score
        """
        self.logger.info(f"Geolocating IP: {ip}")

        tasks = [
            self._geolocate_ip_api(ip),
            self._geolocate_ipinfo(ip),
            self._geolocate_bigdatacloud(ip),
            self._geolocate_ipgeolocation(ip),
        ]

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Filter out None and exceptions
        valid_results = [
            r for r in results
            if r is not None and not isinstance(r, Exception)
        ]

        if not valid_results:
            self.logger.error(f"All geolocation sources failed for IP: {ip}")
            # Return empty LocationData
            return LocationData(ip=ip, confidence=0.0)

        merged = self._merge_results(valid_results)
        self.logger.info(
            f"Geolocation complete for {ip}: {merged.city}, {merged.state}, {merged.country} "
            f"(confidence: {merged.confidence:.2f}, sources: {len(merged.sources)})"
        )

        return merged


async def geolocate_ip(ip: str) -> LocationData:
    """
    Convenience function to geolocate an IP address.

    Args:
        ip: IP address to geolocate

    Returns:
        LocationData with geolocation information
    """
    async with GeolocationEngine() as engine:
        return await engine.geolocate(ip)
