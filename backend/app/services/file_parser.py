"""Safe complaint document parser for CSV, XLSX, PDF, and plain text files."""

from __future__ import annotations

import csv
import io
from typing import Any
from pypdf import PdfReader
import openpyxl


def parse_uploaded_complaints(filename: str, content: bytes) -> list[dict[str, Any]]:
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if ext == "csv":
        return _parse_csv(content)
    if ext in ("xlsx", "xlsm"):
        return _parse_xlsx(content)
    if ext == "pdf":
        return _parse_pdf(filename, content)
    if ext in ("txt", "log", "md"):
        return _parse_text(filename, content)
    raise ValueError(f"Unsupported file format '.{ext}'. Allowed: csv, xlsx, pdf, txt")


def _normalize_row(row: dict[str, Any], idx: int, source: str) -> dict[str, Any] | None:
    lower_map = {str(k).strip().lower(): v for k, v in row.items() if k is not None}
    desc = (
        lower_map.get("description")
        or lower_map.get("complaint")
        or lower_map.get("details")
        or lower_map.get("narrative")
        or lower_map.get("text")
        or ""
    )
    desc_str = str(desc).strip()
    if not desc_str:
        # Concatenate all non-empty columns
        desc_str = " | ".join(str(v).strip() for v in row.values() if v is not None and str(v).strip())
    if len(desc_str) < 5:
        return None

    title = str(
        lower_map.get("title")
        or lower_map.get("subject")
        or lower_map.get("category")
        or f"Uploaded Complaint #{idx}"
    ).strip()[:250]
    complainant = str(lower_map.get("complainant") or lower_map.get("complainant_name") or lower_map.get("name") or "Citizen Complainant").strip()[:120]
    district = str(lower_map.get("district") or lower_map.get("location") or lower_map.get("city") or "Chennai").strip()[:80]
    category = str(lower_map.get("category") or lower_map.get("type") or "").strip()[:80]
    loss_raw = lower_map.get("loss_amount_inr") or lower_map.get("loss") or lower_map.get("amount") or 0
    try:
        loss = float(str(loss_raw).replace(",", "").replace("₹", "").replace("Rs.", "").strip() or 0)
    except ValueError:
        loss = 0.0

    return {
        "title": title,
        "description": desc_str,
        "complainant_name": complainant,
        "district": district,
        "category": category or "Online Financial Fraud",
        "loss_amount_inr": max(0.0, loss),
        "source": source,
    }


def _parse_csv(content: bytes) -> list[dict[str, Any]]:
    text = content.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    records = []
    for idx, row in enumerate(reader, start=1):
        rec = _normalize_row(row, idx, "csv")
        if rec:
            records.append(rec)
    return records[:200]


def _parse_xlsx(content: bytes) -> list[dict[str, Any]]:
    wb = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    wb.close()
    if not rows:
        return []
    headers = [str(h or f"col_{i}").strip() for i, h in enumerate(rows[0])]
    records = []
    for idx, vals in enumerate(rows[1:], start=1):
        row = {headers[i]: vals[i] if i < len(vals) else None for i in range(len(headers))}
        rec = _normalize_row(row, idx, "xlsx")
        if rec:
            records.append(rec)
    return records[:200]


def _parse_pdf(filename: str, content: bytes) -> list[dict[str, Any]]:
    reader = PdfReader(io.BytesIO(content))
    pages = [page.extract_text() or "" for page in reader.pages[:25]]
    full_text = "\n".join(pages).strip()
    if not full_text:
        raise ValueError("PDF contains no extractable text layer.")
    return [{
        "title": f"PDF Complaint: {filename[:180]}",
        "description": full_text[:12000],
        "complainant_name": "PDF Submitter",
        "district": "Chennai",
        "category": "Online Financial Fraud",
        "loss_amount_inr": 0.0,
        "source": "pdf",
    }]


def _parse_text(filename: str, content: bytes) -> list[dict[str, Any]]:
    text = content.decode("utf-8", errors="replace").strip()
    if not text:
        raise ValueError("Uploaded text file is empty.")
    return [{
        "title": f"Text Complaint: {filename[:180]}",
        "description": text[:12000],
        "complainant_name": "Text Submitter",
        "district": "Chennai",
        "category": "Online Financial Fraud",
        "loss_amount_inr": 0.0,
        "source": "text",
    }]
