"""
main.py — 發票 OCR 自動化系統進入點
執行方式: python main.py
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

import config
from ocr.azure_ocr import analyze_invoice
from ocr.image_preprocessor import preprocess
from excel.staging import append_invoice
from watcher.folder_watcher import start_watching

# ── 日誌設定 ────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(
            config.ERROR_LOG_PATH.parent / "app.log", encoding="utf-8"
        ),
    ],
)
logger = logging.getLogger(__name__)


def process_file(file_path: Path) -> None:
    """
    單一檔案的完整處理流程:
      1. 影像前處理（JPG/PNG 去歪斜 + 對比增強）
      2. Azure OCR 擷取發票欄位
      3. 附加到 Excel 暫存檔（含信心分數標色）
    """
    logger.info(f"═══ 開始處理: {file_path.name} ═══")

    # Step 1: 影像前處理（PDF 直接略過）
    processed_path = preprocess(file_path, output_dir=file_path.parent / "_processed")

    # Step 2: OCR（PDF 多頁時回傳 list，单张图片回传 InvoiceData）
    result = analyze_invoice(
        file_path=processed_path,
        endpoint=config.AZURE_ENDPOINT,
        api_key=config.AZURE_KEY,
    )

    # 統一轉成 list 方便處理
    invoice_list = result if isinstance(result, list) else [result]

    # Step 3: 寫入 Excel（每頁一列）
    for invoice_data in invoice_list:
        invoice_data.source_file = str(file_path)
        append_invoice(
            data=invoice_data,
            excel_path=config.EXCEL_OUTPUT_PATH,
            threshold=config.OCR_CONFIDENCE_THRESHOLD,
        )

    pages = len(invoice_list)
    avg_conf = round(sum(d.ocr_confidence for d in invoice_list) / pages, 4)
    logger.info(f"═══ 完成: {file_path.name} | {pages} 頁 | 平均信心分數: {avg_conf} ═══")


def main() -> None:
    logger.info("🚀 發票 OCR 自動化系統啟動")
    logger.info(f"   監聽資料夾: {config.WATCH_FOLDER}")
    logger.info(f"   Excel 輸出: {config.EXCEL_OUTPUT_PATH}")

    # 確認設定有效
    if not config.AZURE_ENDPOINT or not config.AZURE_KEY:
        logger.error("❌ 請先設定 .env 檔案中的 Azure API 金鑰！")
        sys.exit(1)

    start_watching(
        watch_folder=config.WATCH_FOLDER,
        callback=process_file,
        supported_extensions=config.SUPPORTED_EXTENSIONS,
    )


if __name__ == "__main__":
    main()
