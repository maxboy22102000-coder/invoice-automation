# Invoice Automation System

## 專案結構
```
invoice-automation/
├── config.py                  # 環境設定（讀取 .env）
├── main.py                    # 主程式進入點
├── requirements.txt           # Python 套件清單
├── .env.template              # 環境變數範本（複製為 .env 並填入）
├── ocr/
│   ├── azure_ocr.py           # Azure Document Intelligence OCR
│   └── image_preprocessor.py # OpenCV 影像前處理
├── excel/
│   └── staging.py             # Excel 暫存檔管理
├── watcher/
│   └── folder_watcher.py      # watchdog 資料夾監聽
├── pad/
│   └── flow_design.md         # Power Automate Desktop 流程設計
├── tests/
│   ├── test_ocr_mock.py        # OCR 解析邏輯測試（不需 Azure 金鑰）
│   └── test_excel.py           # Excel 寫入與去重測試
├── data/                      # Excel 暫存檔輸出目錄
└── logs/                      # 日誌檔輸出目錄
```

## 環境建置

```bash
# 1. 複製環境變數範本
copy .env.template .env
# 然後編輯 .env 填入 Azure API 金鑰 與資料夾路徑

# 2. 建立虛擬環境（建議）
python -m venv .venv
.venv\Scripts\activate

# 3. 安裝套件
pip install -r requirements.txt
```

## 快速執行

```bash
# 執行主程式（監聽 WATCH_FOLDER）
python main.py

# 執行測試（不需 Azure 金鑰）
python tests/test_ocr_mock.py
python tests/test_excel.py
```

## 完整流程說明

```
1. 掃描員將發票掃描圖儲存至 WATCH_FOLDER（C:\ScannedInvoices）
2. main.py 自動偵測新檔案 → OCR 擷取欄位 → 寫入 invoice_staging.xlsx
3. 審核人員開啟 Excel，確認標黃色的低信心欄位，改 review_status 為 "已確認"
4. 執行 Power Automate Desktop (PAD) 流程，讀取 Excel 自動輸入宋白系統
5. PAD 執行完成後，Excel 狀態欄自動更新為 "已匯入" 或 "匯入失敗"
```

## Excel Schema

| 欄位 | 說明 |
|---|---|
| invoice_date | 發票日期 (YYYY-MM-DD) |
| invoice_number | 發票號碼 |
| seller_tax_id | 賣方統一編號 (8碼) |
| total_amount | 含稅總金額 |
| ocr_confidence | OCR 信心分數 (0~1)，< 0.85 標記黃色 |
| source_file | 原始掃描檔路徑（可點開比對） |
| reviewer | 審核人員姓名 |
| review_status | 待審核 / 已確認 / 有疑問 |
| 狀態 | 待匯入 / 已匯入 / 匯入失敗（Bot 寫入） |
| 匯入時間 | Bot 完成匯入的時間戳（Bot 寫入） |
| 備註 | 人工補充說明 |
