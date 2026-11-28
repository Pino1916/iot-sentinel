def identify(observation: dict, correction: dict | None = None) -> dict:
    """Conservative category estimate; a vendor alone never implies an exact model."""
    if correction:
        return {"name": correction.get("name") or observation.get("hostname") or "User identified device",
                "category": correction.get("category", "User identified"), "confidence": "HIGH",
                "evidence": [{"kind": "user", "value": correction}]}
    hostname = (observation.get("hostname") or "").lower()
    services = {str(p.get("service", "")).lower() for p in observation.get("ports", [])}
    evidence = []
    category = "Unknown"
    if hostname:
        evidence.append({"kind": "hostname", "value": observation["hostname"]})
    if services:
        evidence.extend({"kind": "service", "value": s} for s in sorted(services))
    if any(token in hostname for token in ("camera", "cam", "doorbell")):
        category, confidence = "Camera", "MEDIUM"
    elif any(token in hostname for token in ("tv", "speaker", "echo", "chromecast")):
        category, confidence = "Media device", "MEDIUM"
    elif services & {"ipp", "printer", "pdl-datastream"}:
        category, confidence = "Printer", "MEDIUM"
    elif hostname or services:
        category, confidence = "Networked device", "LOW"
    else:
        confidence = "UNKNOWN"
    if observation.get("vendor"):
        evidence.append({"kind": "vendor", "value": observation["vendor"]})
    return {"name": observation.get("hostname") or observation.get("vendor") or "Unknown device",
            "category": category, "confidence": confidence, "evidence": evidence}
