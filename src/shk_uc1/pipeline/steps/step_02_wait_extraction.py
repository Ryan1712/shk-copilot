from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

from shk_uc1.contracts.job_manifest import JobManifest
from shk_uc1.contracts.extraction_result import ExtractionResult


@dataclass
class ExtractionResultCompat:
    """
    Fallback contract when extraction_result.json is already a final JSON object
    (like the one you pasted), not the ExtractionResult contract shape.
    """
    job_id: Optional[str]
    extracted_at: Optional[str]
    data: Dict[str, Any]

    @staticmethod
    def from_raw_json(obj: Dict[str, Any], ctx_job_id: str) -> "ExtractionResultCompat":
        # If the file IS already {prompt_version, data, warnings}, keep as-is in data
        # We store the whole JSON as "data" so next steps can use doc["data"].
        # (Alternative: store only obj["data"] — but then you lose warnings/prompt_version.)
        return ExtractionResultCompat(
            job_id=obj.get("job_id") or None,
            extracted_at=obj.get("extracted_at") or obj.get("extractedAt") or None,
            data=obj,
        )


def step_02_wait_extraction(ctx, settings):
    manifest_path = ctx.job_dir / "manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"manifest.json not found: {manifest_path}")

    # Resolve result_path from manifest (authoritative), fallback to ctx if set
    try:
        manifest = JobManifest.load(manifest_path)  # if implemented
        result_path = Path(manifest.extraction_result_path)
    except AttributeError:
        obj = json.loads(manifest_path.read_text(encoding="utf-8"))
        result_path = Path(obj["extraction_result_path"])

    if ctx.extraction_result_path:
        result_path = Path(ctx.extraction_result_path)

    # Make ctx.extraction_result_path authoritative from here on
    ctx.extraction_result_path = result_path
    ctx.step_artifacts["waiting_extraction_result_path"] = str(result_path)

    timeout = int(getattr(settings, "wait_timeout_sec", 900))
    poll = float(getattr(settings, "wait_poll_sec", 5))

    start = time.time()
    while time.time() - start < timeout:
        if result_path.exists() and result_path.stat().st_size > 0:
            # Try strict contract first
            try:
                extraction = ExtractionResult.load(result_path, fallback_job_id=ctx.job_id)
                # sanity check if contract provides job_id
                if getattr(extraction, "job_id", None) and extraction.job_id != ctx.job_id:
                    raise ValueError(
                        f"job_id mismatch: ctx.job_id={ctx.job_id} vs extraction.job_id={extraction.job_id}"
                    )
                ctx.extracted_payload = extraction.data
                ctx.step_artifacts["extraction_loaded_at"] = getattr(extraction, "extracted_at", None)
                ctx.step_artifacts["extraction_contract"] = "ExtractionResult"
                ctx.step_artifacts["extraction_result_path"] = str(result_path)
                return extraction

            except Exception:
                # Fallback: file is already the extracted JSON object
                obj = json.loads(result_path.read_text(encoding="utf-8"))
                compat = ExtractionResultCompat.from_raw_json(obj, ctx_job_id=ctx.job_id)

                # sanity check if file contains job_id
                if compat.job_id and compat.job_id != ctx.job_id:
                    raise ValueError(
                        f"job_id mismatch: ctx.job_id={ctx.job_id} vs extraction.job_id={compat.job_id}"
                    )

                ctx.extracted_payload = compat.data
                ctx.step_artifacts["extraction_loaded_at"] = compat.extracted_at
                ctx.step_artifacts["extraction_contract"] = "compat_raw_json"
                ctx.step_artifacts["extraction_result_path"] = str(result_path)
                return compat

        time.sleep(poll)

    raise TimeoutError(f"Timeout after {timeout}s waiting for: {result_path}")