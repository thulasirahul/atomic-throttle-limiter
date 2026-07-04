import pytest
from src.rate_limiter.config import config
from src.rate_limiter.storage import storage
from src.rate_limiter.algorithms import _token_bucket, _fixed_window, _sliding_window

@pytest.fixture(autouse=True)
def reset_storage():
    """Flushes the in-memory storage before every test to ensure isolation."""
    storage.clear()
    yield

def test_token_bucket_dynamic_cost():
    """Test that heavy requests accurately drain the token bucket."""
    client = "test_user"
    config.BUCKET_CAPACITY = 100
    
    # Cost is 40. First two should pass (80/100 tokens used).
    assert _token_bucket(client, cost=40) is True
    assert _token_bucket(client, cost=40) is True
    
    # Third should fail as only 20 tokens remain.
    assert _token_bucket(client, cost=40) is False

def test_fixed_window_dynamic_cost():
    """Test that fixed window accurately increments by weight."""
    client = "test_user"
    config.REQUEST_LIMIT = 100
    
    # Cost is 60. First passes.
    assert _fixed_window(client, cost=60) is True
    
    # Second should fail (60 + 60 = 120, which is > 100).
    assert _fixed_window(client, cost=60) is False

def test_sliding_window_dynamic_cost():
    """Test that the sliding window deque appends the correct number of timestamps."""
    client = "test_user"
    config.REQUEST_LIMIT = 10
    
    # Cost is 5. Passes.
    assert _sliding_window(client, cost=5) is True
    assert len(storage.get(f"sw_{client}")) == 5
    
    # Cost is 6. Fails because 5 + 6 = 11 (> 10).
    assert _sliding_window(client, cost=6) is False