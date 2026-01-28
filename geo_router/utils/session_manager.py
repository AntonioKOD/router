"""Session management for storing and retrieving router sessions."""

import json
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime

from geo_router.utils.logger import get_logger

logger = get_logger(__name__)


class SessionManager:
    """Manage router session state."""

    def __init__(self, router_dir: Path):
        """
        Initialize session manager.

        Args:
            router_dir: Directory for session files
        """
        self.router_dir = Path(router_dir)
        self.router_dir.mkdir(parents=True, exist_ok=True)
        self.session_file = self.router_dir / "session.json"
        self.active_proxy_file = self.router_dir / "active_proxy.json"
        self.logger = logger

    def save_session(
        self,
        session_id: str,
        target_ip: Optional[str] = None,
        target_location: Optional[Dict[str, Any]] = None,
        current_proxy: Optional[Dict[str, Any]] = None,
        status: str = "active",
        provider: Optional[str] = None,
    ) -> None:
        """
        Save session state to file.

        Args:
            session_id: Session ID
            target_ip: Target IP address (optional)
            target_location: Target location data (optional)
            current_proxy: Current proxy information (optional)
            status: Session status (active/inactive)
            provider: Proxy provider name (e.g., "anyip", "abcproxy")
        """
        session_data = {
            "session_id": session_id,
            "target_ip": target_ip,
            "target_location": target_location,
            "current_proxy": current_proxy,
            "status": status,
            "provider": provider,
            "connected_at": datetime.now().isoformat(),
            "last_updated": datetime.now().isoformat(),
        }

        try:
            with open(self.session_file, "w") as f:
                json.dump(session_data, f, indent=2)
            self.logger.info(f"Session saved: {session_id}")
        except Exception as e:
            self.logger.error(f"Failed to save session: {e}")

    def load_session(self) -> Optional[Dict[str, Any]]:
        """
        Load session state from file.

        Returns:
            Session data dictionary or None if not found
        """
        if not self.session_file.exists():
            return None

        try:
            with open(self.session_file, "r") as f:
                session_data = json.load(f)
            self.logger.info(f"Session loaded: {session_data.get('session_id')}")
            return session_data
        except Exception as e:
            self.logger.error(f"Failed to load session: {e}")
            return None

    def save_active_proxy(self, proxy_data: Dict[str, Any]) -> None:
        """
        Save active proxy information.

        Args:
            proxy_data: Proxy information dictionary
        """
        try:
            with open(self.active_proxy_file, "w") as f:
                json.dump(proxy_data, f, indent=2)
            self.logger.info("Active proxy saved")
        except Exception as e:
            self.logger.error(f"Failed to save active proxy: {e}")

    def load_active_proxy(self) -> Optional[Dict[str, Any]]:
        """
        Load active proxy information.

        Returns:
            Active proxy data dictionary or None if not found
        """
        if not self.active_proxy_file.exists():
            return None

        try:
            with open(self.active_proxy_file, "r") as f:
                proxy_data = json.load(f)
            return proxy_data
        except Exception as e:
            self.logger.error(f"Failed to load active proxy: {e}")
            return None

    def clear_session(self) -> None:
        """Clear session and active proxy files."""
        try:
            if self.session_file.exists():
                self.session_file.unlink()
            if self.active_proxy_file.exists():
                self.active_proxy_file.unlink()
            self.logger.info("Session cleared")
        except Exception as e:
            self.logger.error(f"Failed to clear session: {e}")

    def update_last_verified(self) -> None:
        """Update last verified timestamp in session."""
        session = self.load_session()
        if session:
            session["last_verified"] = datetime.now().isoformat()
            self.save_session(
                session_id=session.get("session_id", ""),
                target_ip=session.get("target_ip"),
                target_location=session.get("target_location"),
                current_proxy=session.get("current_proxy"),
                status=session.get("status", "active"),
                provider=session.get("provider"),
            )



