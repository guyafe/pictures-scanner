from abc import ABC, abstractmethod
from dataclasses import dataclass
import httpx
import time
import xml.etree.ElementTree as ET
import logging

logger = logging.getLogger(__name__)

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
            # 0. Check capabilities for JPEG support
            try:
                logger.debug("Checking scanner capabilities at %s/ScannerCapabilities", self.base_url)
                caps_response = client.get(f"{self.base_url}/ScannerCapabilities")
                caps_response.raise_for_status()
                if "image/jpeg" not in caps_response.text:
                    logger.debug("ScannerCapabilities body: %s", caps_response.text)
                    raise RuntimeError("Scanner does not support image/jpeg")
            except Exception as e:
                logger.warning("Could not verify JPEG support via ScannerCapabilities: %s. Proceeding anyway...", e)

            # 1. Create a Scan Job
            # Lexmark scanners often require pwg:DocumentFormat instead of or in addition to scan:Format
            # We'll use both to be safe and use standard namespaces.
            scan_settings = """<?xml version="1.0" encoding="UTF-8"?>
            <scan:ScanSettings xmlns:pwg="http://www.pwg.org/schemas/2010/12/sm" xmlns:scan="http://schemas.hp.com/imaging/escl/2011/05/03">
                <pwg:Version>2.0</pwg:Version>
                <scan:Intent>Document</scan:Intent>
                <pwg:InputSource>Platen</pwg:InputSource>
                <scan:ColorMode>RGB24</scan:ColorMode>
                <pwg:PrintQuality>300</pwg:PrintQuality>
                <pwg:DocumentFormat>image/jpeg</pwg:DocumentFormat>
                <scan:Format>image/jpeg</scan:Format>
            </scan:ScanSettings>"""
            
            logger.debug("Creating Scan Job at %s/ScanJobs", self.base_url)
            response = client.post(f"{self.base_url}/ScanJobs", content=scan_settings)
            logger.debug("ScanJobs response status: %d", response.status_code)
            if response.status_code >= 400:
                logger.error("ScanJobs failed with status %d, body: %s", response.status_code, response.text)
            response.raise_for_status()
            
            # The Location header contains the URL of the created job
            job_url = response.headers.get("Location")
            logger.debug("ScanJob Location: %s", job_url)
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
                    logger.debug("Attempt %d: Getting document from %s", i + 1, document_url)
                    doc_response = client.get(document_url)
                    logger.debug("NextDocument response status: %d, content-type: %s", 
                                 doc_response.status_code, doc_response.headers.get("Content-Type"))
                    if doc_response.status_code == 200:
                        content_type = doc_response.headers.get("Content-Type", "")
                        logger.debug("Received %d bytes of image data, content-type: %s", len(doc_response.content), content_type)
                        
                        if "image/jpeg" not in content_type and "image/jpg" not in content_type:
                            logger.error("Scanner returned unexpected format: %s. Expected image/jpeg", content_type)
                            raise RuntimeError(f"Unexpected scan format: {content_type}. Expected image/jpeg")

                        return ScanResult(
                            image_data=doc_response.content,
                            format=content_type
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
