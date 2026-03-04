"""
Step 01 - Parse PDF

This step converts the input PDF into structured Markdown + metadata,
then writes manifest.json (Python -> n8n handoff contract).

Artifacts:
- <job_dir>/01_parse/parsed.md
- <job_dir>/01_parse/metadata.json
- <job_dir>/02_extract/extraction_result.json (to be written by n8n)
- <job_dir>/manifest.json
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict
from shutil import move

from shk_uc1.adapters.pdf.lowmem_extractor import LowMemoryPdfExtractor
from shk_uc1.contracts.job_manifest import JobManifest


def _require_result_key(result: Dict[str, Any], key: str) -> Path:
    if key not in result:
        raise KeyError(
            f"PDF extractor result missing key '{key}'. "
            f"Got keys: {list(result.keys())}"
        )
    return Path(result[key])


def step_01_parse_pdf(ctx, settings) -> None:
    # --- Create step directories ---
    parse_dir = ctx.job_dir / "01_parse"
    parse_dir.mkdir(parents=True, exist_ok=True)

    extract_dir = ctx.job_dir / "02_extract"
    extract_dir.mkdir(parents=True, exist_ok=True)

    # --- Parse PDF ---
    extractor = LowMemoryPdfExtractor(
        pdf_path=ctx.pdf_path,
        output_dir=parse_dir,
    )

    result = extractor.convert()

    # Extract dynamic filenames
    original_markdown_path = _require_result_key(result, "markdown_path")
    original_metadata_path = _require_result_key(result, "metadata_path")

    # --- Normalize filenames (NEW BLOCK - SAFE) ---
    normalized_markdown_path = parse_dir / "parsed.md"
    normalized_metadata_path = parse_dir / "metadata.json"

    if original_markdown_path != normalized_markdown_path:
        move(original_markdown_path, normalized_markdown_path)

    if original_metadata_path != normalized_metadata_path:
        move(original_metadata_path, normalized_metadata_path)

    ctx.markdown_path = normalized_markdown_path
    ctx.metadata_path = normalized_metadata_path

    # --- Where n8n must write output ---
    extraction_result_path = extract_dir / "extraction_result.json"

    # Create empty placeholder file so n8n can overwrite it
    extraction_result_path.parent.mkdir(parents=True, exist_ok=True)
    extraction_result_path.write_text("", encoding="utf-8")

    ctx.extraction_result_path = extraction_result_path

    # Ensure parent exists (important for n8n write nodes)
    extraction_result_path.parent.mkdir(parents=True, exist_ok=True)

    # --- Write manifest ---
    manifest_path = ctx.job_dir / "manifest.json"

    manifest = JobManifest.build(
        job_id=ctx.job_id,
        source_pdf=Path(ctx.pdf_path),
        markdown_path=Path(ctx.markdown_path),
        metadata_path=Path(ctx.metadata_path),
        extraction_result_path=Path(ctx.extraction_result_path),
        prompt_version="v1",
    )
    manifest.save(manifest_path)

    # --- Record artifacts ---
    ctx.step_artifacts["01_parse_dir"] = str(parse_dir)
    ctx.step_artifacts["02_extract_dir"] = str(extract_dir)
    ctx.step_artifacts["markdown_path"] = str(ctx.markdown_path)
    ctx.step_artifacts["metadata_path"] = str(ctx.metadata_path)
    ctx.step_artifacts["extraction_result_path"] = str(ctx.extraction_result_path)
    ctx.step_artifacts["manifest_path"] = str(manifest_path)