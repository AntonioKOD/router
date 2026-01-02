"""Local proxy server that handles authentication automatically."""

import asyncio
import aiohttp
from aiohttp import web, ClientSession, ClientTimeout
from urllib.parse import urlparse
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class LocalProxyServer:
    """Local HTTP proxy that forwards requests with authentication."""
    
    def __init__(self, target_proxy_url: str, local_port: int = 8888):
        """
        Initialize local proxy server.
        
        Args:
            target_proxy_url: Target proxy URL with credentials (e.g., http://user:pass@host:port)
            local_port: Local port to listen on
        """
        self.target_proxy_url = target_proxy_url
        self.local_port = local_port
        self.app = web.Application()
        self.app.router.add_route('*', '/{path:.*}', self.handle_request)
        self.runner = None
        self.site = None
        
    async def handle_request(self, request: web.Request):
        """Handle incoming proxy request."""
        try:
            # Get target URL from request
            target_url = request.query.get('url') or request.headers.get('X-Target-URL')
            
            if not target_url:
                # Try to extract from request path
                path = request.match_info.get('path', '')
                if path.startswith('http://') or path.startswith('https://'):
                    target_url = path
                else:
                    return web.Response(
                        text="Missing target URL",
                        status=400
                    )
            
            # Ensure URL is absolute
            if not target_url.startswith(('http://', 'https://')):
                target_url = f"https://{target_url}"
            
            logger.debug(f"Proxying request to: {target_url}")
            
            # Forward request through target proxy
            async with ClientSession() as session:
                # Prepare headers (exclude proxy-specific headers)
                headers = dict(request.headers)
                headers.pop('Host', None)
                headers.pop('Connection', None)
                headers.pop('Proxy-Connection', None)
                
                # Forward request
                async with session.request(
                    method=request.method,
                    url=target_url,
                    headers=headers,
                    proxy=self.target_proxy_url,
                    timeout=ClientTimeout(total=30),
                    allow_redirects=True,
                    data=await request.read() if request.can_read_body else None,
                ) as response:
                    # Read response
                    body = await response.read()
                    
                    # Create response with same status and headers
                    return web.Response(
                        body=body,
                        status=response.status,
                        headers=dict(response.headers)
                    )
                    
        except Exception as e:
            logger.error(f"Error proxying request: {e}", exc_info=True)
            return web.Response(
                text=f"Proxy error: {str(e)}",
                status=500
            )
    
    async def start(self):
        """Start the local proxy server."""
        try:
            self.runner = web.AppRunner(self.app)
            await self.runner.setup()
            self.site = web.TCPSite(self.runner, '127.0.0.1', self.local_port)
            await self.site.start()
            logger.info(f"Local proxy server started on http://127.0.0.1:{self.local_port}")
            return True
        except Exception as e:
            logger.error(f"Failed to start local proxy: {e}", exc_info=True)
            return False
    
    async def stop(self):
        """Stop the local proxy server."""
        try:
            if self.site:
                await self.site.stop()
            if self.runner:
                await self.runner.cleanup()
            logger.info("Local proxy server stopped")
        except Exception as e:
            logger.error(f"Error stopping local proxy: {e}")


async def start_local_proxy(target_proxy_url: str, local_port: int = 8888) -> Optional[LocalProxyServer]:
    """
    Start a local proxy server.
    
    Args:
        target_proxy_url: Target proxy URL with credentials
        local_port: Local port to listen on
        
    Returns:
        LocalProxyServer instance or None if failed
    """
    proxy = LocalProxyServer(target_proxy_url, local_port)
    if await proxy.start():
        return proxy
    return None



