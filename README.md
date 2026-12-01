# Grist Desktop 汉化补丁

给 [Grist Desktop](https://github.com/gristlabs/grist-desktop) 补上中文界面的一键脚本。

官方 Grist Desktop 自带 `zh-Hans` 语言包，但只覆盖了一部分：菜单栏、主页标题区、文档页大量文案仍是英文。
这个仓库把汉化补全到日用程度，并提供一个不依赖 Node.js 的补丁脚本。

## 效果

- 菜单栏：文件 / 编辑 / 视图 / 窗口 / 帮助 全中文
- 首页、文档页、侧边栏、设置页的主要文案中文
- 功能与数据结构完全不变，仍然离线运行、数据不出本机

## 用法

1. 安装官方英文版：<https://github.com/gristlabs/grist-desktop/releases>
2. 下载本仓库，然后：

```bat
python apply_zh.py --dir "C:\Users\你的用户名\AppData\Local\Programs\Grist Desktop"
```

`--dir` 指向**包含 `Grist Desktop.exe` 的那一层目录**。

3. 重新打开 Grist Desktop 即可。

不想改 host 的话加 `--no-host`。脚本可重复执行，已做过的步骤会自动跳过。

## 脚本做了什么

| 步骤 | 说明 |
| --- | --- |
| 解包 `app.asar` | 纯 Python 实现，不需要 Node.js。原包改名为 `app.asar.bak` |
| 写语言包 | 以新版 `en.client.json` 的 key 为全集合并中文，缺失的自动回落英文；`core/static/locales` 与 `core/assets/locales` 两处都写 |
| 汉化菜单 | 替换 `AppMenu.js` 里的英文 label 与系统 role |
| 修 host | `GRIST_HOST` 默认值 `localhost` → `127.0.0.1`，避免部分机器 IPv6 下窗口黑屏 |
| 修启动路径 | 解包后 `main.js` 用 `process.cwd()` 拼 `NODE_PATH`，双击启动时 cwd 是 exe 目录会找不到模块（黑屏/闪退）；改成 `app.getAppPath()` |

被修改的原文件备份在 `<安装目录>/_zh_backup`，按原相对路径存放。

> **坑（二次开发注意）**：备份**不能**放在 `core/*/locales` 目录里。
> Grist 服务端启动时会把该目录下**每个文件**都当语言资源解析
> （文件名 `zh_Hans.client.json.orig` 会被读成 `zh-Hans` / `client`），
> 且 `readdirSync().sort()` 让 `.orig` 排在 `.json` 之后，于是旧备份覆盖掉新写入的中文。
> 表现是：语言文件明明有中文，界面某些文案却退回英文。

## 官方更新后怎么办

安装新版英文版 → 再跑一遍 `apply_zh.py` 即可。

语言包以新版英文包为基准合并：新增的 key 保持英文而不是缺失，所以**不会白屏或报错**；
菜单若新增英文项也会保持英文。遇到没翻译的，开 Issue 贴出来，补进 `locales/zh_Hans.client.json` 就行。

## 还原

把 `_zh_backup` 里的文件按原相对路径复制回去覆盖即可；或直接重装官方版。

## 已验证版本

- ✅ v0.3.18（2026-11-29）
- 更早版本结构相同，理论上可用，未逐一测试

## 许可证

- 本仓库的脚本与译名文本：MIT
- Grist Desktop 本身：[Apache-2.0](https://github.com/gristlabs/grist-desktop/blob/main/LICENSE)，版权归 Grist Labs, Inc.
- 本仓库不包含 Grist 的任何二进制文件或源代码
