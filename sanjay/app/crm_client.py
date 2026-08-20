"""Sangam CRM API client — login + custom-query.

Handles the three things that bite in practice:

  * token lifecycle (login once, re-login on a 401)
  * the 60 req/user/min rate limit (client-side spacing + backoff on 429)
  * error sanitising — a 500 from this endpoint leaks the raw SQL error, which
    must never reach the browser. `CRMError.safe` is what the UI shows;
    `CRMError.detail` stays server-side for the log.
"""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Any, Optional

import httpx

from config import settings

RATE_LIMIT_PER_MIN = 60
MIN_INTERVAL = 60.0 / RATE_LIMIT_PER_MIN  # ~1s between calls


@dataclass
class CRMError(Exception):
    """An API failure split into what the user may see and what we log."""

    safe: str                 # sanitised, safe to render in the browser
    detail: str = ""          # raw upstream text — server-side only
    status: int = 0

    def __str__(self) -> str:
        return self.safe


@dataclass
class QueryResult:
    sql: str
    rows: list = field(default_factory=list)
    total_records: int = 0
    limit: int = 0
    offset: int = 0
    elapsed_ms: int = 0
    grouped: bool = False
    # Set by the caller from the plan: an aggregate with no GROUP BY. It
    # cannot be inferred from the rows — the last page of a long list is also
    # a single row sitting under a large total_records.
    aggregate: bool = False

    @property
    def columns(self) -> list:
        return list(self.rows[0].keys()) if self.rows else []

    @property
    def single_aggregate(self) -> bool:
        """One row that IS the answer, rather than one row OF the answer."""
        return self.aggregate and not self.grouped

    @property
    def count(self) -> int:
        """The number the user should be shown.

        On a grouped query `meta.total_records` is the size of the largest
        group, not the number of groups — showing it would be a lie. The row
        count is the honest figure there.

        The same applies to an ungrouped aggregate: the query collapses to one
        row while `total_records` counts the rows underneath it. On a self-join
        the two genuinely differ — the recycled-then-converted count returns
        636 with total_records 707 (join rows, not leads) — and printing 707
        beside 636 states a number that answers nothing.
        """
        if self.grouped or self.single_aggregate:
            return len(self.rows)
        return self.total_records

    @property
    def count_label(self) -> str:
        if self.grouped:
            return "groups"
        return "result" if self.single_aggregate else "records"


def _sanitize(status: int, body: Any, context: str = "query") -> str:
    """Turn an upstream failure into something safe to show a business user."""
    if context == "login":
        if status == 401:
            return "The CRM rejected our credentials. Check CRM_USERNAME / CRM_PASSWORD."
        if status == 429:
            return "Too many login attempts. Try again in a moment."
        return f"Could not sign in to the CRM (HTTP {status})."
    if status == 401:
        return "The CRM rejected our credentials. Check CRM_USERNAME / CRM_PASSWORD."
    if status == 403:
        return "This account is not permitted to run custom queries, or the IP is not whitelisted."
    if status == 400:
        return "The query referenced a table the CRM does not recognise."
    if status == 422:
        msg = ""
        if isinstance(body, dict):
            msg = str(body.get("message") or body.get("error") or "")
        # 422 messages are validation text (blocked keyword, bad limit) — safe.
        return f"The CRM rejected the query: {msg}" if msg else \
            "The CRM rejected the query as invalid (blocked keyword, missing select, or bad limit)."
    if status == 429:
        return "Rate limit reached (60 queries/minute). Try again in a moment."
    if status >= 500:
        # NEVER surface the body — it contains the raw SQL error.
        return "The CRM could not execute that query. The generated SQL was rejected by the database."
    return "The CRM returned an unexpected response."


class SangamCRMClient:
    def __init__(self, base_url: str = "", username: str = "",
                 password: str = "", token: str = ""):
        self.base_url = (base_url or settings.crm_base_url).rstrip("/")
        self.username = username or settings.crm_username
        self.password = password or settings.crm_password
        self._token = token or settings.crm_bearer_token
        self._client: Optional[httpx.AsyncClient] = None
        self._last_call = 0.0
        self._lock = asyncio.Lock()

    async def _http(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(base_url=self.base_url, timeout=60.0)
        return self._client

    async def aclose(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    # ---- auth ------------------------------------------------------------

    async def login(self) -> str:
        if not self.username or not self.password:
            raise CRMError("No CRM credentials configured.", status=401)
        http = await self._http()
        resp = await http.post("/api/v2/login", json={
            "user_name": self.username, "password": self.password,
        }, headers={"Accept": "application/json"})
        body = _body(resp)

        # This endpoint answers a REJECTED login with HTTP 200 and the real
        # status inside the body: {"status":401,"error_message":"Invalid
        # Credentials"}. Trusting the HTTP code alone sent a failed login down
        # the "no token in the response" path, which reads as a CRM quirk and
        # sends you looking at the response shape instead of at the password.
        # The status that matters is whichever of the two is an error.
        inner = body.get("status") if isinstance(body, dict) else None
        try:
            inner = int(inner)
        except (TypeError, ValueError):
            inner = None
        status = resp.status_code if resp.status_code != 200 else (inner or 200)

        if status != 200:
            import errlog
            errlog.record("crm-login", "login rejected",
                          status=status, http_status=resp.status_code,
                          detail=resp.text[:2000],
                          base_url=self.base_url, username=self.username)
            raise CRMError(_sanitize(status, body, "login"),
                           detail=resp.text[:2000], status=status)

        token = _extract_token(body)
        if not token:
            import errlog
            errlog.record("crm-login", "login returned 200 with no token",
                          status=200, detail=resp.text[:2000],
                          base_url=self.base_url, username=self.username)
            raise CRMError("Signed in, but the CRM returned no bearer token.",
                           detail=resp.text[:2000], status=200)
        self._token = token
        return token

    async def _ensure_token(self) -> str:
        if not self._token:
            await self.login()
        return self._token

    # ---- rate limiting ---------------------------------------------------

    async def _throttle(self) -> None:
        async with self._lock:
            gap = time.monotonic() - self._last_call
            if gap < MIN_INTERVAL:
                await asyncio.sleep(MIN_INTERVAL - gap)
            self._last_call = time.monotonic()

    # ---- the one endpoint that matters -----------------------------------

    async def custom_query(self, select: str, query: str = "", sort: str = "",
                           order_by: str = "", limit: int = 0,
                           offset: int = 0, grouped: bool = False,
                           display_sql: str = "",
                           aggregate: bool = False) -> QueryResult:
        """Run a query and return rows + counts.

        `select` is a plain `table.column` list — the endpoint rejects the
        `SELECT` keyword. GROUP BY has no parameter of its own; append it to
        `query` (the caller does this via QueryPlan). The API auto-filters the
        base table's `deleted_at` and auto-joins its `_cstm` companion.
        """
        rest: dict = {"select": select}
        if query:
            rest["query"] = query
        if sort:
            rest["sort"] = sort
        if order_by:
            rest["order_by"] = order_by
        rest["limit"] = limit or settings.result_limit
        rest["offset"] = offset

        started = time.monotonic()
        body = await self._post_with_retry("/api/v2/custom-query", {"rest_data": rest})
        meta = body.get("meta") or {}
        return QueryResult(
            sql=display_sql or select,
            grouped=grouped,
            aggregate=aggregate,
            rows=body.get("data") or [],
            total_records=int(meta.get("total_records") or 0),
            limit=int(meta.get("limit") or rest["limit"]),
            offset=int(meta.get("offset") or 0),
            elapsed_ms=int((time.monotonic() - started) * 1000),
        )

    async def _post_with_retry(self, path: str, payload: dict,
                               attempts: int = 3) -> dict:
        http = await self._http()
        last: Optional[CRMError] = None

        for attempt in range(attempts):
            await self._throttle()
            token = await self._ensure_token()
            resp = await http.post(path, json=payload, headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                # Without this Laravel 302-redirects to the site root instead
                # of returning the JSON error — it looks like a dead endpoint.
                "Accept": "application/json",
            })

            if resp.status_code == 200:
                return _body(resp) or {}

            if resp.status_code == 401 and attempt < attempts - 1:
                self._token = ""          # token expired — log in again
                continue

            if resp.status_code == 429 and attempt < attempts - 1:
                wait = float(resp.headers.get("Retry-After", 2 ** attempt))
                await asyncio.sleep(min(wait, 30))
                continue

            last = CRMError(_sanitize(resp.status_code, _body(resp)),
                            detail=resp.text[:2000], status=resp.status_code)
            break

        raise last or CRMError("The CRM did not respond.", status=0)


def _body(resp: httpx.Response) -> Any:
    try:
        return resp.json()
    except Exception:
        return {}


# Verified on the live CRM: POST /api/v2/login returns the bearer token at
# data.token (a ~687-char JWT). The alternatives are kept as fallbacks in case
# a tenant runs an older build.
TOKEN_KEYS = ("token", "access_token", "bearer_token", "jwt", "session_id")
MIN_TOKEN_LENGTH = 20


def _extract_token(body: Any) -> str:
    """Pull the bearer token out of the login response.

    Deliberately does NOT fall back to an `id` field. The login body carries
    `data.id` — the user's record id — right next to `data.token`. Treating
    that as a token would authenticate nothing and fail later as a confusing
    401 rather than here as an obvious login failure.
    """
    if not isinstance(body, dict):
        return ""
    for key in TOKEN_KEYS:
        value = body.get(key)
        if isinstance(value, str) and len(value) >= MIN_TOKEN_LENGTH:
            return value
    for nest in ("data", "result", "response"):
        token = _extract_token(body.get(nest))
        if token:
            return token
    return ""
