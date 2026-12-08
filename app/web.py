"""Local dashboard API, including explicit authorized network discovery."""
import socket
from datetime import datetime, timezone

import psutil
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.core.database import SessionLocal, init_db
from app.core.config import settings
from app.models import Device, Scan
from app.services.discovery import discover
from app.services.patchlife_service import record_lifecycle
from app.utils.network import detect_networks, validate_private_cidr
from app.services.web_inventory import dashboard_inventory, save_web_observations

app = FastAPI(title="IoT Sentinel local dashboard", docs_url=None, redoc_url=None)


class ScanRequest(BaseModel):
    cidr: str | None = None
    authorized: bool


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
        rows, latest_scan = dashboard_inventory(session)

    return {
        "host": {"hostname": socket.gethostname(), "ip": host_ip, "mac": host_mac, "interface": interface_name},
        "network": {"cidr": selected.cidr if selected else None, "status": "connected" if selected else "local only"},
        "networks": [{"cidr": network.cidr, "address": network.address} for network in networks],
        "current_scan": ({"id": latest_scan.id, "cidr": latest_scan.cidr,
                          "completed_at": latest_scan.completed_at.isoformat() if latest_scan.completed_at else None,
                          "host_count": latest_scan.host_count} if latest_scan else None),
        "scan_enabled": settings.enable_network_scanning,
        "devices": rows,
    }


@app.post("/api/scan")
def scan_network(request: ScanRequest) -> dict:
    """Discover LAN hosts after the user confirms they are authorized."""
    if not settings.enable_network_scanning:
        raise HTTPException(status_code=503, detail="Network scanning is disabled on this deployment.")
    if not request.authorized:
        raise HTTPException(status_code=403, detail="Authorization is required before scanning.")

    candidates = detect_networks()
    raw_cidr = request.cidr or (candidates[0].cidr if candidates else None)
    if not raw_cidr:
        raise HTTPException(status_code=422, detail="Enter the private IPv4 CIDR for the network you are authorized to scan.")
    try:
        cidr = str(validate_private_cidr(raw_cidr))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    with SessionLocal() as session:
        scan = Scan(cidr=cidr)
        session.add(scan)
        session.commit()
        try:
            observations = discover(cidr, web_probe=True)
            devices = save_web_observations(session, scan, observations)
            for device in devices:
                try:
                    record_lifecycle(session, device)
                except Exception:
                    # Patchlife is enrichment only; a data-source failure must
                    # never fail or roll back a network scan.
                    continue
            scan.status = "complete"
            scan.host_count = len(devices)
            scan.completed_at = datetime.now(timezone.utc)
            session.commit()
            return {"scan_id": scan.id, "cidr": cidr, "host_count": len(devices), "status": scan.status}
        except Exception as exc:
            session.rollback()
            failed_scan = session.get(Scan, scan.id)
            if failed_scan:
                failed_scan.status = "failed"
                failed_scan.details = str(exc)
                failed_scan.completed_at = datetime.now(timezone.utc)
                session.commit()
            raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/patchlife/refresh")
def refresh_patchlife() -> dict:
    """Enrich existing CLI/web inventory from Patchlife without starting a scan."""
    matched = 0
    with SessionLocal() as session:
        devices = session.query(Device).order_by(Device.id).all()
        for device in devices:
            try:
                matched += int(record_lifecycle(session, device))
            except Exception:
                # Lifecycle enrichment is best-effort; preserve inventory on feed errors.
                continue
        session.commit()
        return {"matched": matched, "devices_checked": len(devices), "status": "complete"}
