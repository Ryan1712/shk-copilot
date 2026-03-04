"""
Job Manifest Contract (Python <-> n8n)

This module defines the manifest.json format used to hand off a parsing job
from Python to n8n. n8n should read this manifest, load markdown/metadata,
call LLM, then write extraction_result.json to the specified output path.

Example manifest fields:
- job_id
- source_pdf
- markdown_path
- metadata_path
- extraction_result_path
- prompt_version
- created_at
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Dict, Any
import json


@dataclass(frozen=True)
class JobManifest:
    """
    Defines the contract for manifest.json.

    Args:
        job_id: unique job id
        source_pdf: input pdf path
        markdown_path: parsed markdown path
        metadata_path: parser metadata path
        extraction_result_path: where n8n must write extraction_result.json
        prompt_version: prompt version tag (e.g. "v1")
        created_at: ISO timestamp
    """

    job_id: str
    source_pdf: str
    markdown_path: str
    metadata_path: str
    extraction_result_path: str
    prompt_version: str
    created_at: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def save(self, path: Path) -> None:
        path.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")

    @staticmethod
    def build(
        job_id: str,
        source_pdf: Path,
        markdown_path: Path,
        metadata_path: Path,
        extraction_result_path: Path,
        prompt_version: str = "v1",
    ) -> "JobManifest":
        return JobManifest(
            job_id=job_id,
            source_pdf=str(source_pdf),
            markdown_path=str(markdown_path),
            metadata_path=str(metadata_path),
            extraction_result_path=str(extraction_result_path),
            prompt_version=prompt_version,
            created_at=datetime.now().isoformat(),
        )
    
    @staticmethod
    def load(path: Path) -> "JobManifest":
        obj = json.loads(path.read_text(encoding="utf-8"))

        # Required fields (fail fast if missing)
        required = ["job_id", "source_pdf", "markdown_path", "metadata_path", "extraction_result_path"]
        missing = [k for k in required if k not in obj or obj[k] in (None, "")]
        if missing:
            raise ValueError(f"manifest.json missing required fields: {missing}. path={path}")

        return JobManifest(
            job_id=obj["job_id"],
            source_pdf=obj["source_pdf"],
            markdown_path=obj["markdown_path"],
            metadata_path=obj["metadata_path"],
            extraction_result_path=obj["extraction_result_path"],
            prompt_version=obj.get("prompt_version", "v1"),
            created_at=obj.get("created_at", ""),
        )