#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Grist Desktop 界面汉化补丁  —  一键应用

用法:
    python apply_zh.py --dir "C:\\Users\\你\\AppData\\Local\\Programs\\Grist Desktop"
    python apply_zh.py --dir "D:\\Grist Desktop" --no-host

做了什么:
    1. 若 resources/app.asar 存在，自动解包成 resources/app（纯 Python 实现，不需要 Node.js）
    2. 写入中文语言包 core/assets/locales/zh_Hans.client.json
    3. 汉化菜单栏 core/_build/ext/app/electron/AppMenu.js
    4. 修正 GRIST_HOST 默认值为 127.0.0.1（否则部分机器 IPv6 下窗口黑屏）
    5. 所有被修改的文件都留有 .orig 备份，可随时还原

适用: Grist Desktop v0.3.x（已在 v0.3.18 验证）；新版若结构变化，脚本会跳过找不到的部分并提示。
"""

import argparse
import json
import os
import re
import shutil
import struct
import sys

LOCALE_REL = os.path.join('core', 'assets', 'locales')
MENU_REL = os.path.join('core', '_build', 'ext', 'app', 'electron', 'AppMenu.js')
CONFIG_REL = os.path.join('core', '_build', 'ext', 'app', 'electron', 'config.js')

# 菜单栏 label 的英文 → 中文
MENU_LABELS = {
    'File': '文件',
    'New': '新建',
    'Open...': '打开...',
    'Open Recent': '最近打开',
    'Edit': '编辑',
    'View': '视图',
    'Help': '帮助',
    'Grist User Help': 'Grist 使用帮助',
    'Undo': '撤销',
    'Redo': '重做',
    'Toggle Developer Tools': '开发者工具',
    'Check for Updates': '检查更新',
    'Checking for Updates...': '正在检查更新...',
    'Downloading Update...': '正在下载更新...',
    'Relaunch to Update': '重启以更新',
}

# 系统 role 菜单项 → 中文（原版没有 label，靠 role 显示系统语言；这里补上中文）
ROLE_LABELS = {
    'quit': '退出',
    'close': '关闭',
    'cut': '剪切',
    'copy': '复制',
    'paste': '粘贴',
    'selectall': '全选',
    'togglefullscreen': '全屏',
    'minimize': '最小化',
}


def log(step, msg):
    print('[%s] %s' % (step, msg))


def extract_asar(asar_path, out_dir):
    """纯 Python 解包 Electron asar，不依赖 Node.js。

    头部布局（Chromium Pickle）：
        [0:4]   uint32 = 4
        [4:8]   uint32 = header_size（数据区起点 = 8 + header_size）
        [8:12]  uint32 = header_size - 4
        [12:16] uint32 = json 长度
        [16:]   json（尾部按 4 字节对齐补 0）
    """
    data = open(asar_path, 'rb').read()
    if len(data) < 16:
        raise ValueError('asar 文件太小，可能已损坏')
    first = struct.unpack('<I', data[0:4])[0]
    if first != 4:
        raise ValueError('不是有效的 asar 文件（头部标记异常）')
    hdr_size = struct.unpack('<I', data[4:8])[0]
    json_len = struct.unpack('<I', data[12:16])[0]
    header = None
    if 0 < json_len and 16 + json_len <= len(data):
        try:
            header = json.loads(data[16:16 + json_len].decode('utf-8'))
        except Exception:
            header = None
    if header is None:
        # 回退：老式 8 字节头
        raw = data[8:8 + hdr_size].decode('utf-8', errors='ignore')
        header = json.JSONDecoder().raw_decode(raw)[0]
    base = 8 + hdr_size
    if base >= len(data):
        raise ValueError('asar 数据区偏移异常（%d >= %d）' % (base, len(data)))
    count = [0]

    def walk(node, prefix):
        for name, item in node.get('files', {}).items():
            path = os.path.join(prefix, name)
            if 'files' in item:
                os.makedirs(path, exist_ok=True)
                walk(item, path)
            else:
                off = base + int(item.get('offset', 0))
                size = int(item.get('size', 0))
                with open(path, 'wb') as f:
                    f.write(data[off:off + size])
                count[0] += 1

    os.makedirs(out_dir, exist_ok=True)
    walk(header, out_dir)
    return count[0]


def backup(path):
    if os.path.isfile(path) and not os.path.isfile(path + '.orig'):
        shutil.copy2(path, path + '.orig')


def deep_merge(en, zh):
    """以 en 的 key 为全集，有 zh 译文就用译文，没有就保留英文"""
    out = {}
    for key, val in en.items():
        if isinstance(val, dict):
            sub = zh.get(key) if isinstance(zh.get(key), dict) else {}
            out[key] = deep_merge(val, sub)
        elif isinstance(val, str):
            tv = zh.get(key)
            out[key] = tv if isinstance(tv, str) and tv.strip() else val
        else:
            out[key] = val
    return out


def apply_locale(app_dir, repo_locale):
    loc_dir = os.path.join(app_dir, LOCALE_REL)
    en_path = os.path.join(loc_dir, 'en.client.json')
    zh_path = os.path.join(loc_dir, 'zh_Hans.client.json')
    if not os.path.isfile(en_path):
        return 'SKIP 找不到 en.client.json'
    en = json.load(open(en_path, encoding='utf-8'))
    own = json.load(open(repo_locale, encoding='utf-8'))
    merged = deep_merge(en, own)
    backup(zh_path)
    with open(zh_path, 'w', encoding='utf-8') as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)
    n = sum(1 for _ in _leaves(merged))
    return 'OK  写入 %d 条文案（en 全集 %d 条）' % (n, sum(1 for _ in _leaves(en)))


def _leaves(node, prefix=''):
    for k, v in node.items():
        if isinstance(v, dict):
            for x in _leaves(v, prefix + k + '.'):
                yield x
        else:
            yield v


def apply_menu(app_dir):
    path = os.path.join(app_dir, MENU_REL)
    if not os.path.isfile(path):
        return 'SKIP 找不到 AppMenu.js（版本结构可能已变）'
    text = open(path, encoding='utf-8').read()
    orig = text
    changed = 0
    for en, cn in MENU_LABELS.items():
        new = text.replace("label: '%s'" % en, "label: '%s'" % cn)
        if new != text:
            changed += 1
            text = new
    for role, cn in ROLE_LABELS.items():
        pattern = r"\{\s*role:\s*'%s'\s*\}" % role
        repl = "{ role: '%s', label: '%s' }" % (role, cn)
        new = re.sub(pattern, repl, text)
        if new != text:
            changed += 1
            text = new
    # 窗口菜单 title 里的 Window 不处理
    if text == orig:
        return 'SKIP 未发现可替换的英文菜单（可能已汉化）'
    backup(path)
    open(path, 'w', encoding='utf-8').write(text)
    return 'OK  替换 %d 处菜单文案' % changed


def apply_host(app_dir):
    path = os.path.join(app_dir, CONFIG_REL)
    if not os.path.isfile(path):
        return 'SKIP 找不到 config.js'
    text = open(path, encoding='utf-8').read()
    pattern = r'(validateOrFallback\("GRIST_HOST",\s*NO_VALIDATION,\s*)"localhost"(\))'
    new, n = re.subn(pattern, r'\1"127.0.0.1"\2', text)
    if n == 0:
        return 'SKIP 未找到 GRIST_HOST 默认值（可能已是 127.0.0.1）'
    backup(path)
    open(path, 'w', encoding='utf-8').write(new)
    return 'OK  已把 GRIST_HOST 默认值改为 127.0.0.1'


def main():
    ap = argparse.ArgumentParser(description='Grist Desktop 一键汉化')
    ap.add_argument('--dir', required=True, help='Grist Desktop 安装目录（含 Grist Desktop.exe 的那层）')
    ap.add_argument('--no-host', action='store_true', help='跳过 GRIST_HOST 修改')
    args = ap.parse_args()

    install = os.path.abspath(args.dir)
    here = os.path.dirname(os.path.abspath(__file__))
    repo_locale = os.path.join(here, 'locales', 'zh_Hans.client.json')
    if not os.path.isfile(repo_locale):
        sys.exit('缺少 locales/zh_Hans.client.json，请确认脚本与 locales 目录在一起')

    res = os.path.join(install, 'resources')
    app = os.path.join(res, 'app')
    asar = os.path.join(res, 'app.asar')

    if os.path.isdir(app):
        log('1/4', 'resources/app 已存在，跳过解包')
    elif os.path.isfile(asar):
        log('1/4', '解包 app.asar（首次汉化需要，约 10 秒）...')
        n = extract_asar(asar, app)
        os.rename(asar, asar + '.bak')
        log('1/4', '已解出 %d 个文件，原包改名 app.asar.bak' % n)
        probe = os.path.join(app, 'core', 'assets', 'locales', 'en.client.json')
        if not os.path.isfile(probe):
            sys.exit('解包成功但没找到 core/assets/locales/en.client.json：版本结构可能变了，请把版本号反馈到仓库 Issue')
    else:
        sys.exit('在 %s 里找不到 resources/app.asar 或 resources/app，请确认 --dir 指向正确' % install)

    log('2/4', '语言包: ' + apply_locale(app, repo_locale))
    log('3/4', '菜单栏: ' + apply_menu(app))
    log('4/4', ('主机配置: ' + apply_host(app)) if not args.no_host else '主机配置: 已跳过')
    print()
    print('完成。重新启动 Grist Desktop 即可看到中文界面。')
    print('还原方法：把同目录下的 *.orig 改回原文件名即可。')


if __name__ == '__main__':
    main()