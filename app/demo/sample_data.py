"""Seed clearly synthetic records for offline evaluation and demonstrations."""
from datetime import datetime, timezone
from app.models import Device, Finding, LifecycleRecord, Recommendation

def seed_demo(session) -> int:
    existing = session.query(Device).filter_by(source_kind="synthetic").count()
    if existing:
        return existing
    rows = [
        ("SYNTHETIC • Living room camera", "192.0.2.21", "Acme Devices", "Camera", "MEDIUM", "HIGH", [{"port": 80, "service": "http"}, {"port": 554, "service": "rtsp"}]),
        ("SYNTHETIC • Smart speaker", "192.0.2.34", "Example Audio", "Media device", "LOW", "MEDIUM", [{"port": 8008, "service": "http"}]),
        ("SYNTHETIC • Unknown plug", "192.0.2.55", None, "Unknown", "UNKNOWN", "UNKNOWN", []),
    ]
    for name, ip, vendor, category, confidence, risk, ports in rows:
        device = Device(name=name, ip=ip, vendor=vendor, category=category, confidence=confidence,
                        risk=risk, source_kind="synthetic", lifecycle_status="Unknown",
                        identification_evidence=[{"kind": "synthetic", "value": "Demo-only illustrative evidence"}])
        session.add(device)
        session.flush()
        if "camera" in name.lower():
            session.add(Finding(device_id=device.id, cve_id="CVE-2099-0001", description="Synthetic illustrative vulnerability; not a real advisory.", cvss=9.8, severity="CRITICAL", applicability="confirmed", kev=True, details={"synthetic": True}))
            session.add(LifecycleRecord(device_id=device.id, manufacturer="Acme Devices (synthetic)", product="Cam 1 (synthetic)", support_end_date="2020-01-01", status="End of Support Confirmed", evidence="Synthetic demo record; not a manufacturer claim.", source_url=None))
        if ports:
            session.add(Recommendation(device_id=device.id, text="Review whether the observed services need to be reachable from other LAN devices.", source="synthetic observed services"))
    return len(rows)
