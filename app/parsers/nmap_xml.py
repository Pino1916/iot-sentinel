from xml.etree import ElementTree as ET


def parse_nmap_xml(data: str | bytes) -> list[dict]:
    root = ET.fromstring(data)
    devices = []
    for host in root.findall("host"):
        status = host.find("status")
        if status is not None and status.get("state") != "up":
            continue
        addresses = {node.get("addrtype"): node.get("addr") for node in host.findall("address")}
        names = host.findall("./hostnames/hostname")
        ports = []
        for port in host.findall("./ports/port"):
            state = port.find("state")
            if state is None or state.get("state") != "open":
                continue
            service = port.find("service")
            ports.append({"port": int(port.get("portid", "0")), "protocol": port.get("protocol", "tcp"),
                          "service": service.get("name") if service is not None else None,
                          "product": service.get("product") if service is not None else None,
                          "version": service.get("version") if service is not None else None})
        devices.append({"ip": addresses.get("ipv4"), "mac": addresses.get("mac"),
                        "vendor": next((a.get("vendor") for a in host.findall("address") if a.get("addrtype") == "mac"), None),
                        "hostname": names[0].get("name") if names else None, "ports": ports})
    return devices
