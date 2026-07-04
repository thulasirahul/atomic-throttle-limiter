from fastapi import FastAPI
from pydantic import BaseModel
from .limiter import RateLimitMiddleware
from .config import config
from .storage import storage, blacklist_ip, whitelist_ip

# ---------------------------------------------------------
# Pydantic Schemas
# ---------------------------------------------------------
class IPRequest(BaseModel):
    ip: str

# ---------------------------------------------------------
# Application Initialization
# ---------------------------------------------------------
app = FastAPI(
    title="Smart API Rate Limiter",
    description="A distributed, high-performance rate limiting engine backed by Redis & Lua.",
    version="2.0.0"
)

# Register the Async Middleware
app.add_middleware(RateLimitMiddleware)

# ---------------------------------------------------------
# Standard Endpoints
# ---------------------------------------------------------
@app.get("/")
async def root():
    return {"message": "Welcome to the Smart API Rate Limiter Engine"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "rate_limiter"}

@app.get("/status")
async def system_status():
    """System status endpoint detailing configuration, security, and backend state."""
    return {
        "status": "active",
        "backend": "Redis" if config.ENABLE_REDIS and storage.redis_client else "Local In-Memory",
        "configuration": {
            "algorithm": config.ALGORITHM,
            "identification_strategy": config.IDENTIFICATION_STRATEGY,
            "request_limit": config.REQUEST_LIMIT,
            "window_size_seconds": config.WINDOW_SIZE_SECONDS
        },
        "security": {
            "whitelisted_ips": list(storage.ip_whitelist_set),
            "blacklisted_ips": list(storage.ip_blacklist_set)
        }
    }

@app.get("/api/data")
async def get_data():
    return {
        "message": "Success! You have accessed the protected resource.",
        "data": {"status": "authorized", "tier": "production"}
    }

# ---------------------------------------------------------
# Dynamic Security Management Endpoints
# ---------------------------------------------------------
@app.post("/api/security/blacklist")
async def add_to_blacklist(payload: IPRequest):
    blacklist_ip(payload.ip)
    return {"message": f"IP {payload.ip} successfully blacklisted.", "action": "blacklist_added"}

@app.post("/api/security/whitelist")
async def add_to_whitelist(payload: IPRequest):
    whitelist_ip(payload.ip)
    return {"message": f"IP {payload.ip} successfully whitelisted.", "action": "whitelist_added"}