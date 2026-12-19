# -*- coding: utf-8 -*-
"""启动前环境自检：由 start.py 调用，检查依赖与运行状态。"""

from __future__ import annotations

import ctypes
import importlib
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
BACKUP_DIR = APP_DIR / "backups"
CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


@dataclass
class CheckItem:
    name: str
    ok: bool
    detail: str
    fatal: bool = True
    hint: str = ""


@dataclass
class CheckReport:
    items: list[CheckItem] = field(default_factory=list)

    @property
    def can_start(self) -> bool:
        return all(item.ok or not item.fatal for item in self.items)

    @property
    def admin(self) -> bool:
        return is_admin()

    @property
    def failures(self) -> list[CheckItem]:
        return [item for item in self.items if not item.ok]


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def _windows_display_name(build: int) -> str:
    return "Windows 11" if build >= 22000 else "Windows 10"


def _check_os() -> CheckItem:
    if os.name != "nt":
        return CheckItem(
            "操作系统",
            False,
            f"仅支持 Windows，当前为 {os.name}",
            True,
            "请在 Windows 10 / Windows 11 上运行",
        )
    try:
        ver = sys.getwindowsversion()
        if ver.major < 10:
            return CheckItem(
                "操作系统",
                False,
                f"Windows {ver.major}.{ver.minor} 版本过旧",
                True,
                "需要 Windows 10 或 Windows 11",
            )
        return CheckItem(
            "操作系统",
            True,
            f"{_windows_display_name(ver.build)} (build {ver.build})",
        )
    except Exception as exc:
        return CheckItem("操作系统", False, f"无法获取版本：{exc}", True)


def _check_python() -> CheckItem:
    version = sys.version_info
    if version < (3, 9):
        return CheckItem(
            "Python 版本",
            False,
            f"当前 {version.major}.{version.minor}，需要 3.9 及以上",
            True,
            "请安装 Python 3.9+",
        )
    return CheckItem("Python 版本", True, f"Python {version.major}.{version.minor}.{version.micro}")


def _check_modules() -> list[CheckItem]:
    items: list[CheckItem] = []
    stdlib = [
        "winreg",
        "ctypes",
        "subprocess",
        "json",
        "xml.etree.ElementTree",
        "dataclasses",
        "hashlib",
    ]
    missing: list[str] = []
    for mod in stdlib:
        try:
            importlib.import_module(mod)
        except Exception:
            missing.append(mod)
    if missing:
        items.append(
            CheckItem("标准库", False, f"缺少：{', '.join(missing)}", True, "请使用完整版 Python 安装包")
        )
    else:
        items.append(CheckItem("标准库", True, "全部可用"))
    try:
        import PySide6  # noqa: F401
        from PySide6 import QtCore, QtGui, QtWidgets  # noqa: F401

        version = getattr(PySide6, "__version__", "")
        items.append(CheckItem("PySide6", True, f"已安装 {version}".strip()))
    except Exception as exc:
        items.append(
            CheckItem(
                "PySide6",
                False,
                f"未安装或无法导入（{exc}）",
                True,
                "请运行：python install_deps.py（或执行 pip install PySide6）",
            )
        )
    return items


def _check_reg_tool() -> CheckItem:
    reg_path = shutil.which("reg") or shutil.which("reg.exe")
    if reg_path:
        return CheckItem("reg.exe 备份工具", True, reg_path)
    return CheckItem(
        "reg.exe 备份工具",
        False,
        "未找到系统自带 reg.exe",
        True,
        "reg.exe 用于官方快照备份，请检查 PATH 与系统文件",
    )


def _check_backup_dir() -> CheckItem:
    try:
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        probe = BACKUP_DIR / f".write_test_{os.getpid()}.tmp"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        return CheckItem("备份目录", True, str(BACKUP_DIR))
    except Exception as exc:
        return CheckItem(
            "备份目录",
            False,
            f"无法写入：{exc}",
            True,
            "请检查程序目录权限，或把程序放到可写目录",
        )


def _check_registry_access() -> CheckItem:
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SOFTWARE\Classes",
            0,
            winreg.KEY_READ | winreg.KEY_WOW64_64KEY,
        ):
            pass
        blocked_key = r"Software\Microsoft\Windows\CurrentVersion\Shell Extensions\Blocked"
        try:
            winreg.OpenKey(winreg.HKEY_CURRENT_USER, blocked_key, 0, winreg.KEY_READ)
        except FileNotFoundError:
            pass
        mode = "管理员权限" if is_admin() else "普通权限（HKLM 修改需管理员）"
        return CheckItem("注册表访问", True, f"可读取系统注册表；当前{mode}", False)
    except Exception as exc:
        return CheckItem("注册表访问", False, f"读取失败：{exc}", True)


def _check_admin() -> CheckItem:
    if is_admin():
        return CheckItem("运行权限", True, "管理员权限，可修改系统级(HKLM)菜单项")
    return CheckItem(
        "运行权限",
        True,
        "普通权限：可浏览，用户级(HKCU)项可修改，系统级(HKLM)项需管理员",
        False,
        "可在程序内点击「以管理员身份重启」",
    )


def _check_explorer() -> CheckItem:
    try:
        proc = subprocess.run(
            ["tasklist", "/fi", "imagename eq explorer.exe", "/nh"],
            capture_output=True,
            timeout=8,
            creationflags=CREATE_NO_WINDOW,
        )
        text = (proc.stdout or b"").decode("mbcs", errors="ignore").lower()
        if "explorer.exe" in text:
            return CheckItem("资源管理器", True, "运行中", False)
        return CheckItem(
            "资源管理器",
            False,
            "未检测到 explorer.exe",
            False,
            "菜单刷新与生效可能需要资源管理器在运行",
        )
    except Exception as exc:
        return CheckItem("资源管理器", False, f"检测失败：{exc}", False)


def run_all_checks() -> CheckReport:
    items: list[CheckItem] = [
        _check_os(),
        _check_python(),
        *_check_modules(),
        _check_reg_tool(),
        _check_backup_dir(),
        _check_registry_access(),
        _check_admin(),
        _check_explorer(),
    ]
    return CheckReport(items=items)


def print_report(report: CheckReport) -> None:
    for item in report.items:
        if item.ok:
            tag = "通过"
        elif item.fatal:
            tag = "失败"
        else:
            tag = "警告"
        line = f"[{tag}] {item.name}：{item.detail}"
        if not item.ok and item.hint:
            line += f"（建议：{item.hint}）"
        print(line)


if __name__ == "__main__":
    rep = run_all_checks()
    print_report(rep)
    sys.exit(0 if rep.can_start else 1)
