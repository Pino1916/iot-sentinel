import time
import httpx
from app.core.config import settings

_cache: tuple[float, dict[str, dict]] | None = None

def get_catalogue() -> dict[str, dict]:
    global _cache
    if _cache and time.time() - _cache[0] < 3600:
        return _cache[1]
    try:
        response = httpx.get("https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json",
                             timeout=settings.http_timeout_seconds)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise RuntimeError(f"CISA KEV request failed: {exc}") from exc
    data = {item["cveID"]: item for item in response.json().get("vulnerabilities", [])}
    _cache = (time.time(), data)
    return data

def match_kev(cve_id: str, catalogue: dict[str, dict] | None = None) -> dict | None:
    return (catalogue if catalogue is not None else get_catalogue()).get(cve_id)
