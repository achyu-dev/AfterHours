"""Bounded GETs. The configured origin is fixed before processing any provider data."""

import json
import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from email.utils import parsedate_to_datetime
from http.client import HTTPException, HTTPSConnection
from urllib.parse import quote, urlencode, urlsplit

from backend.providers import ProviderFailure

type Payload = dict[str, object]
type Transport = Callable[[str, str, float], tuple[int, str, bytes]]
MAX_BYTES = 2_000_000


def request(url: str, authorization: str, timeout: float) -> tuple[int, str, bytes]:
    parts = urlsplit(url)
    client = HTTPSConnection(parts.hostname or "", parts.port, timeout=timeout)
    try:
        path = parts.path + ("?" + parts.query if parts.query else "")
        client.request(
            "GET", path, headers={"Authorization": authorization, "Accept": "application/json"}
        )
        response = client.getresponse()
        # Never follow a redirect or include a remote error body in diagnostics.
        body = response.read(MAX_BYTES + 1) if response.status == 200 else b""
        return response.status, response.getheader("Retry-After", ""), body
    finally:
        client.close()


def retry_seconds(header: str) -> float:
    try:
        if header.isdecimal():
            return max(1, float(header))
        return max(1, parsedate_to_datetime(header).timestamp() - time.time())
    except TypeError, ValueError, OverflowError:
        return 60


@dataclass
class Reader:
    origin: str
    authorization: str = field(repr=False)
    transport: Transport = request
    resume_at: float = field(default=0, init=False)

    @classmethod
    def tmdb(cls, token: str, transport: Transport = request) -> Reader:
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", token):
            raise ValueError("Invalid application read token")
        return cls("https://api.themoviedb.org/3", f"Bearer {token}", transport)

    @classmethod
    def jellyfin(cls, base: str, token: str, transport: Transport = request) -> Reader:
        if not token or not token.isprintable():
            raise ValueError("Invalid viewer token")
        auth = (
            'MediaBrowser Client="AfterHours", Device="Local", '
            f'DeviceId="afterhours", Version="1", Token="{quote(token, safe="")}"'
        )
        return cls(base.rstrip("/"), auth, transport)

    def __post_init__(self) -> None:
        if not re.fullmatch(r"https://[A-Za-z0-9.-]+(:[0-9]+)?(/[A-Za-z0-9_-]+)*", self.origin):
            raise ValueError("Use a credential-free HTTPS server URL")
        if not urlsplit(self.origin).hostname or urlsplit(self.origin).port == 0:
            raise ValueError("Invalid server")

    def get(self, path: str, deadline: float, **params: str | int) -> Payload:
        now = time.monotonic()
        if now < self.resume_at:
            raise ProviderFailure("rate limited")
        if now >= deadline:
            raise ProviderFailure("timed out")
        url = self.origin + path + ("?" + urlencode(params) if params else "")
        try:
            status, retry, body = self.transport(url, self.authorization, min(2, deadline - now))
            if status in (401, 403):
                raise ProviderFailure("authentication failed")
            if status == 429:
                self.resume_at = time.monotonic() + retry_seconds(retry)
                raise ProviderFailure("rate limited")
            if status != 200:
                raise ProviderFailure("unavailable")
            if len(body) > MAX_BYTES:
                raise ProviderFailure("invalid response")
            data = json.loads(body)
            if not isinstance(data, dict):
                raise ProviderFailure("invalid response")
            return data
        except TimeoutError:
            raise ProviderFailure("timed out") from None
        except OSError, HTTPException:
            raise ProviderFailure("offline") from None
        except ValueError, RecursionError:
            raise ProviderFailure("invalid response") from None


def rows(data: Payload, key: str) -> list[Payload]:
    values = data.get(key)
    if not isinstance(values, list) or not all(isinstance(row, dict) for row in values):
        raise ProviderFailure("invalid response")
    return values


def label(value: object) -> str:
    if isinstance(value, str) and len(value) <= 200 and value.isprintable():
        return value.strip()
    return ""


def number(value: object) -> int:
    return value if type(value) is int and 0 < value < 2**53 else 0
