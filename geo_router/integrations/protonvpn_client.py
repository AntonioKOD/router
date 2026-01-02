"""ProtonVPN CLI wrapper for programmatic VPN control."""

import subprocess
import platform
from typing import Optional, Dict, Any, List

from geo_router.utils.logger import get_logger

logger = get_logger(__name__)


class ProtonVPNClient:
    """Client for ProtonVPN CLI (if available)."""

    def __init__(self, username: Optional[str] = None, password: Optional[str] = None):
        """
        Initialize ProtonVPN client.

        Args:
            username: ProtonVPN username (optional, can use CLI login)
            password: ProtonVPN password (optional, can use CLI login)
        """
        self.username = username
        self.password = password
        self.logger = logger
        self.system = platform.system()
        self.cli_available = self._check_cli_available()

    def _check_cli_available(self) -> bool:
        """Check if ProtonVPN CLI is available."""
        try:
            # Check for protonvpn-cli (Linux) or protonvpn (macOS/Windows)
            result = subprocess.run(
                ["which", "protonvpn-cli"],
                capture_output=True,
                timeout=5,
            )
            if result.returncode == 0:
                return True

            result = subprocess.run(
                ["which", "protonvpn"],
                capture_output=True,
                timeout=5,
            )
            return result.returncode == 0
        except Exception:
            return False

    def is_available(self) -> bool:
        """Check if ProtonVPN CLI is available."""
        return self.cli_available

    async def connect(self, country: Optional[str] = None, server: Optional[str] = None) -> bool:
        """
        Connect to ProtonVPN.

        Args:
            country: Country code (e.g., "US", "DE")
            server: Specific server name (optional)

        Returns:
            True if successful, False otherwise
        """
        if not self.cli_available:
            self.logger.warning(
                "ProtonVPN CLI not available. Please install it or connect manually."
            )
            return False

        try:
            if server:
                cmd = ["protonvpn-cli", "connect", server]
            elif country:
                cmd = ["protonvpn-cli", "connect", "--country", country]
            else:
                cmd = ["protonvpn-cli", "connect", "--fastest"]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
            )

            if result.returncode == 0:
                self.logger.info(f"Connected to ProtonVPN: {country or 'fastest'}")
                return True
            else:
                self.logger.error(f"ProtonVPN connection failed: {result.stderr}")
                return False

        except subprocess.TimeoutError:
            self.logger.error("ProtonVPN connection timeout")
            return False
        except Exception as e:
            self.logger.error(f"Error connecting to ProtonVPN: {e}")
            return False

    async def disconnect(self) -> bool:
        """
        Disconnect from ProtonVPN.

        Returns:
            True if successful, False otherwise
        """
        if not self.cli_available:
            return False

        try:
            result = subprocess.run(
                ["protonvpn-cli", "disconnect"],
                capture_output=True,
                text=True,
                timeout=10,
            )

            if result.returncode == 0:
                self.logger.info("Disconnected from ProtonVPN")
                return True
            else:
                self.logger.warning(f"ProtonVPN disconnect: {result.stderr}")
                return False

        except Exception as e:
            self.logger.error(f"Error disconnecting from ProtonVPN: {e}")
            return False

    async def status(self) -> Dict[str, Any]:
        """
        Get ProtonVPN connection status.

        Returns:
            Dictionary with status information
        """
        if not self.cli_available:
            return {"available": False, "connected": False}

        try:
            result = subprocess.run(
                ["protonvpn-cli", "status"],
                capture_output=True,
                text=True,
                timeout=10,
            )

            if result.returncode == 0:
                output = result.stdout
                connected = "Connected" in output or "connected" in output
                return {
                    "available": True,
                    "connected": connected,
                    "output": output,
                }
            else:
                return {"available": True, "connected": False, "output": result.stderr}

        except Exception as e:
            self.logger.error(f"Error getting ProtonVPN status: {e}")
            return {"available": True, "connected": False, "error": str(e)}

    def get_manual_instructions(self) -> str:
        """
        Get manual setup instructions if CLI is not available.

        Returns:
            Instructions string
        """
        instructions = """
ProtonVPN CLI Integration
═════════════════════════

ProtonVPN CLI is not available on this system.

Installation Options:

1. Linux:
   - Debian/Ubuntu: sudo apt install proton-vpn-cli
   - Fedora: sudo dnf install proton-vpn-cli
   - Arch: yay -S proton-vpn-cli

2. macOS:
   - ProtonVPN CLI is not officially available for macOS
   - Use ProtonVPN app manually, or
   - Install via Homebrew if available: brew install protonvpn-cli

3. Manual Setup:
   - Connect to ProtonVPN manually using the ProtonVPN app
   - Then run the router command to configure AnyIP.io proxy
   - This creates a hybrid routing: ProtonVPN → AnyIP.io proxy

After installing ProtonVPN CLI:
   - Sign in: protonvpn-cli signin [username]
   - The router will automatically use it when available
        """
        return instructions



