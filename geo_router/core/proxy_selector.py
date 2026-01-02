"""Proxy selector with location matching and scoring logic."""

import asyncio
from typing import Dict, Any, Optional, List

from geo_router.core.geolocation_engine import GeolocationEngine, LocationData
from geo_router.core.connection_tester import ConnectionTester
from geo_router.integrations.anyip_client import AnyIPClient
from geo_router.utils.config import AnyIPConfig
from geo_router.utils.logger import get_logger

logger = get_logger(__name__)


class ProxySelector:
    """Select and test proxies based on location matching."""

    def __init__(self, anyip_client: AnyIPClient):
        """
        Initialize proxy selector.

        Args:
            anyip_client: AnyIP.io client instance
        """
        self.anyip_client = anyip_client
        self.logger = logger

    async def select_proxy_for_ip(
        self, target_ip: str, max_tests: int = 3
    ) -> Dict[str, Any]:
        """
        Select best proxy for a target IP address.

        Args:
            target_ip: Target IP address to match
            max_tests: Maximum number of proxies to test

        Returns:
            Dictionary with selected proxy information
        """
        self.logger.info(f"Selecting proxy for target IP: {target_ip}")

        # Step 1: Geolocate target IP
        async with GeolocationEngine() as geo_engine:
            target_location = await geo_engine.geolocate(target_ip)

        if not target_location or not target_location.country_code:
            raise ValueError(f"Could not geolocate IP: {target_ip}")

        self.logger.info(
            f"Target location: {target_location.city}, {target_location.state}, "
            f"{target_location.country} ({target_location.country_code})"
        )

        # Step 2: Select proxy based on location
        return await self.select_proxy_for_location(
            target_location, max_tests=max_tests
        )

    async def select_proxy_for_location(
        self,
        target_location: LocationData,
        max_tests: int = 3,
        session_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Select best proxy for a target location.

        Args:
            target_location: Target location data
            max_tests: Maximum number of proxy variations to test
            session_id: Optional custom session ID

        Returns:
            Dictionary with selected proxy information
        """
        self.logger.info(
            f"Selecting proxy for location: {target_location.city}, "
            f"{target_location.state}, {target_location.country}"
        )

        # Step 1: Generate proxy connection strings
        # Try different levels: city, state, country
        proxy_candidates = []

        # City-level proxy (if city available)
        if target_location.city and target_location.state:
            proxy_info = self.anyip_client.get_proxy_url(
                country_code=target_location.country_code,
                city=target_location.city,
                state=target_location.state,
                session_id=session_id,
            )
            proxy_candidates.append(("city", proxy_info))

        # State-level proxy
        if target_location.state:
            proxy_info = self.anyip_client.get_proxy_url(
                country_code=target_location.country_code,
                state=target_location.state,
                session_id=session_id,
            )
            proxy_candidates.append(("state", proxy_info))

        # Country-level proxy (fallback)
        proxy_info = self.anyip_client.get_proxy_url(
            country_code=target_location.country_code,
            session_id=session_id,
        )
        proxy_candidates.append(("country", proxy_info))

        # Step 2: Test proxies concurrently
        tester = ConnectionTester()
        test_tasks = []

        for level, proxy_info in proxy_candidates[:max_tests]:
            connection_string = proxy_info["connection_string"]
            task = tester.test_proxy(connection_string, target_location)
            test_tasks.append((level, proxy_info, task))

        # Wait for all tests to complete
        results = []
        for level, proxy_info, task in test_tasks:
            try:
                test_result = await task
                results.append(
                    {
                        "level": level,
                        "proxy_info": proxy_info,
                        "test_result": test_result,
                    }
                )
            except Exception as e:
                self.logger.warning(f"Proxy test failed for {level} level: {e}")

        # Step 3: Select best proxy based on scores
        if not results:
            raise RuntimeError("All proxy tests failed")

        # Score each result
        scored_results = []
        for result in results:
            test_result = result["test_result"]
            if not test_result.get("working"):
                continue

            # Base score from location match
            location_score = test_result.get("location_match_score", 0.0)

            # Level bonus (city > state > country)
            level_bonus = {"city": 0.2, "state": 0.1, "country": 0.0}.get(
                result["level"], 0.0
            )

            # Latency penalty (lower is better, max 1000ms = 0 penalty)
            latency = test_result.get("latency", 1000)
            latency_penalty = min(0.1, latency / 10000)  # Max 10% penalty

            total_score = location_score + level_bonus - latency_penalty
            scored_results.append(
                {
                    **result,
                    "total_score": total_score,
                    "location_score": location_score,
                    "level_bonus": level_bonus,
                    "latency_penalty": latency_penalty,
                }
            )

        if not scored_results:
            raise RuntimeError("No working proxies found")

        # Sort by total score (descending)
        scored_results.sort(key=lambda x: x["total_score"], reverse=True)
        best_result = scored_results[0]

        # Build final result
        selected_proxy = {
            "connection_string": best_result["proxy_info"]["connection_string"],
            "url": best_result["proxy_info"]["connection_string"],
            "session_id": best_result["proxy_info"]["session_id"],
            "level": best_result["level"],
            "country_code": best_result["proxy_info"]["country_code"],
            "city": best_result["proxy_info"].get("city", ""),
            "state": best_result["proxy_info"].get("state", ""),
            "test_result": best_result["test_result"],
            "score": best_result["total_score"],
            "location_score": best_result["location_score"],
            "target_location": target_location.to_dict(),
        }

        self.logger.info(
            f"Selected proxy: {selected_proxy['level']} level, "
            f"score={selected_proxy['score']:.2f}, "
            f"IP={selected_proxy['test_result'].get('ip_address', 'N/A')}"
        )

        return selected_proxy

    async def select_proxy_manual(
        self,
        country_code: str,
        city: str = "",
        state: str = "",
        session_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Manually select proxy for a location without IP geolocation.

        Args:
            country_code: Country code (e.g., "US")
            city: City name (optional)
            state: State/region name (optional)
            session_id: Optional custom session ID

        Returns:
            Dictionary with selected proxy information
        """
        self.logger.info(
            f"Manually selecting proxy for: {city}, {state}, {country_code}"
        )

        # Get proxy URL
        proxy_info = self.anyip_client.get_proxy_url(
            country_code=country_code,
            city=city,
            state=state,
            session_id=session_id,
        )

        # Test the proxy
        tester = ConnectionTester()
        test_result = await tester.test_proxy(proxy_info["connection_string"])

        return {
            "connection_string": proxy_info["connection_string"],
            "url": proxy_info["connection_string"],
            "session_id": proxy_info["session_id"],
            "country_code": country_code,
            "city": city,
            "state": state,
            "test_result": test_result,
            "target_location": None,
        }



