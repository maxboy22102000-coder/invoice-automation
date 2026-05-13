# PAD Flow Design — 宋白發票系統自動輸入流程

## 前置條件
- Excel 暫存檔路徑：`C:\InvoiceAutomation\data\invoice_staging.xlsx`
- 宋白發票系統已安裝並可正常啟動
- PAD 安裝於同一台 Windows 電腦

---

## 主流程 (Main Flow)

```
1. [Excel] 啟動 Excel → 開啟 invoice_staging.xlsx
2. [Excel] 讀取工作表「發票暫存」→ 變數 %InvoiceList%
3. [迴圈] FOR EACH %CurrentRow% IN %InvoiceList%
   │
   ├─ IF %CurrentRow['review_status']% != "已確認" OR %CurrentRow['狀態']% != "待匯入"
   │     THEN → NEXT（跳過）
   │
   ├─ CALL SubFlow_EnterInvoice(%CurrentRow%)
   │
   ├─ [Excel] 設定該列 "狀態" = "已匯入"
   ├─ [Excel] 設定該列 "匯入時間" = %CurrentDateTime%
   │
   └─ ON ERROR
         → [截圖] 儲存至 C:\RPA_Logs\errors\%CurrentRow['invoice_number']%_%CurrentDateTime%.png
         → [Excel] 設定該列 "狀態" = "匯入失敗"
         → NEXT（繼續下一筆，不中止）

4. [Excel] 儲存並關閉 invoice_staging.xlsx
5. [顯示訊息] "匯入作業完成"
```

---

## 子流程：SubFlow_EnterInvoice

```
INPUT: %Row% (一列 Excel 資料)

Step 1 — 聚焦宋白系統視窗
  動作: [視窗] 聚焦視窗 → 視窗標題 包含 "宋白發票系統"
  安全: [等待] 等待視窗出現 → Timeout 15 秒
  策略: UI Automation（確保視窗存在再操作）

Step 2 — 開啟新增發票頁面
  動作: [傳送按鍵] Send Keys → {Alt}N
  說明: 快捷鍵 Alt+N = 新增，最穩定的觸發方式
  等待: [延遲] 0.5 秒（讓頁面完全載入）

Step 3 — 填入發票日期
  動作: [UI 元素] 設定文字欄位 → 定位「發票日期」輸入框
  值:   %Row['invoice_date']%
  格式: 預先在 Python 端確保格式為 YYYY/MM/DD
  策略: UI Automation（避免日期欄位 Tab 順序不固定）

Step 4 — 填入發票號碼
  動作: [傳送按鍵] {Tab} → 直接輸入 %Row['invoice_number']%
  策略: Send Keys（Tab 切換，欄位順序固定時最快）

Step 5 — 填入賣方統一編號
  動作: [傳送按鍵] {Tab} → 直接輸入 %Row['seller_tax_id']%

Step 6 — 填入含稅總金額
  動作: [傳送按鍵] {Tab} → 直接輸入 %Row['total_amount']%

Step 7 — 儲存
  動作: [UI 元素] 點擊「儲存」按鈕（明確定位，避免誤操作）
  等待: [等待 UI 元素出現] → 確認「儲存成功」訊息或狀態列更新
  Timeout: 10 秒

Step 8 — 處理確認對話框（若有）
  IF 視窗標題 包含 "確認" OR "提示"
    THEN → [UI 元素] 點擊「確定」按鈕
```

---

## UI Automation vs Send Keys 決策規則

| 操作類型 | 使用策略 | 原因 |
|---|---|---|
| 視窗聚焦 / 等待 | UI Automation | 需明確確認視窗存在 |
| 快捷鍵觸發功能 | Send Keys | 最接近真人，最穩定 |
| 文字欄位輸入 | Send Keys + Tab | 速度快，Tab 順序固定 |
| 第一個輸入欄位 | UI Automation | 確保焦點正確 |
| 點擊儲存/確認按鈕 | UI Automation | 關鍵操作需精確定位 |
| 下拉選單 | UI Automation | Send Keys {Down} 不穩定 |

---

## 錯誤處理設計

```
全域 ON ERROR 處理:
1. 截圖存至 C:\RPA_Logs\errors\{timestamp}_{invoice_number}.png
2. 寫入錯誤日誌 C:\RPA_Logs\error_log.csv (時間, 發票號碼, 錯誤訊息)
3. [傳送按鍵] {Escape} → 安全退出未完成的輸入框
4. 更新 Excel 狀態 → "匯入失敗"
5. CONTINUE 下一筆（不中止整個流程）

逾時設定（所有「等待」動作統一）:
→ Wait for Window: 15 秒
→ Wait for UI Element: 10 秒
→ 超時視為錯誤，進入錯誤處理
```

---

## PAD 實施步驟（開發順序）

1. **錄製 UI 元素**：在測試環境開啟宋白系統，用 PAD 的「UI 元素錄製器」逐一捕捉各輸入欄位和按鈕
2. **建立子流程**：先開發 `SubFlow_EnterInvoice`，用一筆測試資料反覆驗證
3. **建立主流程**：串接 Excel 讀取 + 迴圈 + 子流程呼叫
4. **加入錯誤處理**：在每個輸入步驟包裹 `ON BLOCK ERROR`
5. **壓力測試**：連續執行 10 筆，觀察穩定性

---

## 注意事項

- **螢幕解析度**：PAD 必須在與錄製時相同的解析度下執行，否則 UI 元素座標可能偏移
- **系統語言**：確保 Windows 顯示語言與宋白系統預設語言一致
- **不使用座標點擊**：優先使用 UI 元素名稱定位，而非螢幕絕對座標（更穩定）
- **執行前關閉其他視窗**：避免其他視窗遮蓋宋白系統，造成 UI 元素定位失敗
