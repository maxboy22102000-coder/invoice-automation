"""
config.py — 讀取 .env 設定，提供全域常數給各模組使用
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# 載入專案根目錄的 .env 檔
load_dotenv(dotenv_path=Path(__file__).parent / ".env")


# ── Azure ──────────────────────────────────────────────────────────────────
AZURE_ENDPOINT: str = os.environ["AZURE_DOC_INTELLIGENCE_ENDPOINT"]
AZURE_KEY: str = os.environ["AZURE_DOC_INTELLIGENCE_KEY"]

# ── 資料夾路徑 ──────────────────────────────────────────────────────────────
WATCH_FOLDER: Path = Path(os.getenv("WATCH_FOLDER", r"C:\ScannedInvoices"))
EXCEL_OUTPUT_PATH: Path = Path(
    os.getenv("EXCEL_OUTPUT_PATH", r"C:\InvoiceAutomation\data\invoice_staging.xlsx")
)
ERROR_LOG_PATH: Path = Path(
    os.getenv("ERROR_LOG_PATH", r"C:\InvoiceAutomation\logs\errors.csv")
)

# ── OCR 設定 ────────────────────────────────────────────────────────────────
OCR_CONFIDENCE_THRESHOLD: float = float(os.getenv("OCR_CONFIDENCE_THRESHOLD", "0.85"))

# ── 支援的檔案副檔名 ────────────────────────────────────────────────────────
SUPPORTED_EXTENSIONS: tuple[str, ...] = (".jpg", ".jpeg", ".png", ".pdf")
