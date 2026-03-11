from unittest.mock import MagicMock, patch
from PySide6.QtWidgets import QApplication
import pytest
import sys
from picturesscanner.ui import MainWindow
from picturesscanner.discovery import ScannerDevice
from picturesscanner.scanner import ScanResult

# Create QApplication once for all tests
@pytest.fixture(scope="session")
def q_app():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    yield app

@patch('picturesscanner.ui.ScanWorker')
def test_main_window_init(mock_worker_class, q_app):
    mock_worker = MagicMock()
    mock_worker_class.return_value = mock_worker
    window = MainWindow()
    assert window.windowTitle() == "Pictures Scanner"
    assert window.find_button.text() == "SCANNING..."
    assert window.scanner_list.count() == 0
    assert mock_worker.start.called

@patch('picturesscanner.ui.ScanWorker')
def test_start_scan(mock_worker_class, q_app):
    mock_worker = MagicMock()
    mock_worker_class.return_value = mock_worker
    
    window = MainWindow()
    # It's already called in __init__, but let's clear and call again to test explicit call
    mock_worker.start.reset_mock()
    window.start_scan()
    
    assert window.find_button.text() == "SCANNING..."
    assert not window.find_button.isEnabled()
    assert mock_worker.start.called

def test_on_scan_finished(q_app):
    with patch('picturesscanner.ui.ScanWorker'):
        window = MainWindow()
    mock_devices = [
        ScannerDevice(name="Scanner 1", server="s1.local.", address=["1.1.1.1:80"], type="_uscan._tcp.local.", properties={"mf": "HP"}),
        ScannerDevice(name="Scanner 2", server="s2.local.", address=["2.2.2.2:80"], type="_uscan._tcp.local.", properties={"mf": "Canon"})
    ]
    
    window.on_scan_finished(mock_devices)
    
    assert window.find_button.isEnabled()
    assert window.find_button.text() == "FIND SCANNERS"
    assert window.scanner_list.count() == 2
    assert window.scanner_list.item(0).text() == "Scanner 1"
    assert window.scanner_list.item(1).text() == "Scanner 2"

def test_show_details(q_app):
    with patch('picturesscanner.ui.ScanWorker'):
        window = MainWindow()
    mock_devices = [
        ScannerDevice(name="Scanner 1", server="s1.local.", address=["1.1.1.1:80"], type="_uscan._tcp.local.", properties={"mf": "HP"})
    ]
    window.on_scan_finished(mock_devices)
    
    # Select the first item
    window.scanner_list.setCurrentRow(0)
    
    details = window.detail_view.toHtml()
    assert "Scanner 1" in details
    assert "s1.local." in details
    assert "HP" in details
    assert window.scan_button.isEnabled()

@patch('picturesscanner.ui.ScanActionWorker')
def test_perform_scan(mock_action_worker_class, q_app):
    mock_worker = MagicMock()
    mock_action_worker_class.return_value = mock_worker
    
    with patch('picturesscanner.ui.ScanWorker'):
        window = MainWindow()
    mock_devices = [
        ScannerDevice(name="Scanner 1", server="s1.local.", address=["1.1.1.1:80"], type="_uscan._tcp.local.", properties={"mf": "HP"})
    ]
    window.on_scan_finished(mock_devices)
    window.scanner_list.setCurrentRow(0)
    
    window.perform_scan()
    
    assert window.scan_button.text() == "SCANNING..."
    assert not window.scan_button.isEnabled()
    assert mock_worker.start.called

def test_on_scan_action_finished_error(q_app):
    with patch('picturesscanner.ui.ScanWorker'):
        window = MainWindow()
    window.on_scan_action_finished("Scan error message")
    
    assert window.result_info.toPlainText() == "Scan error message"
    assert window.image_display.text() == "Scan failed."
    assert window.scan_button.isEnabled()
    assert window.scan_button.text() == "SCAN"

def test_on_scan_action_finished_success(q_app):
    with patch('picturesscanner.ui.ScanWorker'):
        window = MainWindow()
    # Mock some JPEG data (or just random bytes that won't load as image, but we can check the text)
    result = ScanResult(image_data=b"fake-image-data", format="image/jpeg")
    window.on_scan_action_finished(result)
    
    assert "image/jpeg" in window.result_info.toPlainText()
    assert "15 bytes" in window.result_info.toPlainText()
    # Since b"fake-image-data" is not a valid image, image_display should show error text
    assert window.image_display.text() == "Failed to load scanned image data."
    assert window.scan_button.isEnabled()
