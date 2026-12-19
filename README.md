# 右键管家

> **Windows 10 / 11 右键菜单管理器：分开管理空白处与文件右键项，点 × 暂存后带折叠动画移除，修改前用官方 `reg.exe` 自动备份，可随时恢复或删除；针对 Win11 紧凑菜单做了专项优化，自带 `install_deps.py` 一键安装依赖与 `start.py` 启动自检。**

![Python](https://img.shields.io/badge/Python-3.9%2B-blue?logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/GUI-PySide6-41cd52?logo=qt&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%2F%2011-2563eb?logo=windows&logoColor=windowsbg)
![Backup](https://img.shields.io/badge/Backup-reg.exe%20export%20%2F%20import-informational)
![License](https://img.shields.io/badge/License-MIT-green)

![界面](screenshot.png)

## 这是什么

Windows 的右键菜单里经常混进一堆用不上的项目：网盘、压缩软件、输入法、各种"通过 XX 打开"。Windows 10 使用经典右键菜单；Windows 11 则把菜单分成「紧凑新式菜单」和「显示更多选项」，传统注册表项和新式应用包扩展各藏一处，手动清理很容易删错或删不干净。

「右键管家」把它们分成两个页面管理：

- **空白处右键**：桌面空白处、文件夹空白处弹出的菜单项；
- **文件右键**：所有文件、文件对象、文件夹右击时弹出的菜单项；
- **备份管理**：每次修改只备份实际改动过的项，可恢复、可删除，并显示总占用大小。

程序把「删除」做成先暂存：点列表右侧的 × 播放滑出 + 折叠动画，点「应用更改」并确认后才写入注册表，写入前自动备份。

「右键管家」兼容 Windows 10 / 11：Windows 10 下自动按经典右键菜单扫描；Windows 11 下额外读取 `PackagedCom` 应用包扩展并针对紧凑菜单做了专项优化（新式项识别、CLSID 屏蔽、包级禁用兜底），相关注册表不存在时自动跳过。

## 功能特性

- **双页签管理**：空白处右键 / 文件右键，分别扫描传统命令型项、Shell 扩展、Win11 新式应用包扩展，自动合并同名重复注册位置。
- **Windows 10 / 11 兼容**：Windows 10 自动只扫描经典右键菜单；Windows 11 额外扫描紧凑新式菜单；缺少 Win11 专属注册表结构时自动跳过，不报错。
- **Win11 紧凑菜单专项优化**：解析稀疏包清单 `windows.fileExplorerContextMenus` 得到适用位置、处理器 CLSID 与图标，通过 `Shell Extensions\Blocked` 屏蔽新式扩展；结果弹窗提醒自行右击检查，若仍出现可点「包级禁用」小按钮移除应用包菜单注册（不卸载应用，仍会先备份）。
- **系统保护项**：打开、打印、复制路径、共享等系统核心项显示为「系统」标签并加锁，不提供移除按钮。
- **苹果风移除动画**：点 × 后条目向左滑出渐隐，下方条目平滑上移合拢；切换页面时列表依次淡入上移。
- **暂存与应用确认**：底部暂存条显示待更改数量，应用前弹窗列出即将关闭的项目，应用完成后再次汇总。
- **官方命令快照备份**：每个被删除的注册表项先用 `reg.exe export` 导出 `.reg` 快照，屏蔽类改动记录原值状态；只备份实际更改成功的项。
- **备份管理**：按时间列出备份，支持恢复与删除（二次确认）；侧栏、统计卡、备份页都会显示总占用（自动按 KB / MB 显示）。
- **真实系统图标**：从 exe / dll / 资源号提取系统图标，新式应用包读取清单 Logo，取不到时退回色块首字。
- **一键安装依赖 + 启动自检**：`install_deps.py` 自动检测并安装 `PySide6`（官方源失败自动尝试清华镜像）；`start.py` 先调用 `check.py` 检查操作系统版本、Python、依赖、`reg.exe`、备份目录、注册表访问、管理员权限与资源管理器状态，全部通过后才启动界面。
- **权限提示**：普通权限运行时显示提示横幅与「以管理员身份重启」按钮，系统级(HKLM)项需要管理员。
- **界面**：PySide6 无边框圆角窗口，参考 `UI设计_新Key` 的浅色卡片风格，支持拖动、最小化、关闭与右下角缩放。

## 管理范围

| 页面 | 扫描位置（HKLM / HKCU 合并展示，按标题合并） |
|---|---|
| 空白处右键 | `DesktopBackground\shell`、`DesktopBackground\shellex\ContextMenuHandlers`、`Directory\Background\shell`、`Directory\Background\shellex\ContextMenuHandlers` |
| 文件右键 | `*\shell`、`*\shellex\ContextMenuHandlers`、`AllFilesystemObjects\shell`、`Directory\shell`、`Directory\shellex\ContextMenuHandlers` |
| 新式菜单 | `HKLM\SOFTWARE\Classes\PackagedCom\Package` 中声明 `windows.fileExplorerContextMenus` 的应用包（QQ、Bandizip、搜狗输入法等） |

> Windows 10 没有 Win11 的紧凑新式菜单与 `PackagedCom` 应用包扩展，程序会自动跳过新式菜单扫描，只管理上表中的经典菜单位置。

## 备份结构

备份保存在程序目录的 `backups/` 下，每次应用生成一个独立文件夹：

```
backups/
└─ backup_20261219_153045/
   ├─ manifest.json          本次关闭了哪些项、动作类型、屏蔽状态
   └─ snapshots/
      └─ snap_001_HKCU.reg   reg.exe 导出的注册表快照
```

恢复时按 `manifest.json` 逐项 `reg.exe import` 或还原 `Blocked` 值；恢复成功会记录恢复时间。

## 运行

1. 一键安装依赖：双击或运行 `python install_deps.py`（已安装会自动跳过；官方源失败时自动切换到清华镜像重试）。
2. 启动：双击 `启动.bat`（自动 UAC 提权），或命令行 `python start.py`；启动时由 `check.py` 自动完成环境自检。
3. 环境：Windows 10 / 11（64 位），Python 3.9+，系统自带 `reg.exe`；Win11 额外支持紧凑新式菜单管理。

> 建议以管理员身份运行，才能处理系统级(HKLM)菜单项与包级禁用；普通权限下仍可浏览并移除用户级(HKCU)项。

## 常见问题

- **新式菜单项应用后还出现？** 请先重启资源管理器或重新右击检查；极少数应用包不响应 `Blocked` 列表，可在结果弹窗点击「包级禁用」小按钮（同样先备份，可在备份管理中恢复）。
- **移除后有项还在？** 同一个菜单项可能同时注册在文件与空白处两个页面，也可能位于 HKLM；请切到另一页查看，或在结果弹窗中点击「以管理员身份重启」后重试。
- **恢复备份会怎样？** 被删除的注册表项会重新导入，被屏蔽的扩展会解除屏蔽；恢复后菜单可能需要刷新或重启资源管理器。
- **包级禁用会卸载应用吗？** 不会，仅备份并移除该应用包在资源管理器中的菜单注册；应用更新后可能重新注册。
- **Windows 10 上为什么看不到新式应用包项？** Windows 10 没有 Win11 的紧凑菜单与 `PackagedCom` 应用包扩展机制，程序会自动跳过这部分扫描；经典右键菜单项仍可正常管理。

## 项目地址

https://github.com/Zeray-World/RightMenuManager

## License

[MIT](LICENSE) © 2026 Zeray-World

如果这个小工具帮到了你，欢迎点个 Star ⭐ 支持一下～
