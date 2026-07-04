import pytest
from fastapi.testclient import TestClient
from src.rate_limiter.main import app
from src.rate_limiter.config import config
from src.rate_limiter.storage import storage

client = TestClient(app)

@pytest.fixture(autouse=True)
def reset_security_state():
    """Resets the WAF sets and forces Local memory to prevent Async Event Loop crashes."""
    config.ENABLE_REDIS = False
    storage.redis_client = None
    
    storage.clear()
    storage.ip_whitelist_set.clear()
    storage.ip_blacklist_set.clear()
    yield

def test_infrastructure_endpoints_bypass_middleware():
    """Verify that /health is never blocked or tracked."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "service": "rate_limiter"}

def test_waf_blacklist_blocks_instantly():
    """Verify that a blacklisted IP gets a 403 instantly."""
    client.post("/api/security/blacklist", json={"ip": "testclient"})
    
    response = client.get("/api/data")
    assert response.status_code == 403
    assert response.json()["error"] == "Access Denied: IP Blacklisted"

def test_waf_whitelist_bypasses_math():
    """Verify that whitelisted IPs never consume tokens."""
    client.post("/api/security/whitelist", json={"ip": "testclient"})
    
    for _ in range(15):
        response = client.get("/api/data")
        assert response.status_code == 200
        assert "Whitelisted" in response.headers.get("X-Rate-Limiter-Backend", "")

def test_dynamic_cost_rate_limiting():
    """Verify that an endpoint dynamically drains the limit based on its cost."""
    storage.ip_whitelist_set.discard("testclient")
    
    # FIX: Explicitly reset the global config limits to prevent state leaks from other tests
    config.REQUEST_LIMIT = 100
    config.BUCKET_CAPACITY = 100
    
    # The /api/data endpoint has a cost of 10.
    # Exactly 10 requests should succeed.
    for _ in range(10):
        response = client.get("/api/data")
        assert response.status_code == 200
        
    # The 11th request must fail with a 429
    failed_response = client.get("/api/data")
    assert failed_response.status_code == 429
    assert "requires 10 tokens" in failed_response.json()["message"]