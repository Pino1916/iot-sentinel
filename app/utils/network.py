import ipaddress
from dataclasses import dataclass


@dataclass(frozen=True)
class InterfaceNetwork:
    address: str
    cidr: str


def validate_private_cidr(value: str) -> ipaddress.IPv4Network:
    try:
        network = ipaddress.ip_network(value.strip(), strict=False)
    except ValueError as exc:
        raise ValueError(f"Invalid CIDR range: {value}") from exc
    rfc1918 = ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
    if not isinstance(network, ipaddress.IPv4Network) or not any(network.subnet_of(ipaddress.ip_network(n)) for n in rfc1918):
        raise ValueError("Only private IPv4 networks are allowed (RFC1918).")
    if network.num_addresses > 65536:
        raise ValueError("Range is too large; limit scans to /16 or smaller.")
    return network


def detect_networks() -> list[InterfaceNetwork]:
    """Detect active private IPv4 interfaces portably on Windows, macOS, and Linux."""
    found: dict[str, InterfaceNetwork] = {}
    try:
        import socket
        import psutil
        try:
            interface_stats = psutil.net_if_stats()
        except OSError:
            # Interface addresses can still be useful when a sandbox/OS denies link-status metadata.
            interface_stats = {}
        rfc1918 = tuple(ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))
        for interface, addresses in psutil.net_if_addrs().items():
            stats = interface_stats.get(interface)
            if stats is not None and not stats.isup:
                continue
            for address in addresses:
                if address.family != socket.AF_INET or not address.address or not address.netmask:
                    continue
                try:
                    ip = ipaddress.ip_address(address.address)
                    network = ipaddress.ip_interface(f"{ip}/{address.netmask}").network
                except ValueError:
                    continue
                if ip.is_loopback or ip.is_link_local:
                    continue
                if any(network.subnet_of(private) for private in rfc1918):
                    found[str(network)] = InterfaceNetwork(str(ip), str(network))
    except (ImportError, OSError):
        # Manual --cidr remains available if interface enumeration is unavailable.
        return []
    return list(found.values())
