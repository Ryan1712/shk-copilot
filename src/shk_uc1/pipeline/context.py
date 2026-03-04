"""
Pipeline Context (UC1)

Shared runtime context passed between all pipeline steps.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional


@dataclass
class PipelineContext:
    """
    Shared state object for UC1 pipeline execution.
    """

    job_id: str
    pdf_path: Path
    job_dir: Path

    markdown_path: Optional[Path] = None
    metadata_path: Optional[Path] = None
    extraction_result_path: Optional[Path] = None

    draft_excel_path: Optional[Path] = None

    normalized_json_path: Optional[Path] = None
    validation_report_path: Optional[Path] = None

    validation_report: Optional[Dict[str, Any]] = None
    extracted_payload: Optional[Dict[str, Any]] = None

    flags: Optional[Dict[str, Any]] = None
    step_artifacts: Dict[str, Any] = field(default_factory=dict)

    @staticmethod
    def create(pdf_path: str | Path, out_root: Path) -> "PipelineContext":
        pdf_path = Path(pdf_path).resolve()
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")

        out_root = Path(out_root).resolve()
        out_root.mkdir(parents=True, exist_ok=True)

        jobs_root = out_root / "jobs"
        jobs_root.mkdir(parents=True, exist_ok=True)

        job_id = str(uuid.uuid4())
        job_dir = jobs_root / job_id
        job_dir.mkdir(parents=True, exist_ok=True)

        # Create standard subfolders
        for folder in [
            "01_parse",
            "02_extract",
            "03_validate",
            "04_excel",
            "05_review",
        ]:
            (job_dir / folder).mkdir(exist_ok=True)

        ctx = PipelineContext(
            job_id=job_id,
            pdf_path=pdf_path,
            job_dir=job_dir,
        )

        # Useful standard paths (helps debugging + n8n wiring)
        ctx.step_artifacts["job_id"] = job_id
        ctx.step_artifacts["job_dir"] = str(job_dir)
        ctx.step_artifacts["manifest_path"] = str(job_dir / "manifest.json")
        ctx.step_artifacts["parse_dir"] = str(job_dir / "01_parse")
        ctx.step_artifacts["extract_dir"] = str(job_dir / "02_extract")
        ctx.step_artifacts["validate_dir"] = str(job_dir / "03_validate")
        ctx.step_artifacts["normalized_json_path"] = str(job_dir / "03_validate" / "normalized.json")
        ctx.step_artifacts["validation_report_path"] = str(job_dir / "03_validate" / "validation_report.json")
        ctx.step_artifacts["draft_excel_path"] = str(job_dir / "04_excel" / "draft.xlsx")
        ctx.step_artifacts["excel_dir"] = str(job_dir / "04_excel")
        ctx.step_artifacts["review_dir"] = str(job_dir / "05_review")

        return ctx