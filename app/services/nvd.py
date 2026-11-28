import time
import httpx
from app.core.config import settings

_cache: dict[str, tuple[float, list[dict]]] = {}
_TTL = 3600

def search_cves(keyword: str) -> list[dict]:
    if keyword in _cache and time.time() - _cache[keyword][0] < _TTL:
        return _cache[keyword][1]
    headers = {"apiKey": settings.nvd_api_key} if settings.nvd_api_key else {}
    try:
        response = httpx.get("https://services.nvd.nist.gov/rest/json/cves/2.0",
                             params={"keywordSearch": keyword, "resultsPerPage": 20}, headers=headers,
                             timeout=settings.http_timeout_seconds)
        if response.status_code == 429:
            raise RuntimeError("NVD rate limit reached; wait before retrying or configure NVD_API_KEY.")
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise RuntimeError(f"NVD request failed: {exc}") from exc
    results = []
    for item in response.json().get("vulnerabilities", []):
        cve = item.get("cve", {})
        descriptions = cve.get("descriptions", [])
        description = next((d.get("value", "") for d in descriptions if d.get("lang") == "en"), "")
        metrics = cve.get("metrics", {})
        metric = next(iter(metrics.get("cvssMetricV31", [])), None) or next(iter(metrics.get("cvssMetricV30", [])), None) or next(iter(metrics.get("cvssMetricV2", [])), None)
        cvss = metric.get("cvssData", {}) if metric else {}
        cpes = [m.get("criteria") for conf in cve.get("configurations", []) for node in conf.get("nodes", []) for m in node.get("cpeMatch", [])]
        refs = [r.get("url") for r in cve.get("references", []) if r.get("url")]
        results.append({"cve_id": cve.get("id"), "description": description, "cvss": cvss.get("baseScore"),
                        "severity": cvss.get("baseSeverity", "UNKNOWN"), "products": cpes, "references": refs,
                        "applicability": "potential"})
    _cache[keyword] = (time.time(), results)
    return results
