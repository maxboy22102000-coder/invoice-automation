"""
watcher/folder_watcher.py — 使用 watchdog 監聽掃描資料夾，
新增檔案時觸發 OCR + Excel 寫入流程
"""
from __future__ import annotations

import logging
import time
from pathlib import Path

from watchdog.events import FileCreatedEvent, FileSystemEventHandler
from watchdog.observers import Observer

logger = logging.getLogger(__name__)


class InvoiceHandler(FileSystemEventHandler):
    """
    當掃描資料夾出現新檔案時觸發 OCR 處理。
    callback 簽名: (file_path: Path) -> None
    """

    def __init__(self, callback, supported_extensions: tuple[str, ...]):
        super().__init__()
        self._callback = callback
        self._extensions = supported_extensions

    def on_created(self, event: FileCreatedEvent) -> None:
        if event.is_directory:
            return

        file_path = Path(event.src_path)
        if file_path.suffix.lower() not in self._extensions:
            logger.debug(f"忽略不支援的檔案: {file_path.name}")
            return

        # 等待檔案寫入完成（避免掃描器仍在寫檔時觸發）
        _wait_for_file_stable(file_path)

        logger.info(f"偵測到新檔案: {file_path.name}")
        try:
            self._callback(file_path)
        except Exception as e:
            logger.error(f"處理失敗 [{file_path.name}]: {e}", exc_info=True)


def start_watching(
    watch_folder: Path,
    callback,
    supported_extensions: tuple[str, ...],
) -> None:
    """
    阻塞式啟動資料夾監聽（按 Ctrl+C 停止）。

    Args:
        watch_folder:        要監聽的資料夾路徑
        callback:            每個新檔案的處理函式
        supported_extensions: 允許觸發的副檔名 tuple
    """
    watch_folder.mkdir(parents=True, exist_ok=True)

    handler = InvoiceHandler(callback, supported_extensions)
    observer = Observer()
    observer.schedule(handler, str(watch_folder), recursive=False)
    observer.start()

    logger.info(f"✅ 開始監聽資料夾: {watch_folder}")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("收到停止訊號，關閉監聽器...")
        observer.stop()
    observer.join()
    logger.info("監聽器已停止。")


def _wait_for_file_stable(file_path: Path, interval: float = 1.0, max_wait: float = 30.0) -> None:
    """
    輪詢檔案大小，直到兩次讀取大小相同（代表寫入完成）。
    最多等待 max_wait 秒。
    """
    elapsed = 0.0
    prev_size = -1
    while elapsed < max_wait:
        current_size = file_path.stat().st_size if file_path.exists() else -1
        if current_size == prev_size and current_size >= 0:
            return
        prev_size = current_size
        time.sleep(interval)
        elapsed += interval
    logger.warning(f"等待檔案穩定逾時: {file_path.name}")
