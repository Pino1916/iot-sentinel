from datetime import datetime, timezone
from app.models import Device, Observation
from app.services.identification import identify

def save_observations(session, scan, observations: list[dict], source_kind: str = "observed") -> list[Device]:
    saved = []
    for item in observations:
        mac = (item.get("mac") or "").lower() or None
        device = session.query(Device).filter_by(mac=mac).first() if mac else None
        if device is None:
            # IP is only a transient hint; a missing/randomized MAC must not merge identities.
            info = identify(item)
            device = Device(mac=mac, source_kind=source_kind, name=info["name"],
                            category=info["category"], confidence=info["confidence"],
                            identification_evidence=info["evidence"])
            session.add(device)
            session.flush()
        else:
            info = identify(item)
            device.ip = item.get("ip") or device.ip
            device.name = item.get("hostname") or device.name
            device.vendor = item.get("vendor") or device.vendor
            device.category, device.confidence = info["category"], info["confidence"]
            device.identification_evidence = info["evidence"]
            device.last_seen = datetime.now(timezone.utc)
        device.ip = item.get("ip") or device.ip
        device.vendor = item.get("vendor") or device.vendor
        device.last_seen = datetime.now(timezone.utc)
        session.add(Observation(device_id=device.id, scan_id=scan.id if scan else None,
                                ip=item.get("ip"), hostname=item.get("hostname"), ports=item.get("ports", [])))
        saved.append(device)
    return saved

def latest_ports(session, device_id: int) -> list[dict]:
    observation = session.query(Observation).filter_by(device_id=device_id).order_by(Observation.observed_at.desc()).first()
    return observation.ports if observation else []
