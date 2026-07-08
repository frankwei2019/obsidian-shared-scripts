"""LLM-Wiki 健康检查（Lint）— 99-System/lint.py

跑法：
    python3 99-System/lint.py                # 扫全 vault
    python3 99-System/lint.py --since 7d     # 只看 7 天内改动

输出：stdout 三段 — Orphans / Missing related: / Stale >90d
不做写入（只读）。修孤儿 / 补 related 由人或 LLM 决策后手动改。
"""
import os, re, time, argparse, sys
from collections import Counter

ROOT = os.environ.get('OBSIDIAN_ROOT') or os.getcwd()
GITIGNORE_DIR_PATTERNS = {'03-Resources/Astock/astock'}
SKIP_DIR_NAMES = {'00-Inbox', '04-Archive', 'Templates', '99-System'}
SKIP_FILE_NAMES = {'index.md', 'log.md', 'README.md', 'CLAUDE.md'}
SKIP_DIR_PARTS = {'.git', '.obsidian', 'node_modules', '__pycache__'}

# 合法枚举值（code vault AI应用区，中文）
LEGAL_TYPES = {'卡片', '主题', '视频'}
LEGAL_TOPIC_STATUS = {'草稿', '已沉淀'}
LEGAL_VIDEO_STATUS = {'候选', '口播', '录制', '发布', '复盘'}


def check_card_frontmatter(fm: dict) -> list:
    """Return list of issues for 卡片 frontmatter. type 必须是 '卡片'。"""
    issues = []
    if fm.get('type') != '卡片':
        return issues  # 不是卡片不检查
    if 'id' not in fm:
        issues.append('卡片缺 id')
    if 'claim' not in fm:
        issues.append('卡片缺 claim')
    if 'sources' not in fm:
        issues.append('卡片缺 sources')
    if 'confidence' not in fm:
        issues.append('卡片缺 confidence')
    elif fm['confidence'] not in {'低', '中', '高'}:
        issues.append(f"卡片 confidence 非法：{fm['confidence']}")
    return issues


def check_topic_frontmatter(fm: dict) -> list:
    """Return list of issues for 主题 frontmatter."""
    issues = []
    if fm.get('type') != '主题':
        return issues
    if 'card_ids' not in fm:
        issues.append('主题缺 card_ids')
    if 'status' not in fm:
        issues.append('主题缺 status')
    elif fm['status'] not in LEGAL_TOPIC_STATUS:
        issues.append(f"主题 status 非法：{fm['status']} (合法：{LEGAL_TOPIC_STATUS})")
    return issues


def check_video_frontmatter(fm: dict) -> list:
    """Return list of issues for 视频 frontmatter."""
    issues = []
    if fm.get('type') != '视频':
        return issues
    if 'nn' not in fm:
        issues.append('视频缺 nn 编号')
    if 'cards' not in fm:
        issues.append('视频缺 cards 引用列表')
    if 'status' not in fm:
        issues.append('视频缺 status')
    elif fm['status'] not in LEGAL_VIDEO_STATUS:
        issues.append(f"视频 status 非法：{fm['status']} (合法：{LEGAL_VIDEO_STATUS})")
    return issues


# 跨 vault 路径约定（code vault 引用 idiom vault 内容时需加前缀）
IDIOM_VAULT_PATHS = (
    '02-Areas/成语故事',
    '02-Areas/AI应用/idiom-story-workshop',
    '02-Areas/AI应用/叙事调性',
)


def check_cross_vault_wikilink(body: str, vault: str = 'code') -> list:
    """检查 wikilinks 中是否漏加跨 vault 前缀。

    rule: code vault 引用 idiom vault 路径时必须加 [[idiom:...]] 前缀。
    """
    issues = []
    if vault != 'code':
        return issues  # 当前只检查 code vault
    for m in re.finditer(r'\[\[([^\]]+)\]\]', body):
        target = m.group(1)
        if target.startswith('idiom:') or target.startswith('code:'):
            continue
        for idiom_path in IDIOM_VAULT_PATHS:
            if target.startswith(idiom_path):
                issues.append(f'跨 vault 引用缺前缀：[[{target}]] 应改为 [[idiom:{target}]]')
                break
    return issues


def is_skipped_dir(parts):
    if not parts:
        return False
    if parts[0] in SKIP_DIR_NAMES:
        return True
    if any(p.startswith('.') for p in parts):
        return True
    if any(p in SKIP_DIR_PARTS for p in parts):
        return True
    rel = '/'.join(parts)
    for pat in GITIGNORE_DIR_PATTERNS:
        if rel == pat or rel.startswith(pat + '/'):
            return True
    return False


def collect_md():
    md = []
    for r, ds, fs in os.walk(ROOT):
        rel = r.replace(ROOT, '').replace(os.sep, '/').lstrip('/')
        parts = rel.split('/') if rel else []
        if is_skipped_dir(parts):
            ds[:] = []
            continue
        for f in fs:
            if f.endswith('.md'):
                md.append(os.path.join(r, f))
    return md


def wiki_eligible(fp):
    rel = fp.replace(ROOT, '').lstrip('/').replace(os.sep, '/')
    parts = rel.split('/')
    if is_skipped_dir(parts[:-1]) or parts[0] in SKIP_DIR_NAMES:
        return False
    if any(p.startswith('.') for p in parts):
        return False
    if os.path.basename(fp) in SKIP_FILE_NAMES:
        return False
    if 'daily' in parts:
        return False
    return True


def normalize(s):
    """NFC + 去尾部空格 + 去零宽——修 Windows 中文文件名字符规范化差异。"""
    import unicodedata
    s = unicodedata.normalize('NFC', s)
    s = s.replace('​', '').replace('​', '').replace('﻿', '')
    return s.strip()


def scan():
    md_files = collect_md()
    # 关键：用 normalize 处理 Windows NFC/NFD 差异
    LINK_RE = re.compile(r'\[\[([^]\n|#]+?)(?:#[^]\n|]+?)?(?:\|[^]\n]*?)?\]\]')
    all_targets = set()
    for fp in md_files:
        try:
            with open(fp, encoding='utf-8') as fh:
                c = fh.read()
        except Exception:
            continue
        for m in LINK_RE.finditer(c):
            t = normalize(m.group(1).strip())
            all_targets.add(t)
            if '/' in t:
                all_targets.add(normalize(t.rsplit('/', 1)[-1]))

    orphans = []
    for fp in md_files:
        if not wiki_eligible(fp):
            continue
        rel = fp.replace(ROOT, '').lstrip('/').replace(os.sep, '/')
        base = normalize(os.path.basename(fp).replace('.md', ''))
        if base not in all_targets:
            orphans.append(rel)

    def has_related(fp):
        try:
            with open(fp, encoding='utf-8') as fh:
                head = fh.read(2000)
        except Exception:
            return True
        if not head.startswith('---'):
            return False
        fm_end = head.find('---', 3)
        if fm_end == -1:
            return False
        return bool(re.search(r'^related:', head[3:fm_end], re.MULTILINE))

    missing = [fp.replace(ROOT, '').lstrip('/').replace(os.sep, '/')
               for fp in md_files if wiki_eligible(fp) and not has_related(fp)]

    now = time.time()
    stale = []
    TIME_TERMS = re.compile(r'(2026-07-0[1-3]|今日|昨天|上周|本月|最近一周|今天)')
    for fp in md_files:
        if not wiki_eligible(fp):
            continue
        try:
            age = int((now - os.path.getmtime(fp)) / 86400)
            if age > 90:
                with open(fp, encoding='utf-8') as fh:
                    if TIME_TERMS.search(fh.read()):
                        stale.append((fp.replace(ROOT, '').lstrip('/').replace(os.sep, '/'), age))
        except Exception:
            pass

    real_orphans = [o for o in orphans if '/已归档/' not in o]
    archive_orphans = [o for o in orphans if '/已归档/' in o]
    active_missing = [m for m in missing if '/已归档/' not in m]
    archive_missing = [m for m in missing if '/已归档/' in m]

    print(f'=== Lint 报告 — {time.strftime("%Y-%m-%d %H:%M")} ===')
    print(f'扫描 .md：{len(md_files)} | wiki-eligible：{sum(1 for fp in md_files if wiki_eligible(fp))}')
    print()
    print(f'--- ORPHANS 总计 {len(orphans)}（归档 {len(archive_orphans)} + 活跃 {len(real_orphans)}）---')
    if real_orphans:
        print('活跃区真问题：')
        by_r = Counter(o.split('/')[1] if '/' in o else o for o in real_orphans)
        for r, n in by_r.most_common():
            print(f'  [{n}] {r}/')
        for o in sorted(real_orphans):
            print(f'    {o}')
    print()
    print(f'--- MISSING related: 总计 {len(missing)}（归档 {len(archive_missing)} + 活跃 {len(active_missing)}）---')
    if active_missing:
        print('活跃区待补：')
        for r, n in Counter(m.split('/')[1] if '/' in m else m for m in active_missing).most_common():
            print(f'  [{n}] {r}/')
        for m in sorted(active_missing)[:30]:
            print(f'    {m}')
        if len(active_missing) > 30:
            print(f'    ... 还有 {len(active_missing) - 30} 个')
    print()
    print(f'--- STALE >90d + 时效断言 总计 {len(stale)} ---')
    for f, d in sorted(stale, key=lambda x: -x[1])[:15]:
        print(f'  {f} ({d}d)')

    return {
        'orphans_total': len(orphans),
        'orphans_active': len(real_orphans),
        'missing_total': len(missing),
        'missing_active': len(active_missing),
        'stale': len(stale),
    }


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--since', help='保留参数，暂未启用')
    ap.add_argument('--gate', action='store_true', help='退出码模式：活跃 issue > 0 时 exit 1（pre-commit 用）')
    args = ap.parse_args()
    summary = scan()
    active = summary['orphans_active'] + summary['missing_active'] + summary['stale']
    if args.gate:
        if active > 0:
            print(f'\n❌ pre-commit gate FAILED：活跃 issue = {active}')
            print(f'   orphans_active={summary["orphans_active"]} / missing_active={summary["missing_active"]} / stale={summary["stale"]}')
            print(f'   修法：(1) 补 related / 加 inbound link  (2) 移到 04-Archive  (3) git commit --no-verify（最后手段）')
            sys.exit(1)
        print(f'\n✅ pre-commit gate PASSED：活跃 issue = 0')
        sys.exit(0)