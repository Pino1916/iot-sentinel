from datetime import date
from app.parsers.nmap_xml import parse_nmap_xml
from app.services.identification import identify
from app.services.lifecycle import classify_lifecycle
from app.services.risk_engine import assess
from app.utils.network import validate_private_cidr

def test_private_cidr_validation():
    assert str(validate_private_cidr("192.168.1.12/24")) == "192.168.1.0/24"
    for value in ("8.8.8.0/24", "100.64.0.0/10", "192.168.0.0/15", "not-cidr", "10.0.0.0/8"):
        try: validate_private_cidr(value)
        except ValueError: pass
        else: raise AssertionError(f"accepted invalid range {value}")

def test_parse_nmap_xml():
    xml = '''<nmaprun><host><status state="up"/><address addr="192.168.1.2" addrtype="ipv4"/><address addr="AA:BB:CC:DD:EE:FF" addrtype="mac" vendor="Maker"/><hostnames><hostname name="plug"/></hostnames><ports><port protocol="tcp" portid="80"><state state="open"/><service name="http" product="Web" version="1"/></port><port protocol="tcp" portid="23"><state state="closed"/></port></ports></host></nmaprun>'''
    rows = parse_nmap_xml(xml)
    assert rows[0]["ip"] == "192.168.1.2" and rows[0]["vendor"] == "Maker"
    assert rows[0]["ports"] == [{"port": 80, "protocol": "tcp", "service": "http", "product": "Web", "version": "1"}]

def test_identification_and_risk():
    assert identify({"vendor": "Acme"})["confidence"] == "UNKNOWN"
    result = assess({"ports": []}, [{"cve_id": "CVE-X", "applicability": "confirmed", "cvss": 9.8, "kev": True}])
    assert result["risk"] == "CRITICAL" and "CVE-X" in result["explanation"][0]

def test_lifecycle_classification():
    today = date(2026, 1, 1)
    assert classify_lifecycle(None, today) == "Unknown"
    assert classify_lifecycle("2026-02-01", today) == "Support Ending Soon"
    assert classify_lifecycle("2025-01-01", today) == "End of Support Confirmed"
