import sys
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QPushButton, QListWidget, QTextEdit, QLabel, QSplitter
)
from PySide6.QtCore import Qt, QThread, Signal
from picturesscanner.discovery import scan_network, ScannerDevice

class ScanWorker(QThread):
    finished = Signal(list)

    def run(self):
        # Using a 5-second scan. By default, driverless_only=True in scan_network.
        devices = scan_network(duration=5)
        self.finished.emit(devices)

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

        # Middle Section: Splitter for List and Details
        splitter = QSplitter(Qt.Horizontal)
        
        # Scanner List
        self.scanner_list = QListWidget()
        self.scanner_list.itemSelectionChanged.connect(self.show_details)
        splitter.addWidget(self.scanner_list)

        # Detail Widget
        self.detail_view = QTextEdit()
        self.detail_view.setReadOnly(True)
        self.detail_view.setPlaceholderText("Select a scanner to see details...")
        splitter.addWidget(self.detail_view)

        # Set initial sizes for splitter
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        
        main_layout.addWidget(splitter)

        # Status Bar
        self.statusBar().showMessage("Ready")

        self.scanners: list[ScannerDevice] = []
        self.worker = None

    def start_scan(self):
        self.find_button.setEnabled(False)
        self.find_button.setText("SCANNING...")
        self.scanner_list.clear()
        self.detail_view.clear()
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

def run_ui():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
