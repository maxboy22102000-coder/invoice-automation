"""
tests/test_ocr_mock.py - OCR parsing logic tests using mocks (no real Azure key needed)
"""
import sys
import io
import os

# Force UTF-8 output (Windows cp950 fix)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
else:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).parent.parent))
from ocr.azure_ocr import _parse_result, InvoiceData


def _make_mock_field(content: str, confidence: float, value_key: str = "valueString"):
    return {"content": content, value_key: content, "confidence": confidence}


def test_parse_result_all_fields():
    mock_doc = MagicMock()
    mock_doc.fields = {
        "InvoiceDate": {**_make_mock_field("2024-03-15", 0.98, "valueDate"), "valueDate": "2024-03-15"},
        "InvoiceId": _make_mock_field("AB-20240315-001", 0.95),
        "VendorTaxId": _make_mock_field("12345678", 0.99),
        "InvoiceTotal": {
            "content": "10500",
            "valueCurrency": {"amount": 10500},
            "confidence": 0.97,
        },
    }
    mock_result = MagicMock()
    mock_result.documents = [mock_doc]

    data = _parse_result(mock_result, source_file="test.jpg")

    assert data.invoice_date == "2024-03-15"
    assert data.invoice_number == "AB-20240315-001"
    assert data.seller_tax_id == "12345678"
    assert data.total_amount == "10500"
    assert 0.97 <= data.ocr_confidence <= 0.99
    print(f"[PASS] test_parse_result_all_fields | confidence={data.ocr_confidence}")


def test_parse_result_no_documents():
    mock_result = MagicMock()
    mock_result.documents = []
    data = _parse_result(mock_result, source_file="blank.jpg")
    assert data.invoice_number == ""
    assert data.ocr_confidence == 0.0
    print("[PASS] test_parse_result_no_documents")


def test_parse_result_missing_fields():
    mock_doc = MagicMock()
    mock_doc.fields = {
        "InvoiceId": _make_mock_field("MISSING-TEST", 0.60),
    }
    mock_result = MagicMock()
    mock_result.documents = [mock_doc]

    data = _parse_result(mock_result, source_file="partial.jpg")
    assert data.invoice_number == "MISSING-TEST"
    assert data.invoice_date == ""
    assert data.ocr_confidence == 0.60
    print(f"[PASS] test_parse_result_missing_fields | confidence={data.ocr_confidence}")


if __name__ == "__main__":
    test_parse_result_all_fields()
    test_parse_result_no_documents()
    test_parse_result_missing_fields()
    print("\nAll OCR mock tests passed!")
