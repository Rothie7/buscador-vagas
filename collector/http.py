"""Cliente HTTP por fonte (SP-01 §6, H1 a H7)."""
from __future__ import annotations

import time
from typing import Callable

import httpx

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
MAX_ATTEMPTS = 3
BACKOFF_S = (2.0, 4.0)


class SourceBlocked(Exception):
    """429 ou 403 na 3ª tentativa (H5): a fonte sai da rodada."""


class RequestFailed(Exception):
    """5xx, timeout ou rede na 3ª tentativa (H6), ou outro 4xx (H7): encerra só a busca."""


class SourceHttp:
    def __init__(
        self,
        source: str,
        interval_s: float = 1.0,
        timeout_s: float = 30.0,
        retry_after_max_s: float = 60.0,
        client: httpx.Client | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.source = source
        self.interval_s = interval_s
        self.retry_after_max_s = retry_after_max_s
        self.client = client or httpx.Client(
            timeout=timeout_s, follow_redirects=True, headers={"User-Agent": USER_AGENT}  # H2, H7
        )
        self._sleep = sleep
        self._clock = clock
        self._last: float | None = None

    def _wait(self, seconds: float) -> None:
        self._sleep(min(seconds, self.retry_after_max_s))  # CQ-SP01-13

    def _wait_interval(self) -> None:  # H1
        if self._last is not None:
            remaining = self.interval_s - (self._clock() - self._last)
            if remaining > 0:
                self._wait(remaining)
        self._last = self._clock()

    def _retry_wait(self, attempt: int, resp: httpx.Response | None) -> float:  # H4
        if resp is not None:
            retry_after = resp.headers.get("Retry-After", "").strip()
            if retry_after.isdigit():
                return float(retry_after)
        return BACKOFF_S[attempt]

    def request(self, method: str, url: str, **kwargs) -> httpx.Response:
        last = ""
        for attempt in range(MAX_ATTEMPTS):
            self._wait_interval()
            resp: httpx.Response | None
            try:
                resp = self.client.request(method, url, **kwargs)
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                resp, last, blocked = None, f"{type(exc).__name__}", False
            else:
                code = resp.status_code
                if code < 400:
                    return resp
                if code in (429, 403):
                    last, blocked = f"HTTP {code}", True
                elif code >= 500:
                    last, blocked = f"HTTP {code}", False
                else:
                    raise RequestFailed(f"{self.source}: HTTP {code} ({url})")  # H7
            if attempt < MAX_ATTEMPTS - 1:
                self._wait(self._retry_wait(attempt, resp))
        if blocked:
            raise SourceBlocked(f"{self.source}: {last} em {MAX_ATTEMPTS} tentativas ({url})")  # H5
        raise RequestFailed(f"{self.source}: {last} em {MAX_ATTEMPTS} tentativas ({url})")  # H6

    def get(self, url: str, **kwargs) -> httpx.Response:
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs) -> httpx.Response:
        return self.request("POST", url, **kwargs)
