import time
from dataclasses import dataclass, field
from typing import Any
from zeroconf import ServiceBrowser, Zeroconf, ServiceListener, ServiceInfo


@dataclass
class ScannerDevice:
    name: str
    server: str
    address: list[str]
    type: str
    properties: dict[str, str] = field(default_factory=dict)

    @property
    def supports_escl(self) -> bool:
        """Checks if the device supports eSCL (driverless scanning)."""
        return "_uscan" in self.type or self.properties.get("rs") == "eSCL"


class ScannerListener(ServiceListener):
    def __init__(self):
        self.scanners: dict[str, ScannerDevice] = {}

    def remove_service(self, zc: Zeroconf, type_: str, name: str) -> None:
        if name in self.scanners:
            del self.scanners[name]

    def add_service(self, zc: Zeroconf, type_: str, name: str) -> None:
        info = zc.get_service_info(type_, name)
        if info:
            self.scanners[name] = self._extract_info(info)

    def update_service(self, zc: Zeroconf, type_: str, name: str) -> None:
        info = zc.get_service_info(type_, name)
        if info:
            self.scanners[name] = self._extract_info(info)

    def _extract_info(self, info: ServiceInfo) -> ScannerDevice:
        properties = {
            k.decode("utf-8") if isinstance(k, bytes) else k: 
            v.decode("utf-8") if isinstance(v, bytes) else v 
            for k, v in info.properties.items()
        }
        return ScannerDevice(
            name=info.name,
            server=info.server,
            address=[f"{addr}:{info.port}" for addr in info.parsed_addresses()],
            properties=properties,
            type=info.type
        )


def scan_network(duration: int = 5, driverless_only: bool = False) -> list[ScannerDevice]:
    """
    Scans the local network for scanners and printers using mDNS (Bonjour/Avahi).
    
    Args:
        duration: How long to scan the network (in seconds).
        driverless_only: If True, returns only scanners supporting eSCL/driverless integration.
        
    Returns:
        A list of ScannerDevice objects.
    """
    zeroconf = Zeroconf()
    listener = ScannerListener()
    
    # Common service types for scanners and printers
    service_types = [
        "_uscan._tcp.local.",        # eSCL (Apple AirScan / Mopria Scan) - Best for driverless
        "_scanner._tcp.local.",      # Generic scanner
        "_ipp._tcp.local.",          # Internet Printing Protocol (often indicates scanner presence in MFPs)
        "_ipps._tcp.local.",         # Secure IPP
        "_pdl-datastream._tcp.local.",
        "_http._tcp.local.",
        "_privet._tcp.local."        # Google Cloud Print / Local API
    ]
    
    browsers = []
    for service_type in service_types:
        browsers.append(ServiceBrowser(zeroconf, service_type, listener))
        
    try:
        time.sleep(duration)
    finally:
        zeroconf.close()
        
    devices = list(listener.scanners.values())
    if driverless_only:
        return [d for d in devices if d.supports_escl]
    return devices
