from typing import Any
import httpx
from app.config import get_settings


async def fetch_live_weather(latitude: float, longitude: float) -> dict[str, Any]:
    """Fetch live weather from Open-Meteo when enabled & reachable, else return offline fallback indicator."""
    settings = get_settings()
    if not settings.enable_live_weather_api:
        return {"source": "simulated", "available": False}

    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "precipitation,rain,wind_speed_10m,weather_code",
        "timezone": "auto",
    }
    try:
        async with httpx.AsyncClient(timeout=2.5) as client:
            resp = await client.get(url, params=params)
            if resp.status_code == 200:
                data = resp.json().get("current", {})
                return {
                    "source": "open_meteo_live",
                    "available": True,
                    "rainfall_mm_hr": float(data.get("rain", data.get("precipitation", 0.0)) or 0.0),
                    "wind_speed_kmh": float(data.get("wind_speed_10m", 0.0) or 0.0),
                    "weather_code": int(data.get("weather_code", 0) or 0),
                }
    except Exception:
        pass
    return {"source": "simulated", "available": False}
