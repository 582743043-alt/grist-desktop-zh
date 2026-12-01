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

不想改 host 的话加 `--no-host`。

## 脚本做了什么

| 步骤 | 说明 |
| --- | --- |
| 解包 `app.asar` | 纯 Python 实现，不需要 Node.js。原包改名为 `app.asar.bak` |
| 写语言包 | 以新版 `en.client.json` 的 key 为全集合并中文，缺失的自动回落英文 |
| 汉化菜单 | 替换 `AppMenu.js` 里的英文 label 与系统 role |
| 修 host | `GRIST_HOST` 默认值 `localhost` → `127.0.0.1`，避免部分机器 IPv6 下窗口黑屏 |

所有被修改的文件都会留下同名 `.orig` 备份。

## 官方更新后怎么办

安装新版英文版 → 再跑一遍 `apply_zh.py` 即可。

语言包以新版英文包为基准合并：新增的 key 保持英文而不是缺失，所以**不会白屏或报错**；
菜单若新增英文项也会保持英文。遇到没翻译的，开 Issue 贴出来，补进 `locales/zh_Hans.client.json` 就行。

## 还原

把目录里的 `*.orig` 改回原名即可，或直接重装官方版。

## 已验证版本

- ✅ v0.3.18（2026-11-29）
- 更早版本结构相同，理论上可用，未逐一测试

## 许可证

- 本仓库的脚本与译名文本：MIT
- Grist Desktop 本身：[Apache-2.0](https://github.com/gristlabs/grist-desktop/blob/main/LICENSE)，版权归 Grist Labs, Inc.
- 本仓库不包含 Grist 的任何二进制文件或源代码
