from __future__ import annotations

from collections import defaultdict, deque
from datetime import datetime, timezone
import logging
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from time import time
from urllib.parse import parse_qs, urlparse

from lxml import etree

from database import customers_from_database_xml, sync_database_from_xml
from xml_service import (
    BASE_DIR,
    XmlConflictError,
    XmlValidationError,
    create_customer,
    delete_customer,
    error_xml,
    get_customer,
    list_customers,
    replace_customer,
    to_xml,
    transform_report,
)

API_KEY = os.environ.get("CRM_API_KEY", "demo-crm-key")
RATE_LIMIT_REQUESTS = int(os.environ.get("CRM_RATE_LIMIT_REQUESTS", "120"))
RATE_LIMIT_WINDOW_SECONDS = int(os.environ.get("CRM_RATE_LIMIT_WINDOW_SECONDS", "60"))
LOG_FILE = BASE_DIR / "logs" / "api.log"
LOG_FILE.parent.mkdir(exist_ok=True)

logging.basicConfig(
    filename=str(LOG_FILE),
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
API_LOGGER = logging.getLogger("xml_crm_api")
RATE_LIMIT_BUCKETS: defaultdict[str, deque[float]] = defaultdict(deque)


class CRMHandler(BaseHTTPRequestHandler):
    server_version = "XMLCRM/1.0"

    def send_xml(self, status: int, body: bytes, content_type: str = "application/xml") -> None:
        self.log_api_event(status)
        self.send_response(status)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_api_event(self, status: int) -> None:
        API_LOGGER.info(
            "%s %s %s %s %s",
            self.client_address[0],
            self.command,
            self.path,
            status,
            datetime.now(timezone.utc).isoformat(),
        )

    def log_message(self, format: str, *args: object) -> None:
        API_LOGGER.info("server %s", format % args)

    def read_body(self) -> bytes:
        length = int(self.headers.get("Content-Length", "0"))
        return self.rfile.read(length)

    def is_authorized(self) -> bool:
        return self.headers.get("X-API-Key") == API_KEY

    def require_api_key(self) -> bool:
        if self.is_authorized():
            return True
        self.send_xml(401, error_xml(401, "Unauthorized: missing or invalid X-API-Key header"))
        return False

    def is_rate_limited(self) -> bool:
        client = self.client_address[0]
        now = time()
        bucket = RATE_LIMIT_BUCKETS[client]
        while bucket and now - bucket[0] > RATE_LIMIT_WINDOW_SECONDS:
            bucket.popleft()
        if len(bucket) >= RATE_LIMIT_REQUESTS:
            return True
        bucket.append(now)
        return False

    def require_rate_limit(self) -> bool:
        if not self.is_rate_limited():
            return True
        self.send_xml(429, error_xml(429, "Too Many Requests: API rate limit exceeded"))
        return False

    def query_int(self, query: dict[str, list[str]], name: str, default: int | None = None) -> int | None:
        value = query.get(name, [None])[0]
        if value is None or value == "":
            return default
        try:
            parsed = int(value)
        except ValueError as exc:
            raise XmlValidationError(f"{name} must be an integer.") from exc
        if parsed < 1:
            raise XmlValidationError(f"{name} must be greater than 0.")
        return parsed

    def do_GET(self) -> None:
        if not self.require_rate_limit():
            return
        parsed = urlparse(self.path)
        parts = [part for part in parsed.path.split("/") if part]
        query = parse_qs(parsed.query)

        try:
            if parsed.path == "/":
                self.send_xml(200, (BASE_DIR / "static" / "index.html").read_bytes(), "text/html")
            elif parsed.path == "/ui":
                self.send_xml(200, (BASE_DIR / "static" / "index.html").read_bytes(), "text/html")
            elif parsed.path == "/docs":
                self.send_xml(200, (BASE_DIR / "docs" / "api.md").read_bytes(), "text/plain")
            elif parsed.path == "/v1/reports/customers.html":
                self.send_xml(200, transform_report(), "text/html")
            elif parsed.path == "/v1/database/customers":
                self.send_xml(200, customers_from_database_xml())
            elif parts == ["v1", "customers"]:
                page = self.query_int(query, "page", 1)
                page_size = self.query_int(query, "pageSize")
                if page_size and page_size > 100:
                    raise XmlValidationError("pageSize must be 100 or less.")
                body = to_xml(list_customers(
                    status=query.get("status", [None])[0],
                    industry=query.get("industry", [None])[0],
                    sort=query.get("sort", [None])[0],
                    page=page or 1,
                    page_size=page_size,
                ))
                self.send_xml(200, body)
            elif len(parts) == 3 and parts[:2] == ["v1", "customers"]:
                customer = get_customer(parts[2])
                if customer is None:
                    self.send_xml(404, error_xml(404, "Customer not found"))
                else:
                    self.send_xml(200, to_xml(customer))
            else:
                self.send_xml(404, error_xml(404, "Endpoint not found"))
        except XmlValidationError as exc:
            self.send_xml(400, error_xml(400, "Invalid query parameter", [str(exc)]))
        except Exception as exc:
            self.send_xml(500, error_xml(500, "Internal server error", [str(exc)]))

    def do_POST(self) -> None:
        if not self.require_rate_limit():
            return
        if self.path != "/v1/customers":
            self.send_xml(404, error_xml(404, "Endpoint not found"))
            return
        if not self.require_api_key():
            return
        if "application/xml" not in self.headers.get("Content-Type", ""):
            self.send_xml(400, error_xml(400, "Content-Type must be application/xml"))
            return
        try:
            customer = create_customer(self.read_body())
            sync_database_from_xml()
            self.send_xml(201, to_xml(customer))
        except XmlConflictError as exc:
            self.send_xml(409, error_xml(409, "Customer conflict", [str(exc)]))
        except (XmlValidationError, etree.XMLSyntaxError) as exc:
            self.send_xml(400, error_xml(400, "Invalid customer XML", [str(exc)]))

    def do_PUT(self) -> None:
        if not self.require_rate_limit():
            return
        parts = [part for part in urlparse(self.path).path.split("/") if part]
        if len(parts) != 3 or parts[:2] != ["v1", "customers"]:
            self.send_xml(404, error_xml(404, "Endpoint not found"))
            return
        if not self.require_api_key():
            return
        try:
            customer = replace_customer(parts[2], self.read_body())
            if customer is None:
                self.send_xml(404, error_xml(404, "Customer not found"))
            else:
                sync_database_from_xml()
                self.send_xml(200, to_xml(customer))
        except XmlConflictError as exc:
            self.send_xml(409, error_xml(409, "Customer conflict", [str(exc)]))
        except (XmlValidationError, etree.XMLSyntaxError) as exc:
            self.send_xml(400, error_xml(400, "Invalid customer XML", [str(exc)]))

    def do_DELETE(self) -> None:
        if not self.require_rate_limit():
            return
        parts = [part for part in urlparse(self.path).path.split("/") if part]
        if len(parts) != 3 or parts[:2] != ["v1", "customers"]:
            self.send_xml(404, error_xml(404, "Endpoint not found"))
            return
        if not self.require_api_key():
            return
        if delete_customer(parts[2]):
            sync_database_from_xml()
            self.send_xml(200, b"<deleted>true</deleted>")
        else:
            self.send_xml(404, error_xml(404, "Customer not found"))


def run(host: str = "127.0.0.1", port: int = 8000) -> None:
    print(f"XML CRM API running at http://{host}:{port}")
    ThreadingHTTPServer((host, port), CRMHandler).serve_forever()


if __name__ == "__main__":
    run()
