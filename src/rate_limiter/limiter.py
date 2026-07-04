from typing import Callable, Awaitable
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from .config import config
from .algorithms import allow_request
from .storage import storage

class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    ASGI Middleware for Dynamic Cost Rate Limiting.
    Evaluates dynamic costs per endpoint and routes to the appropriate backend.
    """
    
    # Endpoints that completely bypass the mathematical rate limiter
    EXCLUDED_PATHS = {"/health", "/status", "/metrics"}

    # Dynamic Cost Mapping (Endpoint Path -> Token Cost)
    # Allows heavy operations to consume more of the bucket capacity
    ENDPOINT_COSTS = {
        "/api/data": 10,
        "/api/heavy-export": 50,
        "/api/light-ping": 1
    }

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        
        path = request.url.path

        # 1. Bypass check for critical infrastructure
        if path in self.EXCLUDED_PATHS:
            return await call_next(request)

        # 2. Safely determine active backend (Fixes the AttributeError)
        # getattr() prevents crashes if the attribute doesn't exist on the object
        has_redis = getattr(storage, 'redis_client', None) is not None
        backend_active = "Redis" if config.ENABLE_REDIS and has_redis else "Local"

        # 3. Security Gates (Whitelist / Blacklist)
        client_ip = request.client.host if request.client else "unknown_ip"

        if client_ip in storage.ip_blacklist_set:
            return JSONResponse(
                status_code=403,
                content={"error": "Access Denied: IP Blacklisted"}
            )

        if client_ip in storage.ip_whitelist_set:
            response: Response = await call_next(request)
            response.headers["X-Rate-Limiter-Backend"] = f"{backend_active} (Whitelisted)"
            return response

        # 4. Determine Dynamic Cost for the current request
        # If an endpoint isn't mapped, it defaults to a standard cost of 1 token
        token_cost = self.ENDPOINT_COSTS.get(path, 1)

        # 5. Extract Client Signature
        client_id = self._get_client_signature(request)

        # 6. Evaluate Request against the engine using the dynamic cost
        is_allowed = await allow_request(client_id, cost=token_cost)

        if not is_allowed:
            # Short-circuit on failure
            return JSONResponse(
                status_code=429,
                content={
                    "error": "Too Many Requests",
                    "message": f"Rate limit exceeded. This endpoint requires {token_cost} tokens.",
                    "client_id": client_id
                }
            )

        # 7. Pass authorized request down the stack
        response: Response = await call_next(request)
        response.headers["X-Rate-Limiter-Backend"] = backend_active
        return response

    def _get_client_signature(self, request: Request) -> str:
        strategy = config.IDENTIFICATION_STRATEGY.lower()
        if strategy == "user_id":
            user_id = request.headers.get("X-User-ID")
            if user_id:
                return f"user:{user_id}"
        client_ip = request.client.host if request.client else "unknown_ip"
        return f"ip:{client_ip}"