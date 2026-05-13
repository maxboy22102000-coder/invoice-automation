"""
excel/staging.py — 管理 invoice_staging.xlsx 的讀寫與 Schema 初始化
"""
from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

import pandas as pd
import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment
from openpyxl.utils import get_column_letter

from ocr.azure_ocr import InvoiceData

logger = logging.getLogger(__name__)

# ── 欄位定義（順序即為 Excel 欄位順序）────────────────────────────────────
COLUMNS = [
    "invoice_date",      # 發票日期 (YYYY-MM-DD)
    "invoice_number",    # 發票號碼
    "seller_tax_id",     # 賣方統一編號 (8碼)
    "total_amount",      # 含稅總金額
    "ocr_confidence",    # OCR 信心分數 (0~1)
    "source_file",       # 原始掃描檔路徑
    "reviewer",          # 審核人員姓名
    "review_status",     # 待審核 / 已確認 / 有疑問
    "狀態",              # 待匯入 / 已匯入 / 匯入失敗（RPA Bot 寫入）
    "匯入時間",          # Bot 完成匯入的時間戳（RPA Bot 寫入）
    "備註",              # 人工補充說明
]

HEADER_FILL = PatternFill(start_color="2F5597", end_color="2F5597", fill_type="solid")
HEADER_FONT = Font(color="FFFFFF", bold=True)
WARNING_FILL = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")  # 黃色警告
ERROR_FILL = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")    # 紅色失敗


def append_invoice(data: InvoiceData, excel_path: Path, threshold: float = 0.85) -> None:
    """
    將一筆 InvoiceData 附加到 Excel 暫存檔。
    若檔案不存在，自動建立並初始化 Schema。
    若 invoice_number 已存在，跳過（冪等性保護）。
    """
    excel_path.parent.mkdir(parents=True, exist_ok=True)

    if excel_path.exists():
        df = pd.read_excel(excel_path, engine="openpyxl", dtype=str)
    else:
        df = pd.DataFrame(columns=COLUMNS)

    # ── 冪等性保護：同一張發票不重複插入 ────────────────────────────────
    if data.invoice_number and data.invoice_number in df["invoice_number"].values:
        logger.warning(f"發票已存在，跳過: {data.invoice_number}")
        return

    new_row = pd.DataFrame([{
        "invoice_date": data.invoice_date,
        "invoice_number": data.invoice_number,
        "seller_tax_id": data.seller_tax_id,
        "total_amount": data.total_amount,
        "ocr_confidence": data.ocr_confidence,
        "source_file": data.source_file,
        "reviewer": "",
        "review_status": "待審核",
        "狀態": "待匯入",
        "匯入時間": "",
        "備註": "",
    }])

    df = pd.concat([df, new_row], ignore_index=True)
    _save_with_style(df, excel_path, threshold)
    logger.info(f"已寫入 Excel: {data.invoice_number} → {excel_path}")


def _save_with_style(df: pd.DataFrame, excel_path: Path, threshold: float) -> None:
    """儲存 DataFrame 並套用樣式（標題列顏色、低信心警告標記）"""
    with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="發票暫存")
        ws = writer.sheets["發票暫存"]

        # ── 標題列樣式 ─────────────────────────────────────────────────
        for col_idx, _ in enumerate(df.columns, start=1):
            cell = ws.cell(row=1, column=col_idx)
            cell.fill = HEADER_FILL
            cell.font = HEADER_FONT
            cell.alignment = Alignment(horizontal="center", vertical="center")

        # ── 自動欄寬 ───────────────────────────────────────────────────
        for col_idx, col_name in enumerate(df.columns, start=1):
            max_len = max(len(str(col_name)), df[col_name].astype(str).map(len).max())
            ws.column_dimensions[get_column_letter(col_idx)].width = min(max_len + 4, 40)

        # ── 低信心分數標記黃色 ─────────────────────────────────────────
        conf_col_idx = COLUMNS.index("ocr_confidence") + 1
        status_col_idx = COLUMNS.index("狀態") + 1

        for row_idx in range(2, len(df) + 2):  # row 1 = header
            conf_cell = ws.cell(row=row_idx, column=conf_col_idx)
            try:
                if float(conf_cell.value or 1.0) < threshold:
                    for col in range(1, len(COLUMNS) + 1):
                        ws.cell(row=row_idx, column=col).fill = WARNING_FILL
            except (ValueError, TypeError):
                pass

            # 匯入失敗標記紅色
            status_cell = ws.cell(row=row_idx, column=status_col_idx)
            if status_cell.value == "匯入失敗":
                for col in range(1, len(COLUMNS) + 1):
                    ws.cell(row=row_idx, column=col).fill = ERROR_FILL

        # ── 凍結標題列 ─────────────────────────────────────────────────
        ws.freeze_panes = "A2"
