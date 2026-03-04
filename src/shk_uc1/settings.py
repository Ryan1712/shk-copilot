"""
Application Settings (UC1)

This module centralizes environment-based configuration for the UC1 hybrid
pipeline (Python + n8n). Values are loaded from environment variables and
reasonable defaults are applied for local POC runs.

Example usage::
    from shk_uc1.settings import Settings
    s = Settings.load()
    print(s.out_root, s.mode)
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(override=False)

@dataclass(frozen=True)
class Settings:
    out_root: Path
    mode: str
    wait_timeout_sec: int
    wait_poll_sec: int

    validation_tolerance: float = 1.0
    shk_template_path: Path | None = None
    n8n_webhook_url: str | None = None

    @staticmethod
    def load() -> "Settings":
        out_root = Path(os.getenv("UC1_OUT_ROOT", "out")).resolve()
        mode = os.getenv("UC1_MODE", "low_memory").strip()

        wait_timeout_sec = int(os.getenv("UC1_WAIT_TIMEOUT_SEC", "900"))
        wait_poll_sec = int(os.getenv("UC1_WAIT_POLL_SEC", "5"))

        validation_tolerance = float(os.getenv("UC1_VALIDATION_TOLERANCE", "1.0").strip())

        shk_template_raw = os.getenv("UC1_SHK_TEMPLATE_PATH", "").strip()
        shk_template_path: Path | None = None
        if shk_template_raw:
            candidate = Path(shk_template_raw).expanduser().resolve()
            if candidate.exists():
                shk_template_path = candidate
            else:
                shk_template_path = None

        n8n_webhook_url = os.getenv("N8N_WEBHOOK_URL")
        if n8n_webhook_url:
            n8n_webhook_url = n8n_webhook_url.strip()
            if n8n_webhook_url == "":
                n8n_webhook_url = None

        if mode not in {"docling", "low_memory"}:
            raise ValueError(f"Invalid UC1_MODE='{mode}'. Must be 'docling' or 'low_memory'.")

        return Settings(
            out_root=out_root,
            mode=mode,
            wait_timeout_sec=wait_timeout_sec,
            wait_poll_sec=wait_poll_sec,
            validation_tolerance=validation_tolerance,
            shk_template_path=shk_template_path,
            n8n_webhook_url=n8n_webhook_url,
        )