from abc import ABC, abstractmethod
from dataclasses import dataclass
import httpx
import time
import xml.etree.ElementTree as ET

@dataclass
class ScanResult:
    image_data: bytes
    format: str

class Scanner(ABC):
    @abstractmethod
    def scan(self) -> ScanResult:
        """Performs a scan and returns the result."""
        pass

class ESCLScanner(Scanner):
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")
        if not self.base_url.endswith("/eSCL"):
            self.base_url += "/eSCL"
        
    def scan(self) -> ScanResult:
        with httpx.Client(timeout=30.0) as client:
            # 1. Create a Scan Job
            # For simplicity, we use a basic XML for Xerox C235
            scan_settings = """<?xml version="1.0" encoding="UTF-8"?>
            <scan:ScanSettings xmlns:pwg="http://www.pwg.org/schemas/2010/12/sm" xmlns:scan="http://schemas.hp.com/imaging/escl/2011/05/03">
                <pwg:Version>2.0</pwg:Version>
                <scan:Intent>Document</scan:Intent>
                <pwg:InputSource>Platen</pwg:InputSource>
                <scan:ColorMode>RGB24</scan:ColorMode>
                <pwg:PrintQuality>300</pwg:PrintQuality>
                <scan:Format>image/jpeg</scan:Format>
            </scan:ScanSettings>"""
            
            response = client.post(f"{self.base_url}/ScanJobs", content=scan_settings)
            response.raise_for_status()
            
            # The Location header contains the URL of the created job
            job_url = response.headers.get("Location")
            if not job_url:
                raise RuntimeError("No Location header in ScanJobs response")

            # 2. Wait for the job to be ready and get the document
            # We poll ScannerStatus or just try to get NextDocument
            # For robustness, we'll try to get the document from the job URL
            document_url = f"{job_url}/NextDocument"
            
            # Some scanners need a bit of time
            max_retries = 10
            for i in range(max_retries):
                try:
                    doc_response = client.get(document_url)
                    if doc_response.status_code == 200:
                        return ScanResult(
                            image_data=doc_response.content,
                            format="image/jpeg"
                        )
                    elif doc_response.status_code == 404:
                        # Job might still be processing
                        time.sleep(1)
                        continue
                    else:
                        doc_response.raise_for_status()
                except httpx.HTTPError:
                    if i == max_retries - 1:
                        raise
                    time.sleep(1)
            
            raise RuntimeError("Failed to retrieve scanned document after multiple attempts")
