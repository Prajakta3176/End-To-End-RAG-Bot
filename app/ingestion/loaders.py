from dataclasses import dataclass
from pathlib import Path
import fitz # PyMuPDF
import docx
import pandas as pd

@dataclass
class LoadedDocument:
    content : str
    metadata : dict


def load_file(file_path : str, filename: str) -> list[LoadedDocument]:
    ext = Path(filename).suffix.lower()

    if ext == ".pdf":
        return _load_pdf(file_path, filename)
    elif ext == ".docx":
        return _load_docx(file_path, filename)
    elif ext in {".xlsx", ".xls"}:
        return _load_excel(file_path, filename)
    elif ext == ".csv":
        return _load_csv(file_path, filename)
    elif ext in {".txt", ".md"}:
        return _load_text(file_path, filename)
    else:
        raise ValueError(f"Unsupported file type: {ext}")


def _load_pdf(file_path: str, filename: str) -> list[LoadedDocument]:
    docs = []
    with fitz.open(file_path) as pdf:
        for page_num, page in enumerate(pdf, start=1):
            text = page.get_text("text").strip()
            if text:
                docs.append(
                    LoadedDocument(
                        content=text,
                        metadata={"filename": filename, "file_type": "pdf", "page": page_num},
                    )
                )
    return docs

def _load_docx(file_path: str, filename: str) -> list[LoadedDocument]:
    document = docx.Document(file_path)
    parts = [p.text.strip() for p in document.paragraphs if p.text.strip()]
    # Also extract tables as markdown-style rows
    for table in document.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells)
            if row_text.strip(" |"):
                parts.append(row_text)
    content = "\n\n".join(parts)
    if not content:
        return []
    return [LoadedDocument(content=content, metadata={"filename": filename, "file_type": "docx"})]

def _load_excel(file_path: str, filename: str) -> list[LoadedDocument]:
    docs = []
    excel_file = pd.ExcelFile(file_path)
    for sheet_name in excel_file.sheet_names:
        df = excel_file.parse(sheet_name).dropna(how="all")
        if df.empty:
            continue
        text = df.to_markdown(index=False)
        docs.append(
            LoadedDocument(
                content=f"Sheet: {sheet_name}\n\n{text}",
                metadata={"filename": filename, "file_type": "excel", "sheet": sheet_name},
            )
        )
    return docs


def _load_csv(file_path: str, filename: str) -> list[LoadedDocument]:
    df = pd.read_csv(file_path).dropna(how="all")
    if df.empty:
        return []
    return [
        LoadedDocument(
            content=df.to_markdown(index=False),
            metadata={"filename": filename, "file_type": "csv"},
        )
    ]


def _load_text(file_path: str, filename: str) -> list[LoadedDocument]:
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read().strip()
    if not content:
        return []
    return [LoadedDocument(content=content, metadata={"filename": filename, "file_type": "text"})]
