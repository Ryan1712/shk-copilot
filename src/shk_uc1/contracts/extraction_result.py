"""
Extraction Result Contract (n8n -> Python)

This module defines the extraction_result.json format written by n8n after
calling the LLM. Python will read this file, validate/normalize it, then
continue with validation + excel mapping.

Notes:
- Keep fields stable (contract).
- Add new fields by appending (backward compatible).
- n8n should always write valid JSON to `extraction_result_path` from manifest.

Example fields:
- job_id
- prompt_version
- model
- extracted_at
- token_usage
- data (the extracted invoice payload)
"""

from __future__ import annotations

from dataclasses import dataclass, asdict, field
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional
import json


@dataclass(frozen=True)
class ExtractionResult:
    """
    Defines the contract for extraction_result.json.

    Args:
        job_id: unique job id (must match manifest.job_id)
        prompt_version: prompt version tag (e.g. "v1")
        model: LLM model identifier (e.g. "gpt-4.1-mini-2025-04-14")
        extracted_at: ISO timestamp when LLM extraction finished
        token_usage: optional token usage stats (shape depends on provider)
        data: extracted payload (invoice fields, line items, etc.)
        warnings: optional list of warning strings
        raw: optional raw LLM response (if you decide to keep it)
    """

    job_id: str
    prompt_version: str
    model: str
    extracted_at: str
    token_usage: Optional[Dict[str, Any]] = None
    data: Dict[str, Any] = field(default_factory=dict)
    warnings: Optional[list[str]] = None
    raw: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def save(self, path: Path) -> None:
        path.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")

    @staticmethod
    def load(path: Path, fallback_job_id: str | None = None) -> "ExtractionResult":
        obj = json.loads(path.read_text(encoding="utf-8"))

        # If n8n wrote the "minimal" object (like your current file), it may not include job_id/model/extracted_at.
        job_id = obj.get("job_id") or (fallback_job_id or "")
        prompt_version = obj.get("prompt_version", "v1")

        # Some flows may store model under different keys, keep tolerant
        model = obj.get("model") or obj.get("model_name") or ""

        extracted_at = obj.get("extracted_at") or obj.get("extractedAt") or ""
        token_usage = obj.get("token_usage") or obj.get("usage")  # tolerant alias
        data = obj.get("data") or {}

        # Allow both warnings: [] or warnings missing
        warnings = obj.get("warnings")

        # raw may be missing; allow raw_llm_output string too
        raw = obj.get("raw")
        if raw is None and "raw_llm_output" in obj:
            raw = {"raw_llm_output": obj.get("raw_llm_output")}

        return ExtractionResult(
            job_id=job_id,
            prompt_version=prompt_version,
            model=model,
            extracted_at=extracted_at,
            token_usage=token_usage,
            data=data,
            warnings=warnings,
            raw=raw,
        )

    @staticmethod
    def build(
        job_id: str,
        data: Dict[str, Any],
        model: str,
        prompt_version: str = "v1",
        token_usage: Optional[Dict[str, Any]] = None,
        warnings: Optional[list[str]] = None,
        raw: Optional[Dict[str, Any]] = None,
    ) -> "ExtractionResult":
        return ExtractionResult(
            job_id=job_id,
            prompt_version=prompt_version,
            model=model,
            extracted_at=datetime.now().isoformat(),
            token_usage=token_usage,
            data=data,
            warnings=warnings,
            raw=raw,
        )