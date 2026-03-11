import logging

import cv2
import numpy as np

logger = logging.getLogger(__name__)


def detect_picture_bbox(image_data: bytes) -> tuple[int, int, int, int] | None:
    """
    Detects the largest rectangular shape (likely a picture) in the scan.
    Returns (x, y, w, h) or None if no suitable picture is found.

    Uses Otsu thresholding with morphological operations to robustly
    separate the photo from the (typically white) scanner bed.
    """
    logger.debug("Image data size: %d bytes", len(image_data))
    if len(image_data) > 0:
        logger.debug("First 16 bytes: %s", image_data[:16].hex())
    
    nparr = np.frombuffer(image_data, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if image is None:
        logger.error("Failed to decode image. Data might be corrupted or in an unsupported format.")
        return None

    image_h, image_w = image.shape[:2]
    image_area = image_h * image_w

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # Apply Gaussian blur to reduce noise and scanner artifacts
    blurred = cv2.GaussianBlur(gray, (7, 7), 0)

    # Otsu threshold to separate foreground (photo) from background (scanner bed)
    _, binary = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    # Morphological close to fill gaps within the photo region
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (25, 25))
    closed = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)

    # Morphological open to remove small noise
    kernel_open = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15))
    opened = cv2.morphologyEx(closed, cv2.MORPH_OPEN, kernel_open)

    contours, _ = cv2.findContours(opened, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    if not contours:
        return None

    min_area = 0.01 * image_area
    max_allowed_area = 0.98 * image_area

    best_bbox = None
    max_area = 0

    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < min_area or area > max_allowed_area:
            continue
        if area > max_area:
            max_area = area
            x, y, w, h = cv2.boundingRect(cnt)
            best_bbox = (x, y, w, h)

    if best_bbox is not None:
        x, y, w, h = best_bbox
        logger.debug("Detected bounding box: x=%d, y=%d, w=%d, h=%d", x, y, w, h)
    else:
        logger.debug("No bounding box detected")

    return best_bbox
