import threading
from collections import deque
from typing import Dict, Any, Optional, Set
import redis.asyncio as redis
from .config import config

class InMemoryStorage:
    """
    A low-overhead, thread-safe in-memory database.
    Used for IP Security sets, local memory fallbacks, and managing the Redis connection.
    """
    
    def __init__(self):
        # ---------------------------------------------------------
        # Local Data Structures
        # ---------------------------------------------------------
        self._data: Dict[str, Any] = {}
        
        # WAF Security Layer remains locally in-memory for pure O(1) speed
        self.ip_whitelist_set: Set[str] = set(config.DEFAULT_WHITELISTED_IPS)
        self.ip_blacklist_set: Set[str] = set(config.DEFAULT_BLACKLISTED_IPS)
        
        self._lock = threading.Lock()
        
        # ---------------------------------------------------------
        # Distributed Infrastructure
        # ---------------------------------------------------------
        # Explicitly declare the attribute so middleware never throws an AttributeError
        self.redis_client = None

    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            return self._data.get(key)

    def set(self, key: str, value: Any) -> None:
        with self._lock:
            self._data[key] = value

    def get_or_create_deque(self, key: str) -> deque:
        with self._lock:
            if key not in self._data:
                self._data[key] = deque()
            return self._data[key]

    def get_or_create_dict(self, key: str) -> Dict[str, Any]:
        with self._lock:
            if key not in self._data:
                self._data[key] = {}
            return self._data[key]

    def clear(self) -> None:
        with self._lock:
            self._data.clear()

# Create the global singleton instance
storage = InMemoryStorage()

# ---------------------------------------------------------
# Redis Initialization
# ---------------------------------------------------------
# If Redis is enabled, inject the connection pool directly into the storage singleton
if config.ENABLE_REDIS:
    try:
        # A connection pool is critical for async web frameworks to prevent 
        # socket exhaustion under high concurrency.
        redis_pool = redis.ConnectionPool(
            host=config.REDIS_HOST,
            port=config.REDIS_PORT,
            db=config.REDIS_DB,
            decode_responses=True # Automatically decodes byte responses to strings
        )
        storage.redis_client = redis.Redis(connection_pool=redis_pool)
    except Exception as e:
        print(f"Failed to initialize Redis pool: {e}. Falling back to in-memory mode.")

# ---------------------------------------------------------
# Security Utility Functions
# ---------------------------------------------------------
def blacklist_ip(ip: str) -> None:
    """Dynamically add an IP to the Blacklist (O(1) insertion)."""
    with storage._lock:
        storage.ip_blacklist_set.add(ip)
        storage.ip_whitelist_set.discard(ip)

def whitelist_ip(ip: str) -> None:
    """Dynamically add an IP to the Whitelist (O(1) insertion)."""
    with storage._lock:
        storage.ip_whitelist_set.add(ip)
        storage.ip_blacklist_set.discard(ip)