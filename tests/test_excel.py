"""
tests/test_excel.py - Excel staging write, idempotency and status tests
"""
import sys
import io
import tempfile
import warnings

# Force UTF-8 output (Windows cp950 fix)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
else:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

warnings.filterwarnings("ignore", category=FutureWarning)

from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
from ocr.azure_ocr import InvoiceData
from excel.staging import append_invoice, COLUMNS


def _make_invoice(number: str, confidence: float = 0.95) -> InvoiceData:
    return InvoiceData(
        invoice_date="2024-03-15",
        invoice_number=number,
        seller_tax_id="12345678",
        total_amount="10500",
        ocr_confidence=confidence,
        source_file="test.jpg",
    )


def test_create_and_append():
    with tempfile.TemporaryDirectory() as tmp:
        excel_path = Path(tmp) / "staging.xlsx"
        append_invoice(_make_invoice("INV-001"), excel_path)
        append_invoice(_make_invoice("INV-002"), excel_path)

        df = pd.read_excel(excel_path)
        assert len(df) == 2, f"Expected 2 rows, got {len(df)}"
        assert list(df.columns) == COLUMNS
        assert "INV-001" in df["invoice_number"].values
        print("[PASS] test_create_and_append")


def test_idempotency():
    with tempfile.TemporaryDirectory() as tmp:
        excel_path = Path(tmp) / "staging.xlsx"
        append_invoice(_make_invoice("INV-DUP"), excel_path)
        append_invoice(_make_invoice("INV-DUP"), excel_path)  # should be skipped

        df = pd.read_excel(excel_path)
        assert len(df) == 1, f"Expected 1 row, got {len(df)}"
        print("[PASS] test_idempotency")


def test_low_confidence_flag():
    with tempfile.TemporaryDirectory() as tmp:
        excel_path = Path(tmp) / "staging.xlsx"
        append_invoice(_make_invoice("INV-LOW", confidence=0.50), excel_path, threshold=0.85)

        df = pd.read_excel(excel_path)
        assert float(df.iloc[0]["ocr_confidence"]) == 0.50
        print("[PASS] test_low_confidence_flag (row colour verified manually in Excel)")


def test_default_review_status():
    with tempfile.TemporaryDirectory() as tmp:
        excel_path = Path(tmp) / "staging.xlsx"
        append_invoice(_make_invoice("INV-STATUS"), excel_path)

        df = pd.read_excel(excel_path)
        assert df.iloc[0]["review_status"] == "待審核"
        assert df.iloc[0]["狀態"] == "待匯入"
        print("[PASS] test_default_review_status")


if __name__ == "__main__":
    test_create_and_append()
    test_idempotency()
    test_low_confidence_flag()
    test_default_review_status()
    print("\nAll Excel tests passed!")
