"""LLM access, via OpenRouter's OpenAI-compatible chat endpoint.

Everything model-specific is behind `LLMClient.complete_json`, so swapping
OpenRouter for the Anthropic SDK later touches this file only.
"""
from __future__ import annotations

import json
import re
from typing import Optional

import httpx

from config import settings


class LLMError(Exception):
    """Raised with a message that is safe to show the user."""


_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.S)


def _extract_json(text: str) -> dict:
    """Parse the model's reply as JSON, tolerating code fences and preamble."""
    text = (text or "").strip()
    if not text:
        raise LLMError("The model returned an empty response.")

    candidates = [m.group(1).strip() for m in _FENCE.finditer(text)]
    candidates.append(text)
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        candidates.append(text[start:end + 1])

    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            continue
    raise LLMError("The model did not return usable JSON.")


def _provider_error(resp: httpx.Response) -> str:
    """Say what actually went wrong.

    OpenRouter's own message names the real cause — an exhausted key budget, a
    bad model id, a moderation block. A bare status code sends you debugging
    the wrong thing (it cost us an hour on a spend cap).
    """
    upstream = ""
    try:
        error = resp.json().get("error") or {}
        upstream = str(error.get("message") or "").strip()
    except Exception:
        pass

    prefix = {
        401: "OpenRouter rejected the API key",
        402: "The OpenRouter account is out of credit",
        403: "OpenRouter refused the request",
        404: "OpenRouter does not recognise that model id",
        429: "OpenRouter rate limit reached",
    }.get(resp.status_code, f"The model service returned {resp.status_code}")

    return f"{prefix}: {upstream}" if upstream else f"{prefix}."


class LLMClient:
    def __init__(self, api_key: str = "", model: str = "", base_url: str = ""):
        self.api_key = api_key or settings.openrouter_api_key
        self.model = model or settings.llm_model
        self.base_url = (base_url or settings.openrouter_base_url).rstrip("/")
        self._client: Optional[httpx.AsyncClient] = None

    async def _http(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(base_url=self.base_url, timeout=120.0)
        return self._client

    async def aclose(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    def _headers(self) -> dict:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        if settings.site_url:
            headers["HTTP-Referer"] = settings.site_url
        if settings.app_name:
            headers["X-Title"] = settings.app_name
        return headers

    async def complete_json(self, system: str, messages: list,
                            max_tokens: int = 4000, model: str = "") -> dict:
        """One turn. Returns the model's JSON object."""
        if not self.api_key:
            raise LLMError("No OPENROUTER_API_KEY configured.")

        http = await self._http()
        payload = {
            "model": model or self.model,
            "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": system}] + messages,
            "response_format": {"type": "json_object"},
        }
        resp = await http.post("/chat/completions", json=payload,
                               headers=self._headers())

        if resp.status_code != 200:
            raise LLMError(_provider_error(resp))

        body = resp.json()
        choices = body.get("choices") or []
        if not choices:
            raise LLMError("The model service returned no completion.")
        return _extract_json(choices[0].get("message", {}).get("content", ""))
