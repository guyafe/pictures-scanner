import cv2
import numpy as np

def detect_picture_bbox(image_data: bytes) -> tuple[int, int, int, int] | None:
    """
    Detects the largest rectangular shape (likely a picture) in the scan.
    Returns (x, y, w, h) or None if no suitable picture is found.
    """
    # Convert bytes to numpy array
    nparr = np.frombuffer(image_data, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    if image is None:
        return None

    # Convert to grayscale
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    # Apply Gaussian blur to reduce noise
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    
    # Edge detection
    # Using Canny with automatic thresholding based on median
    v = np.median(blurred)
    sigma = 0.33
    lower = int(max(0, (1.0 - sigma) * v))
    upper = int(min(255, (1.0 + sigma) * v))
    edged = cv2.Canny(blurred, lower, upper)
    
    # Find contours
    contours, _ = cv2.findContours(edged, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    if not contours:
        return None
    
    # Filter contours by area and shape
    image_area = image.shape[0] * image.shape[1]
    min_area = 0.01 * image_area  # At least 1% of the image
    
    best_bbox = None
    max_area = 0
    
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area > min_area:
            # Approximate the contour to a polygon
            peri = cv2.arcLength(cnt, True)
            approx = cv2.approxPolyDP(cnt, 0.02 * peri, True)
            
            # Check if it's roughly a rectangle (4 points)
            if len(approx) == 4:
                x, y, w, h = cv2.boundingRect(approx)
                if area > max_area:
                    max_area = area
                    best_bbox = (x, y, w, h)
            else:
                # If not exactly 4 points, but large enough, still consider its bounding rect
                x, y, w, h = cv2.boundingRect(cnt)
                if area > max_area:
                    max_area = area
                    best_bbox = (x, y, w, h)
                    
    return best_bbox
