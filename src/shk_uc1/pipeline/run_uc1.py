"""
UC1 Pipeline Orchestrator

This module coordinates the execution of all Python-side pipeline steps.
It does not contain business logic itself, but calls each step in sequence.

Example usage::
    from shk_uc1.pipeline.run_uc1 import run_uc1_pipeline
    run_uc1_pipeline(pdf_path="data/sample.pdf")
"""

from __future__ import annotations

import logging
from pathlib import Path

from shk_uc1.settings import Settings
from shk_uc1.utils.n8n import trigger_n8n_webhook
from shk_uc1.utils.logging import setup_logging
from shk_uc1.pipeline.context import PipelineContext

from shk_uc1.pipeline.steps.step_01_parse_pdf import step_01_parse_pdf
from shk_uc1.pipeline.steps.step_02_wait_extraction import step_02_wait_extraction
from shk_uc1.pipeline.steps.step_03_validate import step_03_validate

logger = logging.getLogger(__name__)


def run_uc1_pipeline(pdf_path: str | Path) -> PipelineContext:
    """
    Execute UC1 hybrid pipeline (Python + n8n).

    Python steps:
      01) Parse PDF -> writes parsed artifacts + manifest.json
      02) Wait for n8n -> waits for extraction_result.json

    n8n responsibility:
      - read manifest.json
      - load markdown/metadata
      - call LLM
      - write extraction_result.json at manifest.extraction_result_path

    Args:
        pdf_path (str | Path): Input PDF file path.

    Returns:
        PipelineContext: Final execution context with artifacts attached.
    """
    setup_logging()
    settings = Settings.load()

    logger.info("Starting UC1 pipeline")
    ctx = PipelineContext.create(pdf_path=pdf_path, out_root=settings.out_root)

    logger.info("Job created")
    logger.info(f"Job ID: {ctx.job_id}")
    logger.info(f"Job Dir: {ctx.job_dir}")

    # ---- Step 01: Parse PDF (Python) ----
    step_01_parse_pdf(ctx, settings)
        # ---- Trigger n8n via webhook (Option A: event-driven) ----
    if getattr(settings, "n8n_webhook_url", None):
        payload = {
            "job_id": ctx.job_id,
            # optional but useful for debugging
            "job_dir": str(ctx.job_dir),
            "manifest_path": str(ctx.job_dir / "manifest.json"),
            "markdown_path": str(ctx.markdown_path) if ctx.markdown_path else None,
            "extraction_result_path": str(ctx.extraction_result_path) if ctx.extraction_result_path else None,
        }
        try:
            status, body = trigger_n8n_webhook(settings.n8n_webhook_url, payload, timeout=10)
            logger.info(f"Triggered n8n webhook: status={status}, body={body[:200]}")
        except Exception as e:
            logger.exception(f"Failed to trigger n8n webhook: {e}")
            # Decide: fail fast or continue waiting.
            # For now, continue to wait in Step 02 (so you can still run n8n manually).
    else:
        logger.info("N8N webhook URL not set; skipping webhook trigger and proceeding to wait step.")
    # Helpful operator logs (where to look / what n8n should write)
    manifest_path = ctx.job_dir / "manifest.json"
    logger.info(f"manifest.json written: {manifest_path}")
    if ctx.extraction_result_path:
        logger.info(f"Waiting for n8n to write: {ctx.extraction_result_path}")

    # ---- Step 02: Wait for n8n extraction ----
    extraction = step_02_wait_extraction(ctx, settings)

    # Store parsed contract result on ctx for later steps
    ctx.step_artifacts["extraction_result_loaded"] = True

    logger.info("UC1 pipeline reached extraction stage successfully")
    logger.info("Next steps (validate/excel/review) are TODO and will be enabled when implemented.")
    
     # ---- Step 03: Validate extracted JSON (Python) ----
    report = step_03_validate(ctx, tolerance=str(settings.validation_tolerance))
    logger.info(f"Validation complete: status={report['status']}")
    if report["status"] == "fail":
        logger.warning("Validation FAILED. Stopping pipeline before Excel generation (Step 04).")
    return ctx