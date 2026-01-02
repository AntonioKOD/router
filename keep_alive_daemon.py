#!/usr/bin/env python3
"""Standalone keep-alive daemon for maintaining proxy session."""

import asyncio
import sys
import signal
from pathlib import Path
from pathlib import Path as PathType

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from geo_router.utils.proxy_keeper import ProxyKeeper
from geo_router.utils.config import get_config
from geo_router.utils.logger import get_logger

logger = get_logger(__name__)


def signal_handler(sig, frame):
    """Handle shutdown signals."""
    logger.info("Received shutdown signal, stopping daemon...")
    sys.exit(0)


async def main():
    """Main daemon loop."""
    # Set up signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # Load configuration
    config = get_config()
    router_dir = config.router_dir

    logger.info("Starting proxy keep-alive daemon...")
    logger.info(f"Router directory: {router_dir}")

    # Create and start proxy keeper
    keeper = ProxyKeeper(router_dir=router_dir)
    await keeper.monitor_loop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Daemon stopped by user")
    except Exception as e:
        logger.error(f"Daemon error: {e}", exc_info=True)
        sys.exit(1)



