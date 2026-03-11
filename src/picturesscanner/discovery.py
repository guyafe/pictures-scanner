import time
from dataclasses import dataclass, field
from typing import Any
from zeroconf import ServiceBrowser, Zeroconf, ServiceListener, ServiceInfo
from picturesscanner.scanner import Scanner, ESCLScanner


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
        return "_uscan" in self.type or self.properties.get("rs") == "eSCL" or "eSCL" in self.properties.get("adminurl", "")

    @property
    def supports_jpeg(self) -> bool:
        """Checks if the device explicitly supports JPEG in its advertised capabilities."""
        # 'ty' (type) or 'pdl' (page description languages) often contain supported formats
        ty = self.properties.get("ty", "").lower()
        pdl = self.properties.get("pdl", "").lower()
        return "jpeg" in ty or "jpeg" in pdl or "jpg" in ty or "jpg" in pdl

    def get_scanner_instance(self) -> Scanner | None:
        """Returns a Scanner instance for the device."""
        if self.supports_escl and self.supports_jpeg:
            # We use the first address available. Typically it's 10.0.0.x:80
            if self.address:
                # Some devices might need http:// prefix
                addr = self.address[0]
                if not addr.startswith("http"):
                    addr = f"http://{addr}"
                return ESCLScanner(addr)
        return None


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


def scan_network(duration: int = 5, driverless_only: bool = True) -> list[ScannerDevice]:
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
    
    # Service types for scanners.
    # We prioritize _uscan (eSCL) as it's the modern standard for driverless scanning.
    service_types = [
        "_uscan._tcp.local.",        # eSCL (Apple AirScan / Mopria Scan)
        "_scanner._tcp.local.",      # Generic scanner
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
