"""System-wide proxy configuration for macOS and Linux."""

import os
import subprocess
import platform
from typing import Optional, Dict, Any
from pathlib import Path

from geo_router.utils.logger import get_logger

logger = get_logger(__name__)


class SystemProxyManager:
    """Manage system-wide proxy configuration."""

    def __init__(self):
        self.logger = logger
        self.system = platform.system()

    def _get_active_interface_macos(self) -> Optional[str]:
        """Get active network interface on macOS."""
        try:
            result = subprocess.run(
                ["route", "get", "default"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                for line in result.stdout.split("\n"):
                    if "interface:" in line:
                        interface = line.split(":")[-1].strip()
                        return interface
        except Exception as e:
            self.logger.warning(f"Could not detect active interface: {e}")

        # Fallback to common interfaces
        for interface in ["Wi-Fi", "Ethernet", "en0", "en1"]:
            try:
                result = subprocess.run(
                    ["networksetup", "-getinfo", interface],
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                if result.returncode == 0:
                    return interface
            except Exception:
                continue

        return "Wi-Fi"  # Default fallback

    def _parse_proxy_url(self, proxy_url: str) -> Dict[str, str]:
        """
        Parse proxy URL to extract host, port, username, password.

        Args:
            proxy_url: Proxy URL (e.g., http://user:pass@host:port)

        Returns:
            Dictionary with host, port, username, password
        """
        from urllib.parse import urlparse

        parsed = urlparse(proxy_url)
        return {
            "host": parsed.hostname or "",
            "port": str(parsed.port or 1080),
            "username": parsed.username or "",
            "password": parsed.password or "",
        }

    def configure_macos(
        self, proxy_url: str, interface: Optional[str] = None
    ) -> bool:
        """
        Configure system proxy on macOS using networksetup.

        Args:
            proxy_url: Proxy URL
            interface: Network interface name (auto-detected if None)

        Returns:
            True if successful, False otherwise
        """
        if interface is None:
            interface = self._get_active_interface_macos()

        if not interface:
            self.logger.error("Could not determine network interface")
            return False

        proxy_info = self._parse_proxy_url(proxy_url)
        host = proxy_info["host"]
        port = proxy_info["port"]

        try:
            # Set HTTP proxy
            subprocess.run(
                [
                    "networksetup",
                    "-setwebproxy",
                    interface,
                    host,
                    port,
                ],
                check=True,
                timeout=10,
            )

            # Set HTTPS proxy
            subprocess.run(
                [
                    "networksetup",
                    "-setsecurewebproxy",
                    interface,
                    host,
                    port,
                ],
                check=True,
                timeout=10,
            )

            # Enable HTTP proxy
            subprocess.run(
                ["networksetup", "-setwebproxystate", interface, "on"],
                check=True,
                timeout=10,
            )

            # Enable HTTPS proxy
            subprocess.run(
                ["networksetup", "-setsecurewebproxystate", interface, "on"],
                check=True,
                timeout=10,
            )

            # Set proxy authentication if provided
            if proxy_info["username"] and proxy_info["password"]:
                subprocess.run(
                    [
                        "networksetup",
                        "-setproxyauthenticationstate",
                        interface,
                        "on",
                    ],
                    check=True,
                    timeout=10,
                )
                # Note: macOS doesn't support setting credentials via CLI
                # User will need to enter them in System Preferences

            self.logger.info(
                f"System proxy configured on macOS interface: {interface}"
            )
            return True

        except subprocess.CalledProcessError as e:
            self.logger.error(f"Failed to configure macOS proxy: {e}")
            return False
        except Exception as e:
            self.logger.error(f"Error configuring macOS proxy: {e}")
            return False

    def configure_linux(self, proxy_url: str) -> bool:
        """
        Configure proxy on Linux (environment variables).

        Args:
            proxy_url: Proxy URL

        Returns:
            True if successful, False otherwise
        """
        # Set environment variables for current process
        os.environ["HTTP_PROXY"] = proxy_url
        os.environ["HTTPS_PROXY"] = proxy_url
        os.environ["http_proxy"] = proxy_url
        os.environ["https_proxy"] = proxy_url

        self.logger.info("Proxy environment variables set for current process")

        # Try to configure GNOME settings if available
        try:
            subprocess.run(
                ["which", "gsettings"],
                check=True,
                capture_output=True,
                timeout=5,
            )

            proxy_info = self._parse_proxy_url(proxy_url)
            host = proxy_info["host"]
            port = proxy_info["port"]

            # Configure GNOME proxy
            subprocess.run(
                [
                    "gsettings",
                    "set",
                    "org.gnome.system.proxy",
                    "mode",
                    "manual",
                ],
                check=True,
                timeout=10,
            )

            subprocess.run(
                [
                    "gsettings",
                    "set",
                    "org.gnome.system.proxy.http",
                    "host",
                    host,
                ],
                check=True,
                timeout=10,
            )

            subprocess.run(
                [
                    "gsettings",
                    "set",
                    "org.gnome.system.proxy.http",
                    "port",
                    int(port),
                ],
                check=True,
                timeout=10,
            )

            self.logger.info("GNOME proxy settings configured")
        except (subprocess.CalledProcessError, FileNotFoundError):
            self.logger.info(
                "GNOME settings not available, using environment variables only"
            )

        return True

    def configure(self, proxy_url: str, interface: Optional[str] = None) -> bool:
        """
        Configure system proxy based on platform.

        Args:
            proxy_url: Proxy URL
            interface: Network interface (macOS only)

        Returns:
            True if successful, False otherwise
        """
        if self.system == "Darwin":  # macOS
            return self.configure_macos(proxy_url, interface)
        elif self.system == "Linux":
            return self.configure_linux(proxy_url)
        else:
            self.logger.warning(
                f"System proxy configuration not supported on {self.system}"
            )
            return False

    def disconnect_macos(self, interface: Optional[str] = None) -> bool:
        """
        Disconnect system proxy on macOS.

        Args:
            interface: Network interface (auto-detected if None)

        Returns:
            True if successful, False otherwise
        """
        if interface is None:
            interface = self._get_active_interface_macos()

        if not interface:
            return False

        try:
            # Disable HTTP proxy
            subprocess.run(
                ["networksetup", "-setwebproxystate", interface, "off"],
                check=True,
                timeout=10,
            )

            # Disable HTTPS proxy
            subprocess.run(
                ["networksetup", "-setsecurewebproxystate", interface, "off"],
                check=True,
                timeout=10,
            )

            self.logger.info(f"System proxy disconnected on macOS interface: {interface}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to disconnect macOS proxy: {e}")
            return False

    def disconnect_linux(self) -> bool:
        """
        Disconnect proxy on Linux.

        Returns:
            True if successful, False otherwise
        """
        # Unset environment variables
        for var in ["HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"]:
            os.environ.pop(var, None)

        # Try to disable GNOME proxy
        try:
            subprocess.run(
                ["gsettings", "set", "org.gnome.system.proxy", "mode", "none"],
                check=True,
                timeout=10,
            )
        except (subprocess.CalledProcessError, FileNotFoundError):
            pass

        self.logger.info("Proxy environment variables unset")
        return True

    def disconnect(self, interface: Optional[str] = None) -> bool:
        """
        Disconnect system proxy based on platform.

        Args:
            interface: Network interface (macOS only)

        Returns:
            True if successful, False otherwise
        """
        if self.system == "Darwin":  # macOS
            return self.disconnect_macos(interface)
        elif self.system == "Linux":
            return self.disconnect_linux()
        else:
            return False

    def set_environment_variables(self, proxy_url: str) -> None:
        """
        Set proxy environment variables for current process.

        Args:
            proxy_url: Proxy URL
        """
        os.environ["HTTP_PROXY"] = proxy_url
        os.environ["HTTPS_PROXY"] = proxy_url
        os.environ["http_proxy"] = proxy_url
        os.environ["https_proxy"] = proxy_url
        self.logger.info("Process-level proxy environment variables set")



