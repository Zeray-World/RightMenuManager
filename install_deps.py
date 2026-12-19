# -*- coding: utf-8 -*-
"""一键安装项目依赖：自动检测并安装 PySide6。"""

from __future__ import annotations

import importlib
import importlib.util
import subprocess
import sys

REQUIRED_MODULES = [("PySide6", "PySide6")]


def has_module(name: str) -> bool:
    importlib.invalidate_caches()
    return importlib.util.find_spec(name) is not None


def run_pip(args: list[str]) -> int:
    cmd = [sys.executable, "-m", "pip", *args]
    print(">", " ".join(cmd))
    try:
        return subprocess.call(cmd)
    except Exception as exc:
        print(f"无法启动 pip：{exc}")
        return 1


def main() -> int:
    missing = [module for module, _pkg in REQUIRED_MODULES if not has_module(module)]
    if not missing:
        print("依赖已安装：PySide6 可用，无需重复安装。")
        return 0

    print("检测到缺少依赖：" + "、".join(missing))
    print("正在安装 PySide6，请保持网络连接并稍候……")
    code = run_pip(["install", "--upgrade", "PySide6"])
    if code != 0:
        print("官方源安装失败，自动切换到清华镜像重试……")
        code = run_pip(
            [
                "install",
                "--upgrade",
                "PySide6",
                "-i",
                "https://pypi.tuna.tsinghua.edu.cn/simple",
            ]
        )
    if code == 0 and has_module("PySide6"):
        print("依赖安装完成，可以双击 启动.bat 或运行 python start.py 了。")
        return 0

    print("依赖安装失败：请检查网络连接，或手动执行以下命令：")
    print(f"  \"{sys.executable}\" -m pip install PySide6")
    return 1


if __name__ == "__main__":
    exit_code = main()
    if sys.stdin is not None and sys.stdin.isatty():
        try:
            input("按 Enter 键退出……")
        except EOFError:
            pass
    raise SystemExit(exit_code)
