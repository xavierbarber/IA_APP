from __future__ import annotations

from io import BytesIO
from typing import Iterable

import pandas as pd
from docx import Document


def build_word_report(title: str, sections: dict[str, str]) -> bytes:
    doc = Document()
    doc.add_heading(title, level=0)
    for section_title, content in sections.items():
        doc.add_heading(section_title, level=1)
        doc.add_paragraph(content or "")
    bio = BytesIO()
    doc.save(bio)
    return bio.getvalue()


def build_excel_report(sheets: dict[str, pd.DataFrame]) -> bytes:
    bio = BytesIO()
    with pd.ExcelWriter(bio, engine="openpyxl") as writer:
        for name, df in sheets.items():
            if isinstance(df, pd.DataFrame):
                df.to_excel(writer, sheet_name=name[:31], index=False)
    return bio.getvalue()


def zip_bytes(files: Iterable[tuple[str, bytes]]) -> bytes:
    import zipfile

    bio = BytesIO()
    with zipfile.ZipFile(bio, "w", zipfile.ZIP_DEFLATED) as zf:
        for filename, content in files:
            zf.writestr(filename, content)
    return bio.getvalue()
