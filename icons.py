# -*- coding: utf-8 -*-
"""系统图标提取：从 exe/dll/资源号/新式包 Logo 取真实图标并缓存。"""

from __future__ import annotations

import ctypes
import os
import re
import shutil
from ctypes import wintypes
from pathlib import Path

from PySide6.QtCore import QFileInfo, QSize, Qt
from PySide6.QtGui import QIcon, QImage, QPixmap
from PySide6.QtWidgets import QFileIconProvider

_CACHE: dict[tuple[str, int], QPixmap | None] = {}
_PROVIDER: QFileIconProvider | None = None

_shell32 = None
_user32 = None
if os.name == "nt":
    _shell32 = ctypes.windll.shell32
    _shell32.ExtractIconExW.argtypes = [
        wintypes.LPCWSTR,
        ctypes.c_int,
        ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(ctypes.c_void_p),
        wintypes.UINT,
    ]
    _shell32.ExtractIconExW.restype = wintypes.UINT
    _user32 = ctypes.windll.user32
    _user32.DestroyIcon.argtypes = [ctypes.c_void_p]


def _get_provider() -> QFileIconProvider:
    global _PROVIDER
    if _PROVIDER is None:
        _PROVIDER = QFileIconProvider()
    return _PROVIDER


def _parse_spec(spec: str) -> tuple[str, int]:
    text = (spec or "").strip().strip('"')
    if not text:
        return "", 0
    text = os.path.expandvars(text)
    index = 0
    match = re.match(r"^(.*?),\s*(-?\d+)\s*$", text)
    if match:
        text = match.group(1).strip().strip('"')
        index = int(match.group(2))
    if os.path.exists(text):
        return text, index
    if "." not in os.path.basename(text):
        for ext in (".exe", ".dll", ".ico"):
            candidate = text + ext
            found = shutil.which(candidate)
            if found:
                return found, index
            sys32 = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / candidate
            if sys32.exists():
                return str(sys32), index
    found = shutil.which(text)
    if found:
        return found, index
    sys32 = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / text
    if sys32.exists():
        return str(sys32), index
    return text, index


def _extract_hicon(path: str, index: int) -> QImage | None:
    if _shell32 is None or _user32 is None or not path:
        return None
    large = ctypes.c_void_p()
    small = ctypes.c_void_p()
    try:
        count = _shell32.ExtractIconExW(
            path, int(index), ctypes.byref(large), ctypes.byref(small), 1
        )
    except Exception:
        return None
    image: QImage | None = None
    try:
        if count and large.value:
            img = QImage.fromHICON(large.value)
            if not img.isNull():
                image = img
    except Exception:
        image = None
    finally:
        if large.value:
            _user32.DestroyIcon(large)
        if small.value:
            _user32.DestroyIcon(small)
    return image


def _load_impl(spec: str, size: int) -> QPixmap | None:
    path, index = _parse_spec(spec)
    if not path:
        return None
    suffix = Path(path).suffix.lower()
    if suffix in (".png", ".jpg", ".jpeg", ".bmp", ".ico") and os.path.exists(path):
        if suffix == ".ico":
            pix = QIcon(path).pixmap(QSize(size, size))
        else:
            raw = QPixmap(path)
            pix = None
            if not raw.isNull():
                pix = raw.scaled(
                    size,
                    size,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
        if pix is not None and not pix.isNull():
            return pix
    image = _extract_hicon(path, index)
    if image is None and index != 0:
        image = _extract_hicon(path, 0)
    if image is None and suffix == ".dll":
        parent = Path(path).parent
        candidate = parent / f"{parent.name}.exe"
        if candidate.exists():
            image = _extract_hicon(str(candidate), 0)
        if image is None:
            exes = sorted(parent.glob("*.exe"))
            if len(exes) == 1:
                image = _extract_hicon(str(exes[0]), 0)
    if image is not None:
        pix = QPixmap.fromImage(image)
        if not pix.isNull():
            return pix.scaled(
                size,
                size,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
    # 最后兜底：系统通用文件图标（exe/dll 等）
    try:
        if os.path.exists(path):
            icon = _get_provider().icon(QFileInfo(path))
            pix = icon.pixmap(QSize(size, size))
            if not pix.isNull():
                return pix
    except Exception:
        pass
    return None


def load_icon(spec: str, size: int = 34) -> QPixmap | None:
    """根据 core 提供的图标描述取真实系统图标，失败返回 None。"""
    key = (str(spec or ""), int(size))
    if key in _CACHE:
        return _CACHE[key]
    pixmap: QPixmap | None = None
    if spec:
        try:
            pixmap = _load_impl(str(spec), int(size))
        except Exception:
            pixmap = None
    _CACHE[key] = pixmap
    return pixmap
