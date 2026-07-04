import time
from typing import Dict, Any
from .config import config
from .storage import storage

LUA_SLIDING_WINDOW_SCRIPT = """
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', ARGV[1])

local current_count = redis.call('ZCARD', KEYS[1])
local cost = tonumber(ARGV[5])

if (current_count + cost) <= tonumber(ARGV[3]) then
    for i=1,cost do
        redis.call('ZADD', KEYS[1], ARGV[2], ARGV[2] .. '_' .. i)
    end
    redis.call('EXPIRE', KEYS[1], tonumber(ARGV[4]))
    return 1
else
    return 0
end
"""

def _token_bucket(client_id: str, cost: int) -> bool:
    state: Dict[str, Any] = storage.get_or_create_dict(f"tb_{client_id}")
    now = time.monotonic()
    
    if not state:
        state['tokens'] = float(config.BUCKET_CAPACITY)
        state['last_updated'] = now

    time_passed = now - state['last_updated']
    new_tokens = time_passed * config.REFILL_RATE_PER_SECOND
    
    state['tokens'] = min(float(config.BUCKET_CAPACITY), state['tokens'] + new_tokens)
    state['last_updated'] = now

    if state['tokens'] >= cost:
        state['tokens'] -= cost
        return True
    
    return False

def _fixed_window(client_id: str, cost: int) -> bool:
    state: Dict[str, Any] = storage.get_or_create_dict(f"fw_{client_id}")
    now = time.monotonic()
    
    if not state or (now - state.get('window_start', 0)) >= config.WINDOW_SIZE_SECONDS:
        state['window_start'] = now
        state['count'] = 0

    if (state['count'] + cost) <= config.REQUEST_LIMIT:
        state['count'] += cost
        return True
        
    return False

def _sliding_window(client_id: str, cost: int) -> bool:
    history = storage.get_or_create_deque(f"sw_{client_id}")
    now = time.monotonic()
    window_start = now - config.WINDOW_SIZE_SECONDS

    while history and history[0] <= window_start:
        history.popleft()

    if (len(history) + cost) <= config.REQUEST_LIMIT:
        for _ in range(cost):
            history.append(now)
        return True
        
    return False

async def _redis_sliding_window_allow(client_id: str, cost: int) -> bool:
    if not storage.redis_client:
        return _sliding_window(client_id, cost)

    key = f"sw_{client_id}"
    now = time.time()
    window_start = now - config.WINDOW_SIZE_SECONDS

    result = await storage.redis_client.eval(
        LUA_SLIDING_WINDOW_SCRIPT,
        1,  
        key,
        window_start,
        now,
        config.REQUEST_LIMIT,
        config.WINDOW_SIZE_SECONDS,
        cost
    )
    return bool(result)

async def allow_request(client_id: str, cost: int = 1) -> bool:
    strategy = config.ALGORITHM.lower()
    
    if config.ENABLE_REDIS and strategy == "sliding_window":
        return await _redis_sliding_window_allow(client_id, cost)
        
    if strategy == "token_bucket":
        return _token_bucket(client_id, cost)
    elif strategy == "fixed_window":
        return _fixed_window(client_id, cost)
    elif strategy == "sliding_window":
        return _sliding_window(client_id, cost)
    else:
        raise ValueError(f"Unknown rate limiting algorithm configured: {strategy}")