# -*- coding: utf-8 -*-
"""右键管家核心逻辑：扫描右键菜单项、官方命令备份、应用更改与恢复。"""

from __future__ import annotations

import base64
import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import winreg

APP_DIR = Path(__file__).resolve().parent
BACKUP_DIR = APP_DIR / "backups"
CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0

HIVE_ROOTS = {
    "HKCR": winreg.HKEY_CLASSES_ROOT,
    "HKLM": winreg.HKEY_LOCAL_MACHINE,
    "HKCU": winreg.HKEY_CURRENT_USER,
}
HKLM_CLASSES = r"SOFTWARE\Classes"
HKCU_CLASSES = r"Software\Classes"
BLOCKED_SUBKEYS = {
    "HKLM": r"SOFTWARE\Microsoft\Windows\CurrentVersion\Shell Extensions\Blocked",
    "HKCU": r"Software\Microsoft\Windows\CurrentVersion\Shell Extensions\Blocked",
}
PACKAGED_PKG_ROOT = r"SOFTWARE\Classes\PackagedCom\Package"
PACKAGED_INDEX_ROOT = r"SOFTWARE\Classes\PackagedCom\ClassIndex"
WINDOWS_APPS = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "WindowsApps"

MODE_META = {
    "blank": {
        "title": "空白处右键",
        "page_title": "空白处右键菜单",
        "subtitle": "管理桌面与文件夹空白处弹出的右键菜单项",
        "contexts": ["DesktopBackground", r"Directory\Background"],
    },
    "file": {
        "title": "文件右键",
        "page_title": "文件右键菜单",
        "subtitle": "管理文件与文件夹右击时弹出的菜单项",
        "contexts": ["*", "AllFilesystemObjects", "Directory"],
    },
}

SOURCE_ORDER = {"传统": 0, "新式": 1, "系统": 2}

# 系统核心菜单项保护名单：避免误删导致右键基础功能损坏
PROTECTED_VERB_NAMES = {
    "open", "opennew", "openas", "openwith", "print", "printto", "edit", "play", "enque",
    "windows.share", "windows.modernshare", "share", "troubleshoot",
    "pintohomefile", "updateencryptionsettingswork",
}
PROTECTED_DESKTOP_VERBS = {"display", "personalize", "editstickers"}
PROTECTED_SHELLEX_NAMES = {
    "open with", "open with encryptionmenu", "new", "desktopslideshow", "taskband pin", "start menu pin",
}
PROTECTED_CLSIDS = {
    "{09799AFB-AD67-11D1-ABCD-00C04FC30936}",
    "{A470F8CF-A1E8-4F65-8335-227475AA5C46}",
    "{D969A300-E7FF-11D0-A93B-00A0C90F2719}",
    "{0BF754AA-C967-445C-AB3D-D8FDA9BAE7EF}",
    "{90AA3A4E-1CBA-4233-B8BB-535773D48449}",
    "{A2A9545D-A0C2-42B4-9708-A0B2BADD77C8}",
}

PACKAGE_TITLE_HINTS = [
    ("qqextension", "QQ 右键扩展"),
    ("bandizipshellext", "Bandizip 菜单"),
    ("pdfmenuex", "搜狗输入法 PDF 菜单"),
    ("kzipsogoucompress", "搜狗压缩菜单"),
]

CONTEXT_LABELS = {
    "DesktopBackground": "桌面空白",
    r"Directory\Background": "文件夹空白",
    "*": "所有文件",
    "AllFilesystemObjects": "文件对象",
    "Directory": "文件夹",
}

_CLSID_CACHE: dict[str, dict[str, Any]] = {}
_ACCEL_RE = re.compile(r"\(&[A-Za-z0-9]\)")


@dataclass
class MenuItem:
    id: str
    mode: str
    title: str
    kind: str  # verb | shellex | packaged
    source: str  # 传统 | 新式 | 系统
    subtitle: str = ""
    protected: bool = False
    clsid: str = ""
    clsids: list[str] = field(default_factory=list)
    packages: list[str] = field(default_factory=list)
    package_display: str = ""
    locations: list[dict[str, Any]] = field(default_factory=list)
    command: str = ""
    icon_path: str = ""


@dataclass
class BackupInfo:
    id: str
    created_at: str
    item_count: int
    summary: list[str]
    size_bytes: int
    size_text: str
    restored_at: str = ""


@dataclass
class ApplyResult:
    backup_id: str = ""
    backup_dir: str = ""
    size_bytes: int = 0
    size_text: str = "0.0 KB"
    changed: list[dict[str, Any]] = field(default_factory=list)
    failed: list[dict[str, str]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class RestoreResult:
    backup_id: str
    success: bool = False
    restored_items: int = 0
    messages: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# 通用工具
# ---------------------------------------------------------------------------

def _decode_bytes(data: bytes) -> str:
    for enc in ("mbcs", "utf-8", "gbk"):
        try:
            return data.decode(enc)
        except Exception:
            continue
    return data.decode("utf-8", errors="replace")


def _shorten(text: Any, limit: int = 60) -> str:
    value = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(value) <= limit:
        return value
    return value[: max(1, limit - 1)] + "…"


def _friendly_hive(hive: str) -> str:
    return {"HKLM": "系统级(HKLM)", "HKCU": "用户级(HKCU)"}.get(hive, hive)


def clean_label(raw: Any) -> str:
    text = str(raw or "")
    text = _ACCEL_RE.sub("", text)
    return text.strip()


def canonical_clsid(raw: Any) -> str:
    text = str(raw or "").strip().upper()
    if not text:
        return ""
    match = re.search(
        r"([0-9A-F]{8}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{12})",
        text,
    )
    if match:
        return "{" + match.group(1) + "}"
    text = text.strip("{}").rstrip("-")
    return "{" + text + "}" if text else ""


def make_id(*parts: Any) -> str:
    raw = "|".join(str(p) for p in parts)
    return hashlib.sha1(raw.encode("utf-8", errors="ignore")).hexdigest()[:12]


def format_size(size_bytes: int) -> str:
    if size_bytes >= 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    return f"{size_bytes / 1024:.1f} KB"


def resolve_display_string(raw: Any) -> str:
    text = str(raw or "").strip()
    if not text:
        return ""
    if text.startswith("@"):
        expanded = os.path.expandvars(text)
        try:
            buf = ctypes.create_unicode_buffer(512)
            hr = ctypes.windll.shlwapi.SHLoadIndirectString(
                ctypes.c_wchar_p(expanded), buf, 512, None
            )
            if hr == 0 and buf.value.strip():
                return clean_label(buf.value)
        except Exception:
            pass
    return clean_label(text)


def _extract_exe_from_command(command: str) -> str:
    text = str(command or "").strip()
    if not text or text.startswith("{"):
        return ""
    if text.startswith('"'):
        end = text.find('"', 1)
        if end > 1:
            return text[1:end]
    token = text.split(" ", 1)[0].strip('"')
    if not token or token.startswith("%") or "\\" in token or "/" in token:
        return token if token and os.path.exists(os.path.expandvars(token)) else ""
    return token


def _normalize_icon_spec(raw: Any) -> str:
    text = str(raw or "").strip().strip('"')
    if not text:
        return ""
    text = os.path.expandvars(text)
    path_part = text
    index_part = ""
    match = re.match(r"^(.*?),\s*(-?\d+)\s*$", text)
    if match:
        path_part = match.group(1).strip().strip('"')
        index_part = match.group(2)
    path_part = path_part.strip()
    if not path_part:
        return ""
    if not os.path.exists(path_part):
        candidates = [path_part]
        if "." not in os.path.basename(path_part):
            candidates = [path_part + ".exe", path_part + ".dll", path_part + ".ico"]
        resolved = ""
        for cand in candidates:
            found = shutil.which(cand)
            if found:
                resolved = found
                break
            sys32 = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / cand
            if sys32.exists():
                resolved = str(sys32)
                break
        if resolved:
            path_part = resolved
    return f"{path_part},{index_part}" if index_part else path_part


def _dir_size(path: Path) -> int:
    total = 0
    try:
        for child in path.rglob("*"):
            if child.is_file():
                try:
                    total += child.stat().st_size
                except OSError:
                    pass
    except OSError:
        pass
    return total


def _encode_reg_value(value: Any) -> Any:
    if isinstance(value, bytes):
        return {"__b64__": base64.b64encode(value).decode("ascii")}
    if isinstance(value, (list, tuple)):
        return list(value)
    return value


def _decode_reg_value(value: Any) -> Any:
    if isinstance(value, dict) and "__b64__" in value:
        return base64.b64decode(value["__b64__"])
    if isinstance(value, list):
        return value
    return value


# ---------------------------------------------------------------------------
# 官方命令与注册表读写
# ---------------------------------------------------------------------------

def _run_reg(args: list[str], timeout: int = 30) -> tuple[bool, str]:
    try:
        proc = subprocess.run(
            ["reg"] + args,
            capture_output=True,
            timeout=timeout,
            creationflags=CREATE_NO_WINDOW,
        )
    except Exception as exc:
        return False, str(exc)
    text = _decode_bytes(proc.stdout or b"") + _decode_bytes(proc.stderr or b"")
    return proc.returncode == 0, text.strip()


def reg_export(hive: str, subkey: str, path: Path) -> tuple[bool, str]:
    return _run_reg(["export", f"{hive}\\{subkey}", str(path), "/y", "/reg:64"])


def reg_import(path: Path) -> tuple[bool, str]:
    return _run_reg(["import", str(path), "/reg:64"])


def reg_delete_key(hive: str, subkey: str) -> tuple[bool, str]:
    return _run_reg(["delete", f"{hive}\\{subkey}", "/f", "/reg:64"])


def _read_values_root(root: int, subkey: str) -> dict[str, Any]:
    out: dict[str, Any] = {}
    try:
        with winreg.OpenKey(root, subkey, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
            i = 0
            while True:
                try:
                    name, value, _typ = winreg.EnumValue(key, i)
                except OSError:
                    break
                out[name] = value
                i += 1
    except OSError:
        pass
    return out


def _read_typed_values(hive: str, subkey: str) -> dict[str, tuple[Any, int]]:
    out: dict[str, tuple[Any, int]] = {}
    try:
        with winreg.OpenKey(
            HIVE_ROOTS[hive], subkey, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY
        ) as key:
            i = 0
            while True:
                try:
                    name, value, typ = winreg.EnumValue(key, i)
                except OSError:
                    break
                out[name] = (value, typ)
                i += 1
    except OSError:
        pass
    return out


def _read_values(hive: str, subkey: str) -> dict[str, Any]:
    return _read_values_root(HIVE_ROOTS[hive], subkey)


def _enum_subkeys(hive: str, subkey: str, root: int | None = None) -> list[str]:
    out: list[str] = []
    target_root = root if root is not None else HIVE_ROOTS[hive]
    try:
        with winreg.OpenKey(target_root, subkey, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
            i = 0
            while True:
                try:
                    out.append(winreg.EnumKey(key, i))
                except OSError:
                    break
                i += 1
    except OSError:
        pass
    return out


def _key_exists(hive: str, subkey: str) -> bool:
    try:
        with winreg.OpenKey(HIVE_ROOTS[hive], subkey, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY):
            return True
    except OSError:
        return False


def refresh_shell() -> None:
    try:
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0x0000, None, None)
    except Exception:
        pass


def restart_explorer() -> tuple[bool, str]:
    try:
        subprocess.run(
            ["taskkill", "/f", "/im", "explorer.exe"],
            capture_output=True,
            timeout=15,
            creationflags=CREATE_NO_WINDOW,
        )
        time.sleep(0.8)
        proc = subprocess.run(
            ["tasklist", "/fi", "imagename eq explorer.exe", "/nh"],
            capture_output=True,
            timeout=10,
            creationflags=CREATE_NO_WINDOW,
        )
        text = _decode_bytes(proc.stdout or b"").lower()
        if "explorer.exe" not in text:
            subprocess.Popen(["explorer.exe"], creationflags=CREATE_NO_WINDOW)
        time.sleep(0.8)
        refresh_shell()
        return True, "资源管理器已重启"
    except Exception as exc:
        return False, f"重启失败：{exc}"


# ---------------------------------------------------------------------------
# 扫描：经典注册表项与 Win11 新式应用包
# ---------------------------------------------------------------------------

def get_blocked_clsids() -> set[str]:
    blocked: set[str] = set()
    for hive in ("HKLM", "HKCU"):
        for name in _read_typed_values(hive, BLOCKED_SUBKEYS[hive]):
            clsid = canonical_clsid(name)
            if clsid:
                blocked.add(clsid)
    return blocked


def _clsid_info(clsid: str) -> dict[str, Any]:
    if clsid in _CLSID_CACHE:
        return _CLSID_CACHE[clsid]
    info: dict[str, Any] = {"name": "", "dll": "", "protected": False}
    if clsid:
        base = "CLSID\\" + clsid
        name = str(_read_values("HKCR", base).get("", "") or "")
        dll = str(_read_values("HKCR", base + "\\InprocServer32").get("", "") or "")
        if not dll:
            dll = str(
                _read_values(
                    "HKLM",
                    r"SOFTWARE\Classes\WOW6432Node\CLSID" + "\\" + clsid + r"\InprocServer32",
                ).get("", "")
                or ""
            )
        if not name:
            name = str(
                _read_values("HKLM", r"SOFTWARE\Classes\WOW6432Node\CLSID" + "\\" + clsid).get("", "")
                or ""
            )
        info["name"] = clean_label(name)
        expanded = os.path.expandvars(dll) if dll else ""
        info["dll"] = expanded
        protected = clsid in PROTECTED_CLSIDS
        system_dir = os.environ.get("SystemRoot", r"C:\Windows").lower().rstrip("\\")
        dll_lower = expanded.lower()
        if dll_lower.startswith(system_dir + "\\"):
            if "\\system32\\driverstore\\" not in dll_lower:
                protected = True
        info["protected"] = protected
    _CLSID_CACHE[clsid] = info
    return info


def _pretty_context(context: str) -> str:
    return CONTEXT_LABELS.get(context, context)


def _scan_classic(mode: str, blocked: set[str]) -> list[MenuItem]:
    groups: dict[str, MenuItem] = {}
    contexts = MODE_META[mode]["contexts"]

    def add_group(group_key: str, item: MenuItem) -> None:
        existing = groups.get(group_key)
        if existing is None:
            groups[group_key] = item
            return
        for loc in item.locations:
            if loc not in existing.locations:
                existing.locations.append(loc)
        for c in item.clsids:
            if c not in existing.clsids:
                existing.clsids.append(c)
        if not existing.icon_path and item.icon_path:
            existing.icon_path = item.icon_path

    for context in contexts:
        for hive in ("HKLM", "HKCU"):
            base = HKLM_CLASSES if hive == "HKLM" else HKCU_CLASSES

            # 1) 命令型 verb
            shell_path = base + "\\" + context + "\\shell"
            for verb in _enum_subkeys(hive, shell_path):
                full = shell_path + "\\" + verb
                quick = _read_values(hive, full)
                if "LegacyDisable" in quick or "ProgrammaticAccessOnly" in quick:
                    continue
                # 被速度 ID 隐藏的同名备用动词（如旧版 cmd 项）不在正常菜单中显示
                if "HideBasedOnVelocityId" in quick:
                    continue
                title = (
                    resolve_display_string(quick.get("MUIVerb"))
                    or resolve_display_string(quick.get(""))
                    or clean_label(verb)
                )
                cmd_vals = _read_values(hive, full + "\\command")
                command = (
                    resolve_display_string(cmd_vals.get(""))
                    or str(quick.get("ExplorerCommandHandler", "") or "")
                    or str(cmd_vals.get("DelegateExecute", "") or "")
                )
                ehandler = str(quick.get("ExplorerCommandHandler", "") or "")
                handler_clsid = canonical_clsid(ehandler) if ehandler else ""
                protected = verb.lower() in PROTECTED_VERB_NAMES
                if context.lower() == "desktopbackground" and verb.lower() in PROTECTED_DESKTOP_VERBS:
                    protected = True
                if handler_clsid and _clsid_info(handler_clsid)["protected"]:
                    protected = True
                icon_raw = str(quick.get("Icon", "") or "").strip()
                if not icon_raw:
                    raw_cmd = str(cmd_vals.get("", "") or "").strip()
                    if raw_cmd.startswith("@"):
                        raw_cmd = resolve_display_string(raw_cmd)
                    icon_raw = _extract_exe_from_command(raw_cmd)
                if not icon_raw and handler_clsid:
                    icon_raw = _clsid_info(handler_clsid)["dll"]
                icon_path = _normalize_icon_spec(icon_raw)
                group_key = "|".join([mode, "verb", title, "1" if protected else "0"])
                loc = {"hive": hive, "subkey": full, "context": context}
                item = MenuItem(
                    id=make_id(group_key),
                    mode=mode,
                    title=title,
                    kind="verb",
                    source="系统" if protected else "传统",
                    protected=protected,
                    clsid=handler_clsid,
                    command=command,
                    icon_path=icon_path,
                    locations=[loc],
                )
                add_group(group_key, item)

            # 2) Shell 扩展处理器
            shellex_path = base + "\\" + context + "\\shellex\\ContextMenuHandlers"
            for hname in _enum_subkeys(hive, shellex_path):
                full = shellex_path + "\\" + hname
                vals = _read_values(hive, full)
                default_val = str(vals.get("", "") or "").strip()
                clsid = ""
                display_hint = ""
                clsid_pattern = r"^\{?[0-9A-Fa-f-]{30,40}\}?-?$"
                if re.match(clsid_pattern, default_val):
                    clsid = canonical_clsid(default_val)
                elif re.match(clsid_pattern, hname.strip()):
                    clsid = canonical_clsid(hname)
                    display_hint = clean_label(default_val)
                if not clsid or clsid in blocked:
                    continue
                cinfo = _clsid_info(clsid)
                raw_name = cinfo["name"] or display_hint or clean_label(hname) or clsid
                protected = (
                    bool(cinfo["protected"])
                    or clean_label(hname).lower() in PROTECTED_SHELLEX_NAMES
                    or raw_name.lower() in PROTECTED_SHELLEX_NAMES
                    or clsid in PROTECTED_CLSIDS
                )
                group_key = "|".join([mode, "shellex", clsid])
                loc = {
                    "hive": hive,
                    "subkey": full,
                    "context": context,
                    "handler": hname.strip(),
                    "clsid": clsid,
                }
                item = MenuItem(
                    id=make_id(group_key),
                    mode=mode,
                    title=raw_name,
                    kind="shellex",
                    source="系统" if protected else "传统",
                    protected=protected,
                    clsid=clsid,
                    clsids=[clsid],
                    icon_path=_normalize_icon_spec(cinfo["dll"]),
                    locations=[loc],
                )
                add_group(group_key, item)

    result: list[MenuItem] = []
    for item in groups.values():
        contexts_in: list[str] = []
        for loc in item.locations:
            ctx = loc.get("context", "")
            if ctx and ctx not in contexts_in:
                contexts_in.append(ctx)
        ctx_text = " / ".join(_pretty_context(c) for c in contexts_in)
        if item.kind == "verb":
            prefix = "系统命令" if item.protected else "命令型菜单"
            item.subtitle = prefix + (f" · {ctx_text}" if ctx_text else "")
            cmd_short = _shorten(item.command, 54)
            if cmd_short:
                item.subtitle += " · " + cmd_short
        else:
            dll_name = Path(_clsid_info(item.clsid)["dll"]).name if _clsid_info(item.clsid)["dll"] else ""
            prefix = "系统 Shell 扩展" if item.protected else "Shell 扩展"
            item.subtitle = prefix + " · " + (dll_name or item.clsid)
            if ctx_text:
                item.subtitle += " · " + ctx_text
        result.append(item)
    result.sort(key=lambda it: (it.protected, SOURCE_ORDER.get(it.source, 9), it.title.casefold()))
    return result


def _package_manifest(pkg_full: str) -> dict[str, Any]:
    info: dict[str, Any] = {
        "readable": False,
        "has_menu_ext": False,
        "display": "",
        "logo": "",
        "publisher": "",
        "verbs": [],
    }
    manifest = WINDOWS_APPS / pkg_full / "AppxManifest.xml"
    try:
        raw = manifest.read_text(encoding="utf-8")
    except Exception:
        return info
    info["readable"] = True
    if "FileExplorerContextMenus" not in raw:
        return info
    info["has_menu_ext"] = True
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        return info
    for el in root.iter():
        ln = el.tag.rsplit("}", 1)[-1]
        if ln == "Identity":
            info["publisher"] = el.attrib.get("Publisher", "")
        elif ln == "Properties":
            for child in el:
                child_tag = child.tag.rsplit("}", 1)[-1]
                if child_tag == "DisplayName":
                    info["display"] = (child.text or "").strip()
                elif child_tag == "Logo":
                    info["logo"] = (child.text or "").strip()
    for el in root.iter():
        if el.tag.rsplit("}", 1)[-1] != "Extension":
            continue
        if el.attrib.get("Category") != "windows.fileExplorerContextMenus":
            continue
        for sub in el.iter():
            if sub.tag.rsplit("}", 1)[-1] != "ItemType":
                continue
            typ = sub.attrib.get("Type", "")
            for child in sub:
                if child.tag.rsplit("}", 1)[-1] == "Verb":
                    clsid = canonical_clsid(child.attrib.get("Clsid", ""))
                    if clsid:
                        info["verbs"].append((typ, child.attrib.get("Id", ""), clsid))
    return info


def _type_to_mode(item_type: str) -> str:
    typ = (item_type or "").strip().lower()
    if typ in (r"directory\background", "desktopbackground"):
        return "blank"
    if typ == "drive":
        return ""
    return "file"


def _friendly_package_title(short_name: str, display: str) -> str:
    low = short_name.lower()
    for prefix, friendly in PACKAGE_TITLE_HINTS:
        if low.startswith(prefix):
            return friendly
    return display or short_name


def _scan_packaged(mode: str, blocked: set[str]) -> list[MenuItem]:
    groups: dict[str, MenuItem] = {}
    for pkg in _enum_subkeys("HKLM", PACKAGED_PKG_ROOT):
        short_name = pkg.split("_")[0]
        class_root = PACKAGED_PKG_ROOT + "\\" + pkg + "\\Class"
        pkg_clsids = [canonical_clsid(c) for c in _enum_subkeys("HKLM", class_root)]
        pkg_clsids = [c for c in pkg_clsids if c]
        if not pkg_clsids:
            continue
        manifest = _package_manifest(pkg)
        publisher_low = manifest["publisher"].lower()
        is_ms = short_name.lower().startswith("microsoft") or publisher_low.startswith("cn=microsoft")
        # 微软系统自带应用包不列入可管理列表，避免误删系统菜单
        if is_ms:
            continue
        if manifest["readable"]:
            if not manifest["has_menu_ext"] or not manifest["verbs"]:
                continue
            clsid_types: dict[str, set[str]] = {}
            for typ, _vid, clsid in manifest["verbs"]:
                if _type_to_mode(typ) != mode:
                    continue
                clsid_types.setdefault(clsid, set()).add(typ)
            active = {c: ts for c, ts in clsid_types.items() if c not in blocked}
        else:
            if is_ms or mode != "file":
                continue
            active = {c: {"*"} for c in pkg_clsids if c not in blocked}
        if not active:
            continue
        display = manifest["display"] or short_name
        title = _friendly_package_title(short_name, display)
        protected = is_ms
        key = "|".join([mode, "packaged", title, "1" if protected else "0"])
        item = groups.get(key)
        if item is None:
            item = MenuItem(
                id=make_id(key),
                mode=mode,
                title=title,
                kind="packaged",
                source="系统" if protected else "新式",
                protected=protected,
                package_display=display,
            )
            groups[key] = item
        for clsid in active:
            if clsid not in item.clsids:
                item.clsids.append(clsid)
        if pkg not in item.packages:
            item.packages.append(pkg)
        if not item.icon_path and manifest["logo"]:
            logo_file = WINDOWS_APPS / pkg / manifest["logo"].replace("\\", "/")
            if logo_file.exists():
                item.icon_path = str(logo_file)

    result: list[MenuItem] = []
    for item in groups.values():
        short_names = [p.split("_")[0] for p in item.packages]
        if len(short_names) > 2:
            pkg_desc = "、".join(short_names[:2]) + f" 等 {len(short_names)} 个包"
        else:
            pkg_desc = "、".join(short_names)
        item.clsid = item.clsids[0] if item.clsids else ""
        prefix = "系统应用包扩展" if item.protected else "新式应用包扩展"
        item.subtitle = prefix + " · " + pkg_desc
        result.append(item)
    result.sort(key=lambda it: (it.protected, SOURCE_ORDER.get(it.source, 9), it.title.casefold()))
    return result


def scan_all() -> dict[str, list[MenuItem]]:
    _CLSID_CACHE.clear()
    blocked = get_blocked_clsids()
    result: dict[str, list[MenuItem]] = {}
    for mode in MODE_META:
        items = _scan_classic(mode, blocked) + _scan_packaged(mode, blocked)
        items.sort(key=lambda it: (it.protected, SOURCE_ORDER.get(it.source, 9), it.title.casefold()))
        seen: set[str] = set()
        unique: list[MenuItem] = []
        for it in items:
            if it.id in seen:
                continue
            seen.add(it.id)
            unique.append(it)
        result[mode] = unique
    return result


# ---------------------------------------------------------------------------
# 备份与应用更改
# ---------------------------------------------------------------------------

def _new_backup_dir(backup_dir: Path) -> tuple[str, Path]:
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    name = f"backup_{stamp}"
    candidate = backup_dir / name
    suffix = 1
    while candidate.exists():
        suffix += 1
        candidate = backup_dir / f"{name}_{suffix}"
    candidate.mkdir(parents=True)
    (candidate / "snapshots").mkdir(exist_ok=True)
    return candidate.name, candidate


def _write_blocked_value(
    hive: str, clsid: str, display_name: str, existing: dict[str, tuple[Any, int]]
) -> dict[str, Any] | None:
    target_key = canonical_clsid(clsid)
    for raw_name, (_value, _typ) in existing.items():
        if canonical_clsid(raw_name) == target_key:
            return None
    subkey = BLOCKED_SUBKEYS[hive]
    with winreg.CreateKeyEx(
        HIVE_ROOTS[hive], subkey, 0, winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY
    ) as key:
        winreg.SetValueEx(key, clsid, 0, winreg.REG_SZ, display_name[:240])
    return {"hive": hive, "subkey": subkey, "value_name": clsid, "existed": False, "written": True}


def apply_changes(
    items: list[MenuItem], admin: bool, backup_dir: Path | None = None
) -> ApplyResult:
    base_dir = Path(backup_dir or BACKUP_DIR)
    result = ApplyResult()
    if not items:
        return result
    backup_id, staging = _new_backup_dir(base_dir)
    snap_dir = staging / "snapshots"
    manifest_items: list[dict[str, Any]] = []
    changed: list[dict[str, Any]] = []
    failed: list[dict[str, str]] = []
    warnings: list[str] = []
    snap_index = 0
    used_snapshots: set[str] = set()

    for item in items:
        if item.protected:
            failed.append({"id": item.id, "title": item.title, "error": "系统保护项不可移除"})
            continue

        if item.kind == "verb":
            existing_locs = [
                loc for loc in item.locations if _key_exists(loc["hive"], loc["subkey"])
            ]
            if not existing_locs:
                failed.append(
                    {"id": item.id, "title": item.title, "error": "注册表项已不存在，可能已被移除"}
                )
                continue
            deleted_locs: list[dict[str, str]] = []
            errors: list[str] = []
            for loc in existing_locs:
                snap_index += 1
                rel_name = f"snapshots/snap_{snap_index:03d}_{loc['hive']}.reg"
                snap_path = staging / rel_name
                ok_export, out_export = reg_export(loc["hive"], loc["subkey"], snap_path)
                if not ok_export or not snap_path.exists():
                    errors.append(f"{_friendly_hive(loc['hive'])} 导出失败：{_shorten(out_export or '未知错误', 50)}")
                    continue
                ok_del, _out_del = reg_delete_key(loc["hive"], loc["subkey"])
                if ok_del:
                    deleted_locs.append(
                        {"hive": loc["hive"], "subkey": loc["subkey"], "snapshot": rel_name}
                    )
                    used_snapshots.add(rel_name)
                else:
                    errors.append(f"{_friendly_hive(loc['hive'])} 位置需要管理员权限或无法删除")
            if not deleted_locs:
                failed.append(
                    {"id": item.id, "title": item.title, "error": "；".join(errors) or "删除失败"}
                )
                continue
            partial = bool(errors)
            if partial:
                warnings.append(f"「{item.title}」部分位置未移除，需要以管理员身份重试")
            manifest_items.append(
                {
                    "mode": item.mode,
                    "title": item.title,
                    "source": item.source,
                    "action": "delete_reg_key",
                    "kind": "verb",
                    "locations": deleted_locs,
                }
            )
            changed.append(
                {
                    "id": item.id,
                    "mode": item.mode,
                    "title": item.title,
                    "source": item.source,
                    "kind": "verb",
                    "action": "delete_reg_key",
                    "packages": [],
                    "partial": partial,
                    "note": "；".join(errors) if partial else "",
                }
            )
            continue

        # Shell 扩展或新式应用包：写入 Shell Extensions\Blocked
        clsids = (
            [item.clsid]
            if item.kind == "shellex"
            else list(item.clsids or ([item.clsid] if item.clsid else []))
        )
        clsids = [c for c in clsids if c]
        if not clsids:
            failed.append({"id": item.id, "title": item.title, "error": "未找到可屏蔽的 CLSID"})
            continue
        hives = ["HKCU", "HKLM"] if admin else ["HKCU"]
        entries: list[dict[str, Any]] = []
        errors = []
        for clsid in clsids:
            targets: list[dict[str, Any]] = []
            for hive in hives:
                try:
                    existing = _read_typed_values(hive, BLOCKED_SUBKEYS[hive])
                    target = _write_blocked_value(hive, clsid, item.title, existing)
                    if target:
                        targets.append(target)
                except PermissionError:
                    errors.append(f"{_friendly_hive(hive)} 屏蔽列表需要管理员权限")
                except OSError as exc:
                    errors.append(f"{_friendly_hive(hive)} 写入失败：{_shorten(str(exc), 40)}")
            if targets:
                entries.append({"clsid": clsid, "name": item.title, "targets": targets})
        if not entries:
            failed.append(
                {"id": item.id, "title": item.title, "error": "；".join(errors) or "屏蔽失败，可能已被屏蔽"}
            )
            continue
        partial = bool(errors)
        if partial:
            warnings.append(f"「{item.title}」部分系统级屏蔽未写入，需要管理员权限")
        manifest_items.append(
            {
                "mode": item.mode,
                "title": item.title,
                "source": item.source,
                "action": "block_clsid",
                "kind": item.kind,
                "packages": list(item.packages),
                "entries": entries,
            }
        )
        changed.append(
            {
                "id": item.id,
                "mode": item.mode,
                "title": item.title,
                "source": item.source,
                "kind": item.kind,
                "action": "block_clsid",
                "packages": list(item.packages),
                "clsids": clsids,
                "partial": partial,
                "note": "",
            }
        )

    if changed:
        manifest = {
            "version": 1,
            "app": "右键管家",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "items": manifest_items,
            "summary": [
                f"[{MODE_META.get(c['mode'], {}).get('title', c['mode'])}] {c['title']}（{c['source']}）"
                for c in changed
            ],
        }
        (staging / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        for snap in snap_dir.glob("*.reg"):
            rel = f"snapshots/{snap.name}"
            if rel not in used_snapshots:
                try:
                    snap.unlink()
                except OSError:
                    pass
        size_bytes = _dir_size(staging)
        result.backup_id = backup_id
        result.backup_dir = str(staging)
        result.size_bytes = size_bytes
        result.size_text = format_size(size_bytes)
        refresh_shell()
    else:
        shutil.rmtree(staging, ignore_errors=True)

    result.changed = changed
    result.failed = failed
    result.warnings = warnings
    return result


def package_disable(
    title: str, packages: list[str], admin: bool, backup_dir: Path | None = None
) -> ApplyResult:
    """包级禁用：备份并移除应用包的 PackagedCom 菜单注册（不卸载应用）。"""
    base_dir = Path(backup_dir or BACKUP_DIR)
    result = ApplyResult()
    pack_list = [p for p in dict.fromkeys(packages) if p]
    if not pack_list:
        result.failed.append({"id": "", "title": title, "error": "未指定应用包"})
        return result
    if not admin:
        result.failed.append(
            {"id": "", "title": title, "error": "包级禁用需要管理员权限，请点击「以管理员身份重启」后再试"}
        )
        return result

    backup_id, staging = _new_backup_dir(base_dir)
    snap_dir = staging / "snapshots"
    snap_index = 0
    used_snapshots: set[str] = set()
    snapshots: list[dict[str, str]] = []
    errors: list[str] = []

    for pkg in pack_list:
        targets: list[tuple[str, str]] = []
        hklm_pkg = PACKAGED_PKG_ROOT + "\\" + pkg
        hkcu_pkg = HKCU_CLASSES + r"\PackagedCom\Package" + "\\" + pkg
        if _key_exists("HKLM", hklm_pkg):
            targets.append(("HKLM", hklm_pkg))
        if _key_exists("HKCU", hkcu_pkg):
            targets.append(("HKCU", hkcu_pkg))
        for idx_clsid in _enum_subkeys("HKLM", PACKAGED_INDEX_ROOT):
            idx_sub = PACKAGED_INDEX_ROOT + "\\" + idx_clsid + "\\" + pkg
            if _key_exists("HKLM", idx_sub):
                targets.append(("HKLM", idx_sub))
        for hive, subkey in targets:
            snap_index += 1
            safe = re.sub(r"[^0-9A-Za-z_]", "_", subkey)[-48:]
            rel_name = f"snapshots/snap_{snap_index:03d}_{hive}_{safe}.reg"
            snap_path = staging / rel_name
            ok_export, out_export = reg_export(hive, subkey, snap_path)
            if not ok_export or not snap_path.exists():
                errors.append(f"{subkey} 导出失败：{_shorten(out_export, 40)}")
                continue
            ok_del, _out_del = reg_delete_key(hive, subkey)
            if ok_del:
                snapshots.append({"hive": hive, "subkey": subkey, "snapshot": rel_name})
                used_snapshots.add(rel_name)
            else:
                errors.append(f"{subkey} 删除失败")

    if not snapshots:
        shutil.rmtree(staging, ignore_errors=True)
        result.failed.append(
            {"id": "", "title": title, "error": "；".join(errors) or "未找到可禁用的包注册信息"}
        )
        return result

    manifest_items = [
        {
            "mode": "",
            "title": title,
            "source": "新式",
            "action": "package_disable",
            "kind": "packaged",
            "packages": pack_list,
            "snapshots": snapshots,
        }
    ]
    manifest = {
        "version": 1,
        "app": "右键管家",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "items": manifest_items,
        "summary": [f"{title}（包级禁用）"],
    }
    (staging / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    for snap in snap_dir.glob("*.reg"):
        rel = f"snapshots/{snap.name}"
        if rel not in used_snapshots:
            try:
                snap.unlink()
            except OSError:
                pass
    size_bytes = _dir_size(staging)
    result.backup_id = backup_id
    result.backup_dir = str(staging)
    result.size_bytes = size_bytes
    result.size_text = format_size(size_bytes)
    result.changed = [
        {
            "id": "",
            "mode": "",
            "title": title,
            "source": "新式",
            "kind": "packaged",
            "action": "package_disable",
            "packages": pack_list,
            "partial": False,
            "note": "",
        }
    ]
    result.warnings = errors
    refresh_shell()
    return result


# ---------------------------------------------------------------------------
# 备份管理
# ---------------------------------------------------------------------------

def list_backups(backup_dir: Path | None = None) -> list[BackupInfo]:
    base_dir = Path(backup_dir or BACKUP_DIR)
    if not base_dir.exists():
        return []
    infos: list[BackupInfo] = []
    try:
        children = list(base_dir.iterdir())
    except OSError:
        return []
    for child in children:
        if not child.is_dir():
            continue
        manifest_path = child / "manifest.json"
        if not manifest_path.exists():
            continue
        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        items = data.get("items", [])
        summary = data.get("summary") or [
            f"{it.get('title', '未命名')}（{it.get('source', '')}）" for it in items
        ]
        size_bytes = _dir_size(child)
        infos.append(
            BackupInfo(
                id=child.name,
                created_at=str(data.get("created_at", "")),
                item_count=len(items),
                summary=list(summary),
                size_bytes=size_bytes,
                size_text=format_size(size_bytes),
                restored_at=str(data.get("restored_at", "")),
            )
        )
    infos.sort(key=lambda b: b.id, reverse=True)
    return infos


def total_backup_size(backup_dir: Path | None = None) -> int:
    return sum(b.size_bytes for b in list_backups(backup_dir))


def delete_backup(backup_id: str, backup_dir: Path | None = None) -> tuple[bool, str]:
    base_dir = Path(backup_dir or BACKUP_DIR)
    if not backup_id:
        return False, "备份名称为空"
    if Path(backup_id).name != backup_id or backup_id in (".", ".."):
        return False, "备份不存在或路径非法"
    target = base_dir / backup_id
    try:
        if target.parent.resolve() != base_dir.resolve() or not target.is_dir():
            return False, "备份不存在或路径非法"
        shutil.rmtree(target)
    except OSError as exc:
        return False, f"删除失败：{exc}"
    return True, "已删除备份"


def _restore_blocked_target(target: dict[str, Any]) -> None:
    hive = target["hive"]
    subkey = target["subkey"]
    value_name = target.get("original_name") or target["value_name"]
    if target.get("existed"):
        value = _decode_reg_value(target.get("original_value"))
        typ = int(target.get("original_type", winreg.REG_SZ))
        with winreg.CreateKeyEx(
            HIVE_ROOTS[hive], subkey, 0, winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY
        ) as key:
            winreg.SetValueEx(key, value_name, 0, typ, value)
    else:
        try:
            with winreg.OpenKey(
                HIVE_ROOTS[hive], subkey, 0, winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY
            ) as key:
                try:
                    winreg.DeleteValue(key, target["value_name"])
                except FileNotFoundError:
                    pass
        except FileNotFoundError:
            pass


def restore_backup(backup_id: str, backup_dir: Path | None = None) -> RestoreResult:
    base_dir = Path(backup_dir or BACKUP_DIR)
    folder = base_dir / backup_id
    result = RestoreResult(backup_id=backup_id)
    manifest_path = folder / "manifest.json"
    if not manifest_path.exists():
        result.messages.append("备份不存在")
        return result
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:
        result.messages.append(f"读取备份失败：{exc}")
        return result
    entries = manifest.get("items", [])
    errors: list[str] = []
    restored = 0
    for entry in entries:
        action = entry.get("action")
        title = entry.get("title", "")
        if action == "delete_reg_key":
            ok_item = True
            for loc in entry.get("locations", []):
                snap = folder / loc.get("snapshot", "")
                if not snap.exists():
                    errors.append(f"{title}：缺少快照文件")
                    ok_item = False
                    continue
                ok, out = reg_import(snap)
                if not ok:
                    errors.append(f"{title}：导入失败（{_shorten(out, 50)}）")
                    ok_item = False
            if ok_item:
                restored += 1
        elif action == "block_clsid":
            ok_item = True
            for c_entry in entry.get("entries", []):
                for target in c_entry.get("targets", []):
                    try:
                        _restore_blocked_target(target)
                    except PermissionError:
                        errors.append(f"{title}：需要管理员权限还原系统级屏蔽")
                        ok_item = False
                    except OSError as exc:
                        errors.append(f"{title}：还原失败（{_shorten(str(exc), 50)}）")
                        ok_item = False
            if ok_item:
                restored += 1
        elif action == "package_disable":
            ok_item = True
            for snap in entry.get("snapshots", []):
                snap_path = folder / snap.get("snapshot", "")
                if not snap_path.exists():
                    errors.append(f"{title}：缺少包注册快照")
                    ok_item = False
                    continue
                ok, out = reg_import(snap_path)
                if not ok:
                    errors.append(f"{title}：包注册恢复失败（{_shorten(out, 50)}）")
                    ok_item = False
            if ok_item:
                restored += 1
    result.restored_items = restored
    result.messages = errors
    result.success = restored > 0 and not errors
    if restored > 0:
        manifest["restored_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            manifest_path.write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        except OSError:
            pass
        refresh_shell()
    return result
