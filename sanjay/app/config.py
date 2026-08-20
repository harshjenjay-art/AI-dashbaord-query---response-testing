"""Configuration, loaded from .env — nothing is hardcoded and nothing is
sent to the browser.

Missing settings are reported as a list rather than raised one at a time, so
you find out everything you still need in one go.
"""
from __future__ import annotations

import os
import shutil
from dataclasses import dataclass, field

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ENV_FILE = os.path.join(ROOT, ".env")


def _load_env(path: str = ENV_FILE) -> None:
    """Minimal .env loader (avoids a hard dependency on python-dotenv)."""
    if not os.path.exists(path):
        return
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key, value = key.strip(), value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


_load_env()


def _bool(name: str, default: bool = False) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in ("1", "true", "yes")


@dataclass
class Settings:
    crm_base_url: str = os.environ.get("CRM_BASE_URL", "").rstrip("/")
    crm_username: str = os.environ.get("CRM_USERNAME", "")
    crm_password: str = os.environ.get("CRM_PASSWORD", "")
    crm_bearer_token: str = os.environ.get("CRM_BEARER_TOKEN", "")

    # Which transport answers the model calls.
    #   claude-code  the local `claude` CLI, on your Claude Code subscription
    #   openrouter   the hosted API, billed per token
    # Both speak the same complete_json() contract, so nothing above llm.py
    # knows or cares which is in use.
    llm_provider: str = os.environ.get("LLM_PROVIDER", "claude-code").strip().lower()

    # ---- claude-code transport -----------------------------------------
    claude_cli: str = os.environ.get("CLAUDE_CLI", "claude")
    # `claude --model` takes an alias (opus/sonnet/haiku) or a full model id.
    # Opus for the planner: it chooses the table, the fields and the grouping,
    # and a wrong choice there produces a query that runs and answers the
    # wrong question — the expensive kind of failure.
    claude_model: str = os.environ.get("CLAUDE_MODEL", "opus")
    # Stage 1 picks the module everything downstream is written against, so it
    # is not the place to save tokens either.
    claude_router_model: str = os.environ.get("CLAUDE_ROUTER_MODEL", "sonnet")
    claude_timeout: float = float(os.environ.get("CLAUDE_TIMEOUT", "180"))

    # ---- openrouter transport ------------------------------------------
    openrouter_api_key: str = os.environ.get("OPENROUTER_API_KEY", "")
    openrouter_base_url: str = os.environ.get(
        "OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1").rstrip("/")
    llm_model: str = os.environ.get("LLM_MODEL", "anthropic/claude-opus-4")
    # Stage 1 only picks module names from a list — it does not need the big
    # model, and it runs on every question. Defaults to the main model.
    llm_router_model: str = os.environ.get("LLM_ROUTER_MODEL", "")
    app_name: str = os.environ.get("OPENROUTER_APP_NAME", "Sanjay")
    site_url: str = os.environ.get("OPENROUTER_SITE_URL", "")

    def __post_init__(self) -> None:
        # bca.py asks for `llm_router_model` by name for the stage-1 call. Point
        # it at the cheap CLI model when that transport is live, so the routing
        # stage stays cheap without the planner needing to know which is in use.
        if self.uses_claude_code and not self.llm_router_model:
            self.llm_router_model = self.claude_router_model

    @property
    def uses_claude_code(self) -> bool:
        return self.llm_provider == "claude-code"

    @property
    def active_model(self) -> str:
        """The model name to show in the UI, whichever transport is live."""
        return self.claude_model if self.uses_claude_code else self.llm_model

    result_limit: int = int(os.environ.get("RESULT_LIMIT", "100"))

    # Rows per page in the browser. The query itself is no longer capped at
    # RESULT_LIMIT: each page is a fresh call with a new `offset`, so a result
    # is walked to its end rather than silently truncated. RESULT_LIMIT stays
    # as the per-call ceiling the API enforces.
    page_size: int = int(os.environ.get("PAGE_SIZE", "15"))

    # ---- readiness ------------------------------------------------------

    def missing(self) -> list:
        """What still has to be filled in before the app can do real work."""
        gaps = []
        if not self.crm_base_url:
            gaps.append("CRM_BASE_URL")
        if not self.crm_bearer_token and not (self.crm_username and self.crm_password):
            gaps.append("CRM_BEARER_TOKEN (or CRM_USERNAME + CRM_PASSWORD)")
        if self.uses_claude_code:
            # No key to check — the CLI carries its own login. Its presence is
            # verified at startup instead, where we can say something useful.
            if not shutil.which(self.claude_cli):
                gaps.append(f"{self.claude_cli} CLI not found on PATH")
        elif not self.openrouter_api_key:
            gaps.append("OPENROUTER_API_KEY")
        return gaps

    @property
    def ready(self) -> bool:
        return not self.missing()

    # Any CRM_BASE_URL is valid — this is an in-house product and every tenant
    # runs on its own domain. Nothing here inspects or special-cases the host.


settings = Settings()
