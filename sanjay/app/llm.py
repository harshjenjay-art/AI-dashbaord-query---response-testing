"""LLM access behind one contract: `LLMClient.complete_json`.

Two transports implement it:

  claude-code  spawns the local `claude` CLI in headless mode, so the model
               calls run on the Claude Code subscription already logged in on
               this machine. No API key, no per-token billing.
  openrouter   the hosted OpenAI-compatible endpoint, billed per token.

`LLM_PROVIDER` in .env picks one. Everything above this file — bca.py,
server.py, the schema layer — is unchanged by the choice.

A note on the subscription transport: a Claude Code plan covers interactive
use by its owner. It is the right tool for development and single-operator
use on this machine; a deployment serving other people needs API billing.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import shutil
import tempfile
from typing import Optional

import httpx

from config import settings

log = logging.getLogger("sanjay.llm")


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


# ---------------------------------------------------------------------------
# claude-code transport
# ---------------------------------------------------------------------------

# `claude --model` wants an alias or a bare model id. Anything carrying an
# OpenRouter-style vendor prefix is translated so the same .env works for both
# transports.
_MODEL_ALIASES = {
    "anthropic/claude-opus-4": "opus",
    "anthropic/claude-opus-4.1": "opus",
    "anthropic/claude-sonnet-4": "sonnet",
    "anthropic/claude-haiku-4.5": "haiku",
}


def _cli_model(name: str) -> str:
    """Translate a configured model name into what the CLI accepts."""
    if not name:
        return ""
    if name in _MODEL_ALIASES:
        return _MODEL_ALIASES[name]
    return name.split("/", 1)[1] if "/" in name else name


def _flatten(messages: list) -> str:
    """Render the conversation as one prompt.

    `claude -p` takes a single prompt string rather than a message array, so
    the turns are labelled instead. The planner's history is a handful of
    short turns, so nothing is lost by doing this.
    """
    if len(messages) == 1 and messages[0].get("role") == "user":
        return str(messages[0].get("content", ""))

    lines = []
    for turn in messages:
        role = "User" if turn.get("role") == "user" else "Assistant"
        lines.append(f"{role}: {turn.get('content', '')}")
    lines.append("\nReply with your next JSON object and nothing else.")
    return "\n".join(lines)


class ClaudeCodeBackend:
    """Runs model calls through the local `claude` CLI."""

    def __init__(self, cli: str = "", model: str = ""):
        self.cli = cli or settings.claude_cli
        self.model = model or settings.claude_model
        # A scratch cwd keeps the project's CLAUDE.md, skills, and settings out
        # of the prompt — this is a completion call, not a coding session.
        self._cwd = os.path.join(tempfile.gettempdir(), "sanjay-llm")
        os.makedirs(self._cwd, exist_ok=True)

    async def aclose(self) -> None:
        return None

    def _argv(self, system: str, prompt: str, model: str) -> list:
        return [
            self.cli, "-p", prompt,
            "--output-format", "json",
            # Replaces Claude Code's own system prompt outright, so the model
            # sees only the planner's instructions.
            "--system-prompt", system,
            "--model", _cli_model(model or self.model),
            "--allowed-tools", "",        # pure completion — no tool use
            "--disable-slash-commands",   # no skills
            "--setting-sources", "",      # no user/project/local settings
            "--no-session-persistence",   # nothing written to ~/.claude
        ]

    async def complete_json(self, system: str, messages: list,
                            max_tokens: int = 4000, model: str = "") -> dict:
        """One turn. Returns the model's JSON object.

        `max_tokens` is accepted for contract compatibility; the CLI has no
        equivalent flag and ignores it.
        """
        if not shutil.which(self.cli):
            raise LLMError(
                f"The '{self.cli}' command was not found. Install Claude Code, "
                f"or set LLM_PROVIDER=openrouter in .env.")

        argv = self._argv(system, _flatten(messages), model)
        try:
            proc = await asyncio.create_subprocess_exec(
                *argv, cwd=self._cwd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            raw, err = await asyncio.wait_for(proc.communicate(),
                                              timeout=settings.claude_timeout)
        except asyncio.TimeoutError:
            raise LLMError("Claude Code did not respond in time.")
        except OSError as exc:
            raise LLMError(f"Could not run Claude Code: {exc}")

        envelope = _envelope(raw.decode("utf-8", "replace"))
        if envelope is None:
            detail = err.decode("utf-8", "replace")[:500]
            import errlog
            ref = errlog.record("llm", "Claude Code produced no result envelope",
                                stderr=detail,
                                stdout=raw.decode("utf-8", "replace")[:1000])
            log.error("claude produced no result envelope [ref %s]: %s", ref, detail)
            raise LLMError("Claude Code returned no usable output.")

        if envelope.get("is_error") or proc.returncode != 0:
            detail = str(envelope.get("result") or "")[:500]
            import errlog
            ref = errlog.record("llm", "Claude Code returned an error",
                                detail=detail, model=_cli_model(model or self.model),
                                returncode=proc.returncode,
                                stderr=err.decode("utf-8", "replace")[:1000])
            log.error("claude reported an error [ref %s]: %s", ref, detail)
            raise LLMError(_cli_error(detail))

        usage = envelope.get("usage") or {}
        log.info("claude %s — %.1fs, in %s, cached %s, out %s, $%.4f",
                 _cli_model(model or self.model),
                 (envelope.get("duration_ms") or 0) / 1000,
                 usage.get("input_tokens", 0),
                 usage.get("cache_read_input_tokens", 0),
                 usage.get("output_tokens", 0),
                 envelope.get("total_cost_usd") or 0.0)

        return _extract_json(envelope.get("result") or "")


def _envelope(stdout: str) -> Optional[dict]:
    """Pull the result envelope out of the CLI's stdout.

    The CLI interleaves plain-text notices with its JSON, so the whole stream
    cannot be parsed as one document — scan for the object that carries a
    `result` field.
    """
    for line in stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            parsed = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict) and "result" in parsed:
            return parsed
    return None


def _cli_error(detail: str) -> str:
    """Say what the user can actually act on."""
    low = detail.lower()
    if "usage limit" in low or "rate limit" in low:
        return ("The Claude Code usage limit has been reached. Wait for the "
                "window to reset, or set LLM_PROVIDER=openrouter in .env.")
    if "not logged in" in low or "authentication" in low or "login" in low:
        return "Claude Code is not logged in. Run `claude` once and sign in."
    return "Claude Code could not complete that request."


# ---------------------------------------------------------------------------
# openrouter transport
# ---------------------------------------------------------------------------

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


class OpenRouterBackend:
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


# ---------------------------------------------------------------------------
# facade
# ---------------------------------------------------------------------------

class LLMClient:
    """Whichever transport .env selects, behind one method."""

    def __init__(self, api_key: str = "", model: str = "", base_url: str = ""):
        if settings.uses_claude_code:
            self._backend = ClaudeCodeBackend(model=model)
        else:
            self._backend = OpenRouterBackend(api_key, model, base_url)

    @property
    def provider(self) -> str:
        return "claude-code" if isinstance(self._backend, ClaudeCodeBackend) \
            else "openrouter"

    @property
    def model(self) -> str:
        return self._backend.model

    async def complete_json(self, system: str, messages: list,
                            max_tokens: int = 4000, model: str = "") -> dict:
        return await self._backend.complete_json(system, messages,
                                                 max_tokens=max_tokens,
                                                 model=model)

    async def aclose(self) -> None:
        await self._backend.aclose()
