"""Read-only local API used by the IoT Sentinel dashboard."""
import socket

import psutil
from fastapi import FastAPI

from app.core.database import SessionLocal, init_db
from app.models import Device
from app.utils.network import detect_networks

app = FastAPI(title="IoT Sentinel local dashboard", docs_url=None, redoc_url=None)


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/api/dashboard")
def dashboard() -> dict:
    networks = detect_networks()
    selected = networks[0] if networks else None
    host_ip = selected.address if selected else None
    host_mac = None
    interface_name = None
    if host_ip:
        for interface, addresses in psutil.net_if_addrs().items():
            if any(address.address == host_ip for address in addresses):
                interface_name = interface
                link_family = getattr(psutil, "AF_LINK", object())
                mac = next((a.address for a in addresses if a.family == link_family), None)
                if mac and mac not in {"00:00:00:00:00:00", "00-00-00-00-00-00"}:
                    host_mac = mac
                break

    with SessionLocal() as session:
        devices = session.query(Device).order_by(Device.id).all()
        rows = [{
            "id": device.id,
            "name": device.name,
            "ip": device.ip,
            "mac": device.mac,
            "vendor": device.vendor,
            "category": device.category,
            "confidence": device.confidence,
            "risk": device.risk,
            "source_kind": device.source_kind,
            "last_seen": device.last_seen.isoformat() if device.last_seen else None,
        } for device in devices]

    return {
        "host": {"hostname": socket.gethostname(), "ip": host_ip, "mac": host_mac, "interface": interface_name},
        "network": {"cidr": selected.cidr if selected else None, "status": "connected" if selected else "local only"},
        "devices": rows,
    }
