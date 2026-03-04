"""
Test: LowMemoryPdfExtractor (UC1)

This test validates that the PDF extractor can:
- open a sample PDF
- generate markdown
- generate metadata
- (optionally) generate extracted images folder

Run:
    python -m pytest
"""

from pathlib import Path
from shk_uc1.adapters.pdf.lowmem_extractor import LowMemoryPdfExtractor


def test_lowmem_extractor():
    """
    Verify low-memory extractor produces markdown + metadata for sample PDF.

    Args:
        None

    Returns:
        None

    Raise:
        AssertionError: if output artifacts are missing.
    """
    project_root = Path(__file__).resolve().parents[1]
    pdf_path = project_root / "data" / "Sample-Financial-Statements-1.pdf"
    output_dir = project_root / "out" / "_test_output_parse"

    # Ensure output directory exists
    output_dir.mkdir(parents=True, exist_ok=True)

    extractor = LowMemoryPdfExtractor(pdf_path, output_dir)
    result = extractor.convert()

    assert result["markdown_path"].exists()
    assert result["metadata_path"].exists()