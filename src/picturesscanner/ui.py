import sys
import time
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QPushButton, QListWidget, QTextEdit, QLabel, QSplitter, QFrame,
    QScrollArea
)
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QPixmap, QImage
from picturesscanner.discovery import scan_network, ScannerDevice
from picturesscanner.scanner import ScanResult

class ScanWorker(QThread):
    finished = Signal(list)

    def run(self):
        # Using a 5-second scan. By default, driverless_only=True in scan_network.
        devices = scan_network(duration=5)
        self.finished.emit(devices)

class ScanActionWorker(QThread):
    finished = Signal(object)  # Emits ScanResult or str (error)

    def __init__(self, scanner_device: ScannerDevice):
        super().__init__()
        self.scanner_device = scanner_device

    def run(self):
        try:
            scanner = self.scanner_device.get_scanner_instance()
            if not scanner:
                self.finished.emit(f"Error: Could not create scanner instance for {self.scanner_device.name}")
                return

            result = scanner.scan()
            self.finished.emit(result)
        except Exception as e:
            self.finished.emit(f"Scan failed: {str(e)}")

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pictures Scanner")
        self.resize(800, 600)

        # Main Widget and Layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        # Top Section: Find Button
        self.find_button = QPushButton("FIND SCANNERS")
        self.find_button.setFixedHeight(50)
        self.find_button.clicked.connect(self.start_scan)
        main_layout.addWidget(self.find_button)

        # Middle Section: Splitter for List, Details and Result
        splitter = QSplitter(Qt.Horizontal)
        
        # Scanner List
        self.scanner_list = QListWidget()
        self.scanner_list.itemSelectionChanged.connect(self.show_details)
        splitter.addWidget(self.scanner_list)

        # Details Section Widget (Container for text and button)
        details_container = QFrame()
        details_layout = QVBoxLayout(details_container)
        
        self.detail_view = QTextEdit()
        self.detail_view.setReadOnly(True)
        self.detail_view.setPlaceholderText("Select a scanner to see details...")
        details_layout.addWidget(self.detail_view)

        self.scan_button = QPushButton("SCAN")
        self.scan_button.setFixedHeight(40)
        self.scan_button.setEnabled(False)
        self.scan_button.clicked.connect(self.perform_scan)
        details_layout.addWidget(self.scan_button)

        splitter.addWidget(details_container)

        # Result Widget
        self.result_container = QWidget()
        result_layout = QVBoxLayout(self.result_container)
        
        self.result_info = QTextEdit()
        self.result_info.setReadOnly(True)
        self.result_info.setFixedHeight(100)
        self.result_info.setPlaceholderText("Scan metadata will appear here...")
        result_layout.addWidget(self.result_info)

        self.image_scroll = QScrollArea()
        self.image_scroll.setWidgetResizable(True)
        self.image_display = QLabel()
        self.image_display.setAlignment(Qt.AlignCenter)
        self.image_display.setText("Scanned image will appear here...")
        self.image_scroll.setWidget(self.image_display)
        result_layout.addWidget(self.image_scroll)

        splitter.addWidget(self.result_container)

        # Set initial sizes for splitter
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 2)
        
        main_layout.addWidget(splitter)

        # Status Bar
        self.statusBar().showMessage("Ready")

        self.scanners: list[ScannerDevice] = []
        self.worker = None
        self.action_worker = None

        # Start scanning for scanners automatically on startup
        self.start_scan()

    def start_scan(self):
        self.find_button.setEnabled(False)
        self.find_button.setText("SCANNING...")
        self.scanner_list.clear()
        self.detail_view.clear()
        self.scan_button.setEnabled(False)
        self.result_info.clear()
        self.image_display.clear()
        self.image_display.setText("Scanned image will appear here...")
        self.statusBar().showMessage("Scanning for scanners...")

        self.worker = ScanWorker()
        self.worker.finished.connect(self.on_scan_finished)
        self.worker.start()

    def on_scan_finished(self, scanners: list[ScannerDevice]):
        self.scanners = scanners
        self.find_button.setEnabled(True)
        self.find_button.setText("FIND SCANNERS")
        self.statusBar().showMessage(f"Found {len(scanners)} scanner(s)")

        for scanner in scanners:
            self.scanner_list.addItem(scanner.name)

    def show_details(self):
        selected_items = self.scanner_list.selectedItems()
        if not selected_items:
            return

        index = self.scanner_list.row(selected_items[0])
        if 0 <= index < len(self.scanners):
            scanner = self.scanners[index]
            details = [
                f"<b>Name:</b> {scanner.name}",
                f"<b>Server:</b> {scanner.server}",
                f"<b>Type:</b> {scanner.type}",
                f"<b>Addresses:</b> {', '.join(scanner.address)}",
                "<b>Properties:</b>"
            ]
            for key, value in scanner.properties.items():
                details.append(f"  - {key}: {value}")
            
            self.detail_view.setHtml("<br>".join(details))
            self.scan_button.setEnabled(True)

    def perform_scan(self):
        selected_items = self.scanner_list.selectedItems()
        if not selected_items:
            return

        index = self.scanner_list.row(selected_items[0])
        if 0 <= index < len(self.scanners):
            scanner = self.scanners[index]
            self.scan_button.setEnabled(False)
            self.scan_button.setText("SCANNING...")
            self.result_info.clear()
            self.image_display.clear()
            self.image_display.setText("Scanning...")
            self.statusBar().showMessage(f"Scanning from {scanner.name}...")

            self.action_worker = ScanActionWorker(scanner)
            self.action_worker.finished.connect(self.on_scan_action_finished)
            self.action_worker.start()

    def on_scan_action_finished(self, result: ScanResult | str):
        if isinstance(result, str):
            self.result_info.setPlainText(result)
            self.image_display.setText("Scan failed.")
        else:
            self.result_info.setPlainText(
                f"Format: {result.format}\n"
                f"Size: {len(result.image_data)} bytes"
            )
            
            # Load and display the image
            image = QImage.fromData(result.image_data)
            if image.isNull():
                self.image_display.setText("Failed to load scanned image data.")
            else:
                pixmap = QPixmap.fromImage(image)
                # Scale down for initial view if too large, but keep aspect ratio
                scaled_pixmap = pixmap.scaled(
                    self.image_scroll.size(), 
                    Qt.KeepAspectRatio, 
                    Qt.SmoothTransformation
                )
                self.image_display.setPixmap(scaled_pixmap)
                
        self.scan_button.setEnabled(True)
        self.scan_button.setText("SCAN")
        self.statusBar().showMessage("Scan complete")

def run_ui():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
