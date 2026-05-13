"""
ocr/image_preprocessor.py — OpenCV 影像前處理：去歪斜、增強對比
適用於掃描品質較差的影像，可提升 OCR 準確率
"""
from __future__ import annotations

import logging
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)


def preprocess(file_path: Path, output_dir: Path | None = None) -> Path:
    """
    對影像進行前處理並儲存。若為 PDF 則跳過（Azure 原生支援 PDF）。

    Returns:
        處理後的影像路徑（若為 PDF 則回傳原始路徑不做任何處理）
    """
    if file_path.suffix.lower() == ".pdf":
        return file_path

    img = cv2.imread(str(file_path))
    if img is None:
        logger.warning(f"無法讀取影像: {file_path}")
        return file_path

    img = _deskew(img)
    img = _enhance_contrast(img)

    # 輸出到指定目錄，預設同目錄加上 _processed 後綴
    if output_dir is None:
        output_dir = file_path.parent / "_processed"
    output_dir.mkdir(parents=True, exist_ok=True)

    out_path = output_dir / file_path.name
    cv2.imwrite(str(out_path), img)
    logger.info(f"前處理完成: {out_path}")
    return out_path


def _deskew(img: np.ndarray) -> np.ndarray:
    """偵測並修正影像歪斜角度（±45 度範圍內）"""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.bitwise_not(gray)
    thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]

    coords = np.column_stack(np.where(thresh > 0))
    if len(coords) < 5:
        return img

    angle = cv2.minAreaRect(coords)[-1]
    # minAreaRect 回傳角度在 [-90, 0)，需轉換
    if angle < -45:
        angle = 90 + angle

    (h, w) = img.shape[:2]
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

    logger.debug(f"歪斜校正角度: {angle:.2f}°")
    return rotated


def _enhance_contrast(img: np.ndarray) -> np.ndarray:
    """使用 CLAHE（自適應直方圖均衡化）提升對比度"""
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l_ch, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l_ch = clahe.apply(l_ch)
    enhanced = cv2.merge([l_ch, a, b])
    return cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)
