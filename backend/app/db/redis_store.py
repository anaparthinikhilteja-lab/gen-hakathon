import json
import threading
from typing import Any, Optional
from app.config import get_settings

try:
    import redis  # type: ignore
except ImportError:
    redis = None


class SharedSwarmStore:
    """Shared real-time state store backed by Redis when configured, with an in-memory fallback."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._memory: dict[str, str] = {}
        self._client: Optional[Any] = None
        self.backend_mode = "in_memory_fallback"

        settings = get_settings()
        if settings.redis_url and redis is not None:
            try:
                client = redis.from_url(settings.redis_url, decode_responses=True, socket_connect_timeout=1.5)
                client.ping()
                self._client = client
                self.backend_mode = "redis"
            except Exception:
                self._client = None
                self.backend_mode = "in_memory_fallback"

    def set_json(self, key: str, value: Any, ttl_seconds: int = 3600) -> None:
        encoded = json.dumps(value, default=str)
        if self._client is not None:
            try:
                self._client.setex(key, ttl_seconds, encoded)
                return
            except Exception:
                pass
        with self._lock:
            self._memory[key] = encoded

    def get_json(self, key: str, default: Any = None) -> Any:
        if self._client is not None:
            try:
                raw = self._client.get(key)
                return json.loads(raw) if raw is not None else default
            except Exception:
                pass
        with self._lock:
            raw = self._memory.get(key)
            return json.loads(raw) if raw is not None else default

    def acquire_lock(self, lock_key: str, owner: str) -> bool:
        """Prevent duplicate order/vehicle assignments."""
        full_key = f"lock:{lock_key}"
        if self._client is not None:
            try:
                return bool(self._client.set(full_key, owner, nx=True, ex=60))
            except Exception:
                pass
        with self._lock:
            if full_key in self._memory:
                return False
            self._memory[full_key] = owner
            return True

    def release_lock(self, lock_key: str) -> None:
        full_key = f"lock:{lock_key}"
        if self._client is not None:
            try:
                self._client.delete(full_key)
                return
            except Exception:
                pass
        with self._lock:
            self._memory.pop(full_key, None)


swarm_store = SharedSwarmStore()
