from unittest.mock import MagicMock, patch
from picturesscanner.discovery import ScannerListener, scan_network


def test_scanner_listener_add_service():
    listener = ScannerListener()
    zc = MagicMock()
    
    # Mock ServiceInfo
    info = MagicMock()
    info.name = "Test Scanner._scanner._tcp.local."
    info.server = "scanner.local."
    info.port = 80
    info.parsed_addresses.return_value = ["192.168.1.100"]
    info.properties = {b"txtvers": b"1", b"ty": b"Test Brand"}
    info.type = "_scanner._tcp.local."
    
    zc.get_service_info.return_value = info
    
    listener.add_service(zc, "_scanner._tcp.local.", info.name)
    
    assert info.name in listener.scanners
    device = listener.scanners[info.name]
    assert device.name == info.name
    assert device.properties["ty"] == "Test Brand"
    assert device.address == ["192.168.1.100:80"]


@patch('picturesscanner.discovery.Zeroconf')
@patch('picturesscanner.discovery.ServiceBrowser')
@patch('time.sleep')
def test_scan_network(mock_sleep, mock_browser, mock_zeroconf):
    # This test ensures scan_network calls the expected zeroconf methods
    devices = scan_network(duration=1)
    
    assert mock_zeroconf.called
    assert mock_browser.called
    mock_sleep.assert_called_once_with(1)
    assert isinstance(devices, list)
