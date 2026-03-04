"""
UC1 Batch Runner (Parallel)

Runs UC1 pipeline for multiple PDFs in parallel using ProcessPoolExecutor.

Notes:
- Uses process-based parallelism for true CPU parallel execution.
- On Windows, multiprocessing uses "spawn"; keep worker function top-level.
"""

from __future__ import annotations

import logging
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import List, Tuple

from shk_uc1.utils.logging import setup_logging
from shk_uc1.pipeline.run_uc1 import run_uc1_pipeline

logger = logging.getLogger(__name__)


def _run_one_pdf(pdf_path: str) -> Tuple[str, str]:
    """
    Worker function to run pipeline for one PDF.

    Args:
        pdf_path (str): PDF path

    Returns:
        tuple: (pdf_path, job_id)

    Raise:
        Exception: Any pipeline errors will bubble up to parent process.
    """
    ctx = run_uc1_pipeline(pdf_path=pdf_path)
    return pdf_path, ctx.job_id


def run_uc1_batch(folder: str | Path, workers: int = 4) -> None:
    """
    Run UC1 pipeline for all PDFs under a folder in parallel.

    Args:
        folder (str | Path): Folder containing PDFs
        workers (int): Number of parallel workers

    Returns:
        None

    Raise:
        FileNotFoundError: If folder does not exist.
    """
    setup_logging()

    folder = Path(folder).resolve()
    if not folder.exists():
        raise FileNotFoundError(f"Folder not found: {folder}")

    pdfs: List[Path] = sorted(folder.glob("*.pdf"))
    if not pdfs:
        logger.warning(f"No PDF files found in: {folder}")
        return

    logger.info(f"Found {len(pdfs)} PDFs in {folder}")
    logger.info(f"Running in parallel with workers={workers}")

    # IMPORTANT: keep workers reasonable for n8n/Azure OpenAI load
    if workers > 8:
        logger.warning("workers > 8 may overload n8n / LLM rate limits. Consider 4-8.")

    ok = 0
    failed = 0

    with ProcessPoolExecutor(max_workers=workers) as ex:
        futures = {ex.submit(_run_one_pdf, str(p)): str(p) for p in pdfs}

        for fut in as_completed(futures):
            pdf_path = futures[fut]
            try:
                pdf, job_id = fut.result()
                ok += 1
                logger.info(f"[OK] {pdf} -> job_id={job_id}")
            except Exception as e:
                failed += 1
                logger.exception(f"[FAIL] {pdf_path}: {e}")

    logger.info(f"Batch completed: OK={ok}, FAILED={failed}")