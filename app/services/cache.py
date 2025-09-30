import time
from typing import Dict, Any

CACHE_TTL = 60
cache: Dict[str, Dict[str, Any]] = {}

def get_cached_data(key: str) -> Any | None:
    if key in cache:
        cached_item = cache[key]
        # Check if the data is expired (current time > expiry time)
        if time.time() < cached_item['expiry']:
            return cached_item['data']
        else:
            # Data expired, remove it
            del cache[key]
    return None

def set_cached_data(key: str, data: Any, ttl: int = 300) -> None:
    expiry_time = time.time() + ttl
    cache[key] = {
        'data': data,
        'expiry': expiry_time
    }