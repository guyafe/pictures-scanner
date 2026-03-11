import sys
import time
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QPushButton, QListWidget, QTextEdit, QLabel, QSplitter, QFrame
)
from PySide6.QtCore import Qt, QThread, Signal
from picturesscanner.discovery import scan_network, ScannerDevice

class ScanWorker(QThread):
    finished = Signal(list)

    def run(self):
        # Using a 5-second scan. By default, driverless_only=True in scan_network.
        devices = scan_network(duration=5)
        self.finished.emit(devices)

class ScanActionWorker(QThread):
    finished = Signal(str)

    def __init__(self, scanner: ScannerDevice):
        super().__init__()
        self.scanner = scanner

    def run(self):
        # Simulating a scan action
        time.sleep(3)
        self.finished.emit(f"Scan completed from {self.scanner.name}.\nImage data: [Simulated binary data]")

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
        self.result_view = QTextEdit()
        self.result_view.setReadOnly(True)
        self.result_view.setPlaceholderText("Scan results will appear here...")
        splitter.addWidget(self.result_view)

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

    def start_scan(self):
        self.find_button.setEnabled(False)
        self.find_button.setText("SCANNING...")
        self.scanner_list.clear()
        self.detail_view.clear()
        self.scan_button.setEnabled(False)
        self.result_view.clear()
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
            self.result_view.clear()
            self.statusBar().showMessage(f"Scanning from {scanner.name}...")

            self.action_worker = ScanActionWorker(scanner)
            self.action_worker.finished.connect(self.on_scan_action_finished)
            self.action_worker.start()

    def on_scan_action_finished(self, result: str):
        self.result_view.setPlainText(result)
        self.scan_button.setEnabled(True)
        self.scan_button.setText("SCAN")
        self.statusBar().showMessage("Scan complete")

def run_ui():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
