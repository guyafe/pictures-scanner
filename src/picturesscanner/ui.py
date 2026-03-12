import logging
import sys

from PySide6.QtCore import Qt, QThread, Signal, QRect, QPoint, QSettings
from PySide6.QtGui import QPixmap, QImage, QPainter, QPen, QColor, QMouseEvent
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QListWidget, QLabel, QSplitter, QFrame,
    QScrollArea, QFileDialog
)

from picturesscanner.discovery import scan_network, ScannerDevice
from picturesscanner.image_processing import detect_picture_bbox
from picturesscanner.scanner import ScanResult

logger = logging.getLogger(__name__)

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

class ImageCropWidget(QLabel):
    def __init__(self):
        super().__init__()
        self.setAlignment(Qt.AlignCenter)
        self.setText("Scanned image will appear here...")
        self.original_pixmap: QPixmap | None = None
        self.bbox: QRect | None = None  # In image coordinates
        self.dragging = False
        self.drag_start = QPoint()
        self.handle_size = 10
        self.active_handle = None  # 'tl', 'tr', 'bl', 'br', 'move'

    def set_image(self, pixmap: QPixmap, initial_bbox: tuple[int, int, int, int] | None = None):
        self.original_pixmap = pixmap
        if initial_bbox:
            self.bbox = QRect(*initial_bbox)
        else:
            # Default bbox: 10% margin
            w, h = pixmap.width(), pixmap.height()
            self.bbox = QRect(int(w * 0.1), int(h * 0.1), int(w * 0.8), int(h * 0.8))
        self.update_display()

    def update_display(self):
        if not self.original_pixmap:
            return
        
        # Scale pixmap to fit widget
        scaled_pixmap = self.original_pixmap.scaled(
            self.size(), 
            Qt.KeepAspectRatio, 
            Qt.SmoothTransformation
        )
        self.setPixmap(scaled_pixmap)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_display()

    def get_scale_and_offset(self) -> tuple[float, int, int]:
        if not self.original_pixmap or not self.pixmap():
            return 1.0, 0, 0
        
        pw = self.pixmap().width()
        ph = self.pixmap().height()
        ow = self.original_pixmap.width()
        oh = self.original_pixmap.height()
        
        scale = pw / ow
        offset_x = (self.width() - pw) // 2
        offset_y = (self.height() - ph) // 2
        return scale, offset_x, offset_y

    def image_to_widget(self, rect: QRect) -> QRect:
        scale, ox, oy = self.get_scale_and_offset()
        return QRect(
            int(rect.x() * scale + ox),
            int(rect.y() * scale + oy),
            int(rect.width() * scale),
            int(rect.height() * scale)
        )

    def widget_to_image(self, point: QPoint) -> QPoint:
        scale, ox, oy = self.get_scale_and_offset()
        return QPoint(
            int((point.x() - ox) / scale),
            int((point.y() - oy) / scale)
        )

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self.bbox or not self.pixmap():
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Draw semi-transparent overlay outside bbox
        scale, ox, oy = self.get_scale_and_offset()
        widget_bbox = self.image_to_widget(self.bbox)
        
        overlay_color = QColor(0, 0, 0, 128)
        painter.fillRect(ox, oy, self.pixmap().width(), widget_bbox.y() - oy, overlay_color)
        painter.fillRect(ox, widget_bbox.bottom() + 1, self.pixmap().width(), oy + self.pixmap().height() - widget_bbox.bottom() - 1, overlay_color)
        painter.fillRect(ox, widget_bbox.y(), widget_bbox.x() - ox, widget_bbox.height(), overlay_color)
        painter.fillRect(widget_bbox.right() + 1, widget_bbox.y(), ox + self.pixmap().width() - widget_bbox.right() - 1, widget_bbox.height(), overlay_color)

        # Draw bounding box
        pen = QPen(QColor(0, 255, 0), 2)
        painter.setPen(pen)
        painter.drawRect(widget_bbox)
        
        # Draw handles
        painter.setBrush(QColor(0, 255, 0))
        hs = self.handle_size
        painter.drawRect(widget_bbox.x() - hs//2, widget_bbox.y() - hs//2, hs, hs)
        painter.drawRect(widget_bbox.right() - hs//2, widget_bbox.y() - hs//2, hs, hs)
        painter.drawRect(widget_bbox.x() - hs//2, widget_bbox.bottom() - hs//2, hs, hs)
        painter.drawRect(widget_bbox.right() - hs//2, widget_bbox.bottom() - hs//2, hs, hs)

    def mousePressEvent(self, event: QMouseEvent):
        if not self.bbox:
            return
            
        widget_bbox = self.image_to_widget(self.bbox)
        hs = self.handle_size
        pos = event.pos()
        
        if QRect(widget_bbox.x() - hs, widget_bbox.y() - hs, 2*hs, 2*hs).contains(pos):
            self.active_handle = 'tl'
        elif QRect(widget_bbox.right() - hs, widget_bbox.y() - hs, 2*hs, 2*hs).contains(pos):
            self.active_handle = 'tr'
        elif QRect(widget_bbox.x() - hs, widget_bbox.bottom() - hs, 2*hs, 2*hs).contains(pos):
            self.active_handle = 'bl'
        elif QRect(widget_bbox.right() - hs, widget_bbox.bottom() - hs, 2*hs, 2*hs).contains(pos):
            self.active_handle = 'br'
        elif widget_bbox.contains(pos):
            self.active_handle = 'move'
        else:
            self.active_handle = None
            
        if self.active_handle:
            self.dragging = True
            self.drag_start = pos
            self.initial_bbox = QRect(self.bbox)

    def mouseMoveEvent(self, event: QMouseEvent):
        if not self.dragging or not self.bbox:
            return
            
        delta = self.widget_to_image(event.pos()) - self.widget_to_image(self.drag_start)
        new_bbox = QRect(self.initial_bbox)
        
        if self.active_handle == 'move':
            new_bbox.translate(delta)
        elif self.active_handle == 'tl':
            new_bbox.setTopLeft(self.initial_bbox.topLeft() + delta)
        elif self.active_handle == 'tr':
            new_bbox.setTopRight(self.initial_bbox.topRight() + delta)
        elif self.active_handle == 'bl':
            new_bbox.setBottomLeft(self.initial_bbox.bottomLeft() + delta)
        elif self.active_handle == 'br':
            new_bbox.setBottomRight(self.initial_bbox.bottomRight() + delta)
            
        # Keep within image bounds
        img_rect = QRect(0, 0, self.original_pixmap.width(), self.original_pixmap.height())
        # Normalized bbox to ensure positive width/height
        norm_bbox = new_bbox.normalized()
        self.bbox = norm_bbox.intersected(img_rect)
        self.update()

    def mouseReleaseEvent(self, event: QMouseEvent):
        self.dragging = False
        self.active_handle = None

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pictures Scanner")
        self.resize(800, 600)

        # Main Widget and Layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)

        # Splitter for Left and Right Panels
        splitter = QSplitter(Qt.Horizontal)

        # Left Panel (Scanner List and Find Button)
        left_panel = QFrame()
        left_layout = QVBoxLayout(left_panel)
        
        self.scanner_list = QListWidget()
        self.scanner_list.itemSelectionChanged.connect(self.on_selection_changed)
        left_layout.addWidget(self.scanner_list)

        self.find_button = QPushButton("FIND SCANNERS")
        self.find_button.setFixedHeight(50)
        self.find_button.clicked.connect(self.start_scan)
        left_layout.addWidget(self.find_button)

        splitter.addWidget(left_panel)

        # Right Panel (Image and Buttons)
        right_panel = QFrame()
        right_layout = QVBoxLayout(right_panel)

        self.image_scroll = QScrollArea()
        self.image_scroll.setWidgetResizable(True)
        self.image_display = ImageCropWidget()
        self.image_scroll.setWidget(self.image_display)
        right_layout.addWidget(self.image_scroll)

        buttons_layout = QHBoxLayout()
        
        self.scan_button = QPushButton("SCAN")
        self.scan_button.setFixedHeight(40)
        self.scan_button.setEnabled(False)
        self.scan_button.clicked.connect(self.perform_scan)
        buttons_layout.addWidget(self.scan_button)

        self.save_button = QPushButton("SAVE")
        self.save_button.setFixedHeight(40)
        self.save_button.setEnabled(False)
        self.save_button.clicked.connect(self.save_image)
        buttons_layout.addWidget(self.save_button)

        right_layout.addLayout(buttons_layout)

        splitter.addWidget(right_panel)

        # Set initial sizes for splitter
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        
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
        self.scan_button.setEnabled(False)
        self.save_button.setEnabled(False)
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

    def on_selection_changed(self):
        selected_items = self.scanner_list.selectedItems()
        self.scan_button.setEnabled(len(selected_items) > 0)

    def perform_scan(self):
        selected_items = self.scanner_list.selectedItems()
        if not selected_items:
            return

        index = self.scanner_list.row(selected_items[0])
        if 0 <= index < len(self.scanners):
            scanner = self.scanners[index]
            self.scan_button.setEnabled(False)
            self.save_button.setEnabled(False)
            self.scan_button.setText("SCANNING...")
            self.image_display.clear()
            self.image_display.setText("Scanning...")
            self.statusBar().showMessage(f"Scanning from {scanner.name}...")

            self.action_worker = ScanActionWorker(scanner)
            self.action_worker.finished.connect(self.on_scan_action_finished)
            self.action_worker.start()

    def on_scan_action_finished(self, result: ScanResult | str):
        if isinstance(result, str):
            self.image_display.setText("Scan failed.")
        else:
            logger.debug("Received scan result, data size: %d bytes, format: %s", len(result.image_data), result.format)
            
            # Detect picture bounding box
            bbox = detect_picture_bbox(result.image_data)

            # Load and display the image
            image = QImage.fromData(result.image_data)
            
            if image.isNull():
                logger.error("QImage.fromData failed to load image")
                self.image_display.setText("Failed to load scanned image data.")
            else:
                pixmap = QPixmap.fromImage(image)
                
                self.image_display.set_image(pixmap, bbox)
                self.save_button.setEnabled(True)
                
        self.scan_button.setEnabled(True)
        self.scan_button.setText("SCAN")
        self.statusBar().showMessage("Scan complete")

    def save_image(self):
        if not self.image_display.original_pixmap or not self.image_display.bbox:
            return

        settings = QSettings("PicturesScanner", "PicturesScanner")
        last_dir = settings.value("last_save_dir", "")

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Image",
            last_dir,
            "JPEG Image (*.jpg *.jpeg)"
        )

        if file_path:
            # Ensure .jpg extension if not provided
            if not file_path.lower().endswith(('.jpg', '.jpeg')):
                file_path += ".jpg"

            # Crop the image
            cropped_pixmap = self.image_display.original_pixmap.copy(self.image_display.bbox)
            
            # Save the image
            if cropped_pixmap.save(file_path, "JPEG"):
                import os
                settings.setValue("last_save_dir", os.path.dirname(file_path))
                self.statusBar().showMessage(f"Image saved to {file_path}")
            else:
                self.statusBar().showMessage("Failed to save image")

def run_ui():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
