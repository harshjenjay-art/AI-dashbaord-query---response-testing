"""Configuration, loaded from .env — nothing is hardcoded and nothing is
sent to the browser.

Missing settings are reported as a list rather than raised one at a time, so
you find out everything you still need in one go.
"""
from __future__ import annotations

import os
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

    openrouter_api_key: str = os.environ.get("OPENROUTER_API_KEY", "")
    openrouter_base_url: str = os.environ.get(
        "OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1").rstrip("/")
    llm_model: str = os.environ.get("LLM_MODEL", "anthropic/claude-opus-4")
    # Stage 1 only picks module names from a list — it does not need the big
    # model, and it runs on every question. Defaults to the main model.
    llm_router_model: str = os.environ.get("LLM_ROUTER_MODEL", "")
    app_name: str = os.environ.get("OPENROUTER_APP_NAME", "Sanjay")
    site_url: str = os.environ.get("OPENROUTER_SITE_URL", "")

    result_limit: int = int(os.environ.get("RESULT_LIMIT", "100"))

    # ---- readiness ------------------------------------------------------

    def missing(self) -> list:
        """What still has to be filled in before the app can do real work."""
        gaps = []
        if not self.crm_base_url:
            gaps.append("CRM_BASE_URL")
        if not self.crm_bearer_token and not (self.crm_username and self.crm_password):
            gaps.append("CRM_BEARER_TOKEN (or CRM_USERNAME + CRM_PASSWORD)")
        if not self.openrouter_api_key:
            gaps.append("OPENROUTER_API_KEY")
        return gaps

    @property
    def ready(self) -> bool:
        return not self.missing()

    # Any CRM_BASE_URL is valid — this is an in-house product and every tenant
    # runs on its own domain. Nothing here inspects or special-cases the host.


settings = Settings()
