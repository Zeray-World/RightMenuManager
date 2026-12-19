# -*- coding: utf-8 -*-
"""右键管家启动入口：先调用 check.py 完成全部环境自检，再启动 GUI。"""

from __future__ import annotations

import ctypes
import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import check


def _show_fatal_message(title: str, text: str) -> None:
    try:
        ctypes.windll.user32.MessageBoxW(None, text, title, 0x10)
    except Exception:
        pass


def main() -> int:
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:
        pass

    print("=" * 48)
    print(" 右键管家 · 启动自检")
    print("=" * 48)
    report = check.run_all_checks()
    check.print_report(report)

    if not report.can_start:
        lines = []
        for item in report.failures:
            suffix = f"（建议：{item.hint}）" if item.hint else ""
            lines.append(f"· {item.name}：{item.detail}{suffix}")
        detail = "\n".join(lines)
        print("\n自检未通过，启动已中止：")
        print(detail)
        _show_fatal_message("右键管家 · 无法启动", f"启动前检查未通过：\n\n{detail}")
        return 1

    print("\n自检全部通过，正在启动界面...")
    try:
        from gui import run_app
    except Exception as exc:
        print(f"界面模块加载失败：{exc}")
        _show_fatal_message("右键管家 · 启动失败", f"界面模块加载失败：\n{exc}")
        return 1

    return int(run_app(admin=report.admin, report=report) or 0)


if __name__ == "__main__":
    sys.exit(main())
