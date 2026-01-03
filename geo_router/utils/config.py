"""Configuration management for loading environment variables and settings."""

import os
from pathlib import Path
from typing import Optional
from dataclasses import dataclass
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


@dataclass
class AnyIPConfig:
    """AnyIP.io configuration."""
    username: str
    password: str
    proxy_server: str
    port: int
    account_id: str
    session_invalidate_url_template: str

    @classmethod
    def from_env(cls) -> "AnyIPConfig":
        """Load AnyIP.io configuration from environment variables."""
        username = os.getenv("ANYIP_USERNAME")
        password = os.getenv("ANYIP_PASSWORD")
        proxy_server = os.getenv("ANYIP_PROXY_SERVER", "portal.anyip.io")
        port = int(os.getenv("ANYIP_PORT", "1080"))
        account_id = os.getenv("ANYIP_ACCOUNT_ID")
        session_invalidate_url_template = os.getenv(
            "ANYIP_SESSION_INVALIDATE_URL",
            "https://dashboard.anyip.io/api/proxy_accounts/{account_id}/invalidate/{session_id}/session/{session_name}"
        )

        if not username or not password:
            raise ValueError(
                "ANYIP_USERNAME and ANYIP_PASSWORD must be set in environment variables or .env file"
            )
        
        # Check if password is still the placeholder value
        if password.lower() in ["your_password", "your_password_here", "password", ""]:
            raise ValueError(
                f"ANYIP_PASSWORD appears to be a placeholder value. Please set your actual AnyIP.io password in the .env file.\n"
                f"Current value: '{password}'\n"
                f"Edit .env file and replace with your real password from your AnyIP.io account."
            )

        if not account_id:
            raise ValueError(
                "ANYIP_ACCOUNT_ID must be set in environment variables or .env file"
            )

        return cls(
            username=username,
            password=password,
            proxy_server=proxy_server,
            port=port,
            account_id=account_id,
            session_invalidate_url_template=session_invalidate_url_template,
        )


@dataclass
class ProtonVPNConfig:
    """ProtonVPN configuration (optional)."""
    username: Optional[str] = None
    password: Optional[str] = None

    @classmethod
    def from_env(cls) -> "ProtonVPNConfig":
        """Load ProtonVPN configuration from environment variables."""
        username = os.getenv("PROTONVPN_USERNAME")
        password = os.getenv("PROTONVPN_PASSWORD")
        return cls(username=username, password=password)


@dataclass
class RouterConfig:
    """Main router configuration."""
    anyip: AnyIPConfig
    protonvpn: ProtonVPNConfig
    router_dir: Path
    config_file: Optional[Path] = None

    @classmethod
    def load(cls, router_dir: Optional[Path] = None) -> "RouterConfig":
        """Load configuration from environment and optional config file."""
        if router_dir is None:
            # Default to ~/.router or project .router directory
            home_dir = Path.home()
            project_dir = Path(__file__).parent.parent.parent
            router_dir = project_dir / ".router"

        router_dir = Path(router_dir)
        router_dir.mkdir(parents=True, exist_ok=True)

        # Try to load from config file if it exists
        config_file = router_dir.parent / "config.json"
        if not config_file.exists():
            config_file = Path.home() / ".router" / "config.json"

        # Load AnyIP.io config
        anyip_config = AnyIPConfig.from_env()

        # Load ProtonVPN config (optional)
        protonvpn_config = ProtonVPNConfig.from_env()

        return cls(
            anyip=anyip_config,
            protonvpn=protonvpn_config,
            router_dir=router_dir,
            config_file=config_file if config_file.exists() else None,
        )

    def get_session_invalidate_url(self, session_id: str, session_name: str) -> str:
        """Generate session invalidation URL."""
        return self.anyip.session_invalidate_url_template.format(
            account_id=self.anyip.account_id,
            session_id=session_id,
            session_name=session_name,
        )


def get_config(router_dir: Optional[Path] = None) -> RouterConfig:
    """Get router configuration."""
    return RouterConfig.load(router_dir=router_dir)
