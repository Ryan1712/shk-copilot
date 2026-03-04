"""
Low Memory PDF Extractor (Full Mode)

This extractor converts PDF into:
- Structured Markdown (page-based)
- Extracted Tables (Markdown format)
- Extracted Images (PNG files)
- Metadata JSON (pages, tables, images)

Designed for:
- <8GB RAM environments
- Windows compatibility
- POC financial statement extraction

Example usage::
    extractor = LowMemoryPdfExtractor(pdf_path, output_dir)
    result = extractor.convert()
"""

from __future__ import annotations

import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Dict, List
from io import BytesIO
import fitz  # PyMuPDF
import pdfplumber
from PIL import Image


class LowMemoryPdfExtractor:
    """
    Extract PDF into Markdown + metadata using fitz and pdfplumber.
    """

    def __init__(self, pdf_path: Path, output_dir: Path):
        self.pdf_path = pdf_path
        self.output_dir = output_dir
        self.images_dir = output_dir / "images"
        self.images_dir.mkdir(exist_ok=True, parents=True)

    def _clean_text(self, text: str) -> str:
        """
        Clean extracted text for Markdown formatting.
        """
        text = unicodedata.normalize("NFC", text)
        text = re.sub(r"Page \d+ of \d+", "", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def _extract_text(self) -> List[str]:
        """
        Extract page-wise text using PyMuPDF.
        """
        doc = fitz.open(str(self.pdf_path))
        pages_text = []

        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text("text") or ""
            pages_text.append(self._clean_text(text))

        doc.close()
        return pages_text

    def _extract_tables(self) -> List[Dict]:
        """
        Extract tables using pdfplumber and convert to Markdown.
        """
        tables = []

        with pdfplumber.open(str(self.pdf_path)) as pdf:
            for page_index, page in enumerate(pdf.pages, start=1):
                raw_tables = page.extract_tables() or []
                for tbl_index, table in enumerate(raw_tables):
                    if not table or len(table) < 2:
                        continue

                    headers = table[0]
                    rows = table[1:]

                    header_line = "| " + " | ".join(str(h or "") for h in headers) + " |"
                    sep_line = "| " + " | ".join("---" for _ in headers) + " |"
                    row_lines = [
                        "| " + " | ".join(str(cell or "") for cell in row) + " |"
                        for row in rows
                    ]

                    markdown_table = "\n".join([header_line, sep_line] + row_lines)

                    tables.append({
                        "page": page_index,
                        "table_index": tbl_index,
                        "markdown": markdown_table,
                    })

        return tables

    def _extract_images(self) -> List[Dict]:
        """
        Extract embedded images from PDF using PyMuPDF.
        """
        doc = fitz.open(str(self.pdf_path))
        image_metadata = []
        img_counter = 0

        for page_index in range(len(doc)):
            page = doc[page_index]
            images = page.get_images(full=True)

            for img in images:
                xref = img[0]
                base_image = doc.extract_image(xref)

                if not base_image:
                    continue

                image_bytes = base_image["image"]

                try:
                    image = Image.open(BytesIO(image_bytes))
                except Exception:
                    continue  # Skip corrupted images

                # Skip tiny icons/logos
                if image.width < 50 or image.height < 50:
                    continue

                img_counter += 1
                filename = f"figure-{page_index+1}-{img_counter}.png"
                img_path = self.images_dir / filename

                image.save(img_path)

                image_metadata.append({
                    "filename": filename,
                    "page": page_index + 1,
                    "width": image.width,
                    "height": image.height,
                })

        doc.close()
        return image_metadata
    def convert(self) -> Dict:
        """
        Convert PDF into Markdown and metadata.
        """
        start_time = datetime.now()

        pages_text = self._extract_text()
        tables = self._extract_tables()
        images = self._extract_images()

        markdown_parts = []
        markdown_parts.append(f"# {self.pdf_path.stem}\n")

        for idx, text in enumerate(pages_text, start=1):
            markdown_parts.append(f"\n## Page {idx}\n\n{text}\n")

        if tables:
            markdown_parts.append("\n---\n\n## Extracted Tables\n\n")
            for tbl in tables:
                markdown_parts.append(
                    f"### Table (Page {tbl['page']})\n\n{tbl['markdown']}\n\n"
                )

        markdown_content = "\n".join(markdown_parts)

        markdown_path = self.output_dir / f"{self.pdf_path.stem}.md"
        markdown_path.write_text(markdown_content, encoding="utf-8")

        metadata = {
            "source_pdf": str(self.pdf_path),
            "num_pages": len(pages_text),
            "num_tables": len(tables),
            "num_images": len(images),
            "tables": tables,
            "images": images,
            "conversion_time_sec": (datetime.now() - start_time).total_seconds(),
        }

        metadata_path = self.output_dir / f"{self.pdf_path.stem}_metadata.json"
        metadata_path.write_text(json.dumps(metadata, indent=2))

        return {
            "markdown_path": markdown_path,
            "metadata_path": metadata_path,
            "metadata": metadata,
        }