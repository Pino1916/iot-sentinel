import socket
import sys
from types import SimpleNamespace

from app.utils.network import detect_networks


def test_detect_networks_uses_portable_interface_addresses(monkeypatch):
    fake_psutil = SimpleNamespace(
        net_if_stats=lambda: {"Wi-Fi": SimpleNamespace(isup=True), "loopback": SimpleNamespace(isup=True)},
        net_if_addrs=lambda: {
            "Wi-Fi": [SimpleNamespace(family=socket.AF_INET, address="192.168.1.20", netmask="255.255.255.0")],
            "loopback": [SimpleNamespace(family=socket.AF_INET, address="127.0.0.1", netmask="255.0.0.0")],
        },
    )
    monkeypatch.setitem(sys.modules, "psutil", fake_psutil)
    assert [(network.address, network.cidr) for network in detect_networks()] == [
        ("192.168.1.20", "192.168.1.0/24")
    ]


def test_detect_networks_tolerates_unavailable_link_status(monkeypatch):
    def denied_status():
        raise PermissionError("restricted by host environment")

    fake_psutil = SimpleNamespace(
        net_if_stats=denied_status,
        net_if_addrs=lambda: {
            "Ethernet": [SimpleNamespace(family=socket.AF_INET, address="10.1.2.3", netmask="255.255.255.0")]
        },
    )
    monkeypatch.setitem(sys.modules, "psutil", fake_psutil)
    assert [(network.address, network.cidr) for network in detect_networks()] == [
        ("10.1.2.3", "10.1.2.0/24")
    ]
