from dataclasses import dataclass

@dataclass
class RateLimiterConfig:
    """
    Global configuration for the Rate Limiter Engine.
    """
    
    # Core Strategy: 'token_bucket', 'fixed_window', or 'sliding_window'
    ALGORITHM: str = "sliding_window"
    
    # Identification Strategy: 'ip' or 'user_id'
    IDENTIFICATION_STRATEGY: str = "ip"
    
    # ---------------------------------------------------------
    # Window-Based Configurations
    # ---------------------------------------------------------
    REQUEST_LIMIT: int = 10  
    WINDOW_SIZE_SECONDS: int = 60    
    
    # ---------------------------------------------------------
    # Token Bucket Configurations
    # ---------------------------------------------------------
    BUCKET_CAPACITY: int = 20      
    REFILL_RATE_PER_SECOND: float = 1.66  
    
    # ---------------------------------------------------------
    # Security Configurations 
    # ---------------------------------------------------------
    DEFAULT_WHITELISTED_IPS: tuple = ("127.0.0.1",)
    DEFAULT_BLACKLISTED_IPS: tuple = ("192.168.1.99", "10.0.0.50")

    # ---------------------------------------------------------
    # Infrastructure Configurations (Redis)
    # ---------------------------------------------------------
    ENABLE_REDIS: bool = True
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0

# Instantiate a default config to be imported across the app
config = RateLimiterConfig()