import pytest
import respx
import httpx
from picturesscanner.scanner import ESCLScanner, ScanResult

@respx.mock(base_url="http://10.0.0.21/eSCL")
def test_escl_scanner_success(respx_mock):
    scanner = ESCLScanner("http://10.0.0.21")
    
    # Mocking ScanJobs POST
    scan_jobs_route = respx_mock.post("/ScanJobs").respond(
        201, 
        headers={"Location": "http://10.0.0.21/eSCL/ScanJobs/123"}
    )
    
    # Mocking NextDocument GET
    next_doc_route = respx_mock.get("/ScanJobs/123/NextDocument").respond(
        200,
        content=b"fake-image-data",
        headers={"Content-Type": "image/jpeg"}
    )
    
    result = scanner.scan()
    
    assert result.image_data == b"fake-image-data"
    assert result.format == "image/jpeg"
    assert scan_jobs_route.called
    assert next_doc_route.called

@respx.mock(base_url="http://10.0.0.21/eSCL")
def test_escl_scanner_retry(respx_mock):
    scanner = ESCLScanner("http://10.0.0.21")
    
    respx_mock.post("/ScanJobs").respond(
        201, 
        headers={"Location": "http://10.0.0.21/eSCL/ScanJobs/123"}
    )
    
    # First attempt 404, second attempt 200
    respx_mock.get("/ScanJobs/123/NextDocument").side_effect = [
        httpx.Response(404),
        httpx.Response(200, content=b"fake-image-data", headers={"Content-Type": "image/jpeg"})
    ]
    
    # Need to monkeypatch time.sleep to speed up tests
    import time
    from unittest.mock import patch
    with patch("time.sleep"):
        result = scanner.scan()
    
    assert result.image_data == b"fake-image-data"

def test_escl_scanner_failure(respx_mock):
    scanner = ESCLScanner("http://10.0.0.21")
    
    respx_mock.post("http://10.0.0.21/eSCL/ScanJobs").respond(500)
    
    with pytest.raises(httpx.HTTPStatusError):
        scanner.scan()
