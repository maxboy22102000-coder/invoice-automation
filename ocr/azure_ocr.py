"""
ocr/azure_ocr.py — 使用 Azure Form Recognizer (prebuilt-invoice) 擷取欄位
PDF 多頁時：每頁拆成獨立 PDF 分別送 API，保證每頁一筆資料
"""
from __future__ import annotations

import io
import logging
from pathlib import Path
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class InvoiceData:
    """OCR 擷取結果的資料模型"""
    invoice_date: str = ""
    invoice_number: str = ""
    seller_tax_id: str = ""
    total_amount: str = ""
    ocr_confidence: float = 0.0
    source_file: str = ""
    raw_fields: dict = field(default_factory=dict)


def analyze_invoice(
    file_path: Path, endpoint: str, api_key: str
) -> "InvoiceData | list[InvoiceData]":
    """
    呼叫 Azure Form Recognizer 的預建發票模型（prebuilt-invoice）。

    - JPEG/PNG → 回傳單一 InvoiceData
    - PDF 單頁  → 回傳單一 InvoiceData
    - PDF 多頁  → 拆頁後逐頁送 API，回傳 list[InvoiceData]（每頁一筆）
    """
    from azure.ai.formrecognizer import DocumentAnalysisClient  # noqa: PLC0415
    from azure.core.credentials import AzureKeyCredential       # noqa: PLC0415

    client = DocumentAnalysisClient(
        endpoint=endpoint.rstrip("/"),
        credential=AzureKeyCredential(api_key),
    )

    suffix = file_path.suffix.lower()

    if suffix == ".pdf":
        return _analyze_pdf_pages(client, file_path)
    else:
        return _analyze_single(client, file_path, source_file=str(file_path))


def _analyze_pdf_pages(client, file_path: Path) -> "InvoiceData | list[InvoiceData]":
    """拆 PDF 為單頁，逐頁送 API"""
    from pypdf import PdfReader, PdfWriter  # noqa: PLC0415

    reader = PdfReader(str(file_path))
    total = len(reader.pages)
    logger.info(f"PDF 共 {total} 頁，逐頁分析中: {file_path.name}")

    results: list[InvoiceData] = []
    for i, page in enumerate(reader.pages):
        writer = PdfWriter()
        writer.add_page(page)

        buf = io.BytesIO()
        writer.write(buf)
        buf.seek(0)

        source_label = f"{file_path} (p.{i+1}/{total})"
        logger.info(f"送出第 {i+1}/{total} 頁")

        poller = client.begin_analyze_document("prebuilt-invoice", buf)
        result = poller.result()

        if result.documents:
            inv = _parse_doc(result.documents[0], source_file=source_label)
        else:
            logger.warning(f"第 {i+1} 頁未識別出發票內容")
            inv = InvoiceData(source_file=source_label)

        results.append(inv)

    return results if total > 1 else results[0]


def _analyze_single(client, file_path: Path, source_file: str) -> InvoiceData:
    """送單一圖片/單頁 PDF"""
    logger.info(f"開始分析: {file_path.name}")
    with open(file_path, "rb") as f:
        poller = client.begin_analyze_document("prebuilt-invoice", f)
    result = poller.result()

    if not result.documents:
        logger.warning(f"Azure 未識別出任何發票內容: {file_path.name}")
        return InvoiceData(source_file=source_file)

    return _parse_doc(result.documents[0], source_file=source_file)


def _parse_doc(doc, source_file: str) -> InvoiceData:
    """
    解析單一 AnalyzedDocument 欄位：
      InvoiceDate  → 發票日期
      InvoiceId    → 發票號碼
      VendorTaxId  → 賣方統一編號
      InvoiceTotal → 含稅總金額
    """
    data = InvoiceData(source_file=source_file)
    fields = doc.fields or {}
    confidences: list[float] = []

    def _get(name: str):
        return fields.get(name)

    # ── 發票日期 ──────────────────────────────────────────────────────────
    f = _get("InvoiceDate")
    if f:
        data.invoice_date = str(f.value or f.content or "").strip()
        if f.confidence is not None:
            confidences.append(f.confidence)

    # ── 發票號碼 ──────────────────────────────────────────────────────────
    f = _get("InvoiceId")
    if f:
        data.invoice_number = str(f.value or f.content or "").strip()
        if f.confidence is not None:
            confidences.append(f.confidence)

    # ── 賣方統一編號 ──────────────────────────────────────────────────────
    f = _get("VendorTaxId")
    if f:
        data.seller_tax_id = str(f.value or f.content or "").strip()
        if f.confidence is not None:
            confidences.append(f.confidence)

    # ── 含稅總金額 ────────────────────────────────────────────────────────
    f = _get("InvoiceTotal")
    if f:
        val = f.value  # CurrencyValue 物件
        if hasattr(val, "amount") and val.amount is not None:
            data.total_amount = str(val.amount)
        else:
            data.total_amount = str(f.content or "").strip()
        if f.confidence is not None:
            confidences.append(f.confidence)

    # ── 整體信心分數 ──────────────────────────────────────────────────────
    data.ocr_confidence = round(sum(confidences) / len(confidences), 4) if confidences else 0.0
    data.raw_fields = {k: str(v.content) for k, v in fields.items() if v and v.content}

    logger.info(
        f"解析完成: invoice_number={data.invoice_number}, confidence={data.ocr_confidence}"
    )
    return data
