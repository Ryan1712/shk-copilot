"""
UC1 Command Line Interface

This module provides the command-line entrypoint for running the UC1
hybrid pipeline.

Example usage::
    python -m shk_uc1.cli run --pdf data/sample.pdf
    python -m shk_uc1.cli batch --folder data --workers 4
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from shk_uc1.pipeline.run_uc1 import run_uc1_pipeline
from shk_uc1.pipeline.run_batch import run_uc1_batch


def main() -> None:
    """
    Parse CLI arguments and execute selected command.

    Args:
        None

    Returns:
        None

    Raise:
        SystemExit: If invalid arguments are provided.
    """
    parser = argparse.ArgumentParser(description="SHK UC1 Hybrid Pipeline")

    subparsers = parser.add_subparsers(dest="command", required=True)

    # run: single PDF
    run_parser = subparsers.add_parser("run", help="Run UC1 pipeline for a single PDF")
    run_parser.add_argument("--pdf", required=True, help="Path to input PDF file")

    # batch: folder of PDFs (parallel)
    batch_parser = subparsers.add_parser("batch", help="Run UC1 pipeline for multiple PDFs in parallel")
    batch_parser.add_argument("--folder", required=True, help="Folder containing PDF files")
    batch_parser.add_argument("--workers", type=int, default=4, help="Number of parallel workers (default: 4)")

    args = parser.parse_args()

    if args.command == "run":
        run_uc1_pipeline(pdf_path=args.pdf)
        return

    if args.command == "batch":
        run_uc1_batch(folder=args.folder, workers=args.workers)
        return


if __name__ == "__main__":
    main()