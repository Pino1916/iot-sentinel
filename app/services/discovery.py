import shutil
import subprocess
import tempfile
from pathlib import Path
from app.core.config import settings
from app.parsers.nmap_xml import parse_nmap_xml
from app.utils.network import validate_private_cidr


def discover(cidr: str, service_detection: bool = False) -> list[dict]:
    network = validate_private_cidr(cidr)
    executable = shutil.which("nmap")
    if not executable:
        raise RuntimeError("Nmap is not installed or not on PATH.")
    with tempfile.TemporaryDirectory(prefix="iot-sentinel-") as tmp:
        output = Path(tmp) / "scan.xml"
        # Probe common IoT/admin TCP ports using Nmap host discovery only.
        # Avoid raw ICMP/UDP probes so normal users need not run as admin/root.
        cmd = [executable, "-sn", "-PS22,53,80,443,554,8008,8080,8443",
               "-oX", str(output), str(network)]
        try:
            subprocess.run(cmd, check=True, timeout=settings.nmap_timeout_seconds,
                           capture_output=True, text=True)
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("Host discovery timed out. Try a smaller CIDR range or inspect router client isolation.") from exc
        except subprocess.CalledProcessError as exc:
            message = (exc.stderr or exc.stdout or "").strip()
            if "root" in message.lower() or "raw-socket" in message.lower():
                raise RuntimeError("Nmap lacks packet privileges for one or more probes. The selected TCP connect probes may still work on this OS; check Nmap output and do not run this app as root/administrator.") from exc
            raise RuntimeError(f"Nmap failed: {message or 'see system logs'}") from exc
        devices = parse_nmap_xml(output.read_bytes())
        if service_detection and devices:
            ips = [d["ip"] for d in devices if d.get("ip")]
            output.unlink(missing_ok=True)
            cmd = [executable, "-sT", "-sV", "--version-light", "--top-ports", "100", "--host-timeout", "60s", "-oX", str(output), *ips]
            try:
                subprocess.run(cmd, check=True, timeout=settings.nmap_timeout_seconds,
                               capture_output=True, text=True)
            except subprocess.CalledProcessError as exc:
                raise RuntimeError(f"Nmap service scan failed: {(exc.stderr or '').strip()}") from exc
            by_ip = {d.get("ip"): d for d in parse_nmap_xml(output.read_bytes())}
            for device in devices:
                if device.get("ip") in by_ip:
                    device["ports"] = by_ip[device["ip"]]["ports"]
    return devices
