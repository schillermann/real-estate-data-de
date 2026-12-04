"""Immutable HTTP wire response payload."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from typing import final


@final
class WirePayload:
    """Raw HTTP response with behavior to interpret JSON and XML."""

    def __init__(self, status_code: int, body: bytes) -> None:
        self._status_code = status_code
        self._body = body

    def __bytes__(self) -> bytes:
        """Return raw response bytes."""
        return self._body

    def ok(self) -> bool:
        """Return True for HTTP 2xx status codes."""
        return 200 <= self._status_code < 300

    def text(self) -> str:
        """Decode response body as UTF-8 text."""
        return self._body.decode("utf-8")

    def json_data(self) -> object:
        """Decode response body as JSON."""
        return json.loads(self.text())

    def xml_root(self) -> ET.Element:
        """Decode response body as XML root element."""
        return ET.fromstring(self._body)
