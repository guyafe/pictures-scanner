import numpy as np
import cv2
from picturesscanner.image_processing import detect_picture_bbox

def test_detect_picture_bbox_no_image():
    assert detect_picture_bbox(b"not-an-image") is None

def test_detect_picture_bbox_simple_rect():
    # Create a white image with a black rectangle in the middle
    height, width = 1000, 1000
    image = np.full((height, width, 3), 255, dtype=np.uint8)
    
    # Draw a black rectangle
    rect_x, rect_y, rect_w, rect_h = 200, 200, 400, 300
    cv2.rectangle(image, (rect_x, rect_y), (rect_x + rect_w, rect_y + rect_h), (0, 0, 0), -1)
    
    # Encode to JPEG
    _, buffer = cv2.imencode(".jpg", image)
    image_data = buffer.tobytes()
    
    bbox = detect_picture_bbox(image_data)
    
    assert bbox is not None
    x, y, w, h = bbox
    
    # Check if detected bbox is close to original
    assert abs(x - rect_x) < 10
    assert abs(y - rect_y) < 10
    assert abs(w - rect_w) < 10
    assert abs(h - rect_h) < 10

def test_detect_picture_bbox_too_small():
    # Create a white image with a very small black rectangle
    height, width = 1000, 1000
    image = np.full((height, width, 3), 255, dtype=np.uint8)
    
    # 5x5 rectangle is < 1% of 1000x1000
    cv2.rectangle(image, (200, 200), (205, 205), (0, 0, 0), -1)
    
    _, buffer = cv2.imencode(".jpg", image)
    image_data = buffer.tobytes()
    
    bbox = detect_picture_bbox(image_data)
    assert bbox is None

def test_detect_picture_bbox_corrupted_image():
    # Test with random bytes that are not a valid image
    # cv2.imdecode should return None, and our function should return None
    assert detect_picture_bbox(b"Definitely not an image") is None
