"""Code vault atomic card splitter — obsidian-shared-scripts/card_splitter.py

用法：
    python3 99-System/card_splitter.py <inbox_file>           # 拆分为候选卡片（dry-run，打印不写）
    python3 99-System/card_splitter.py <inbox_file> --commit   # 拆 + 写 卡片/ 目录

行为：
1. 读 Inbox 草稿
2. LLM 拆分为 N 张候选卡（每张：claim + sources 建议 + tags 建议）
3. dry-run 模式：打印到 stdout
4. --commit 模式：写 02-Areas/AI应用/卡片/<date>-<slug>.md
"""
import os, re, sys, json, argparse, datetime, hashlib
from pathlib import Path

ROOT = os.environ.get('OBSIDIAN_ROOT') or os.getcwd()
CARDS_DIR = Path(ROOT) / '02-Areas' / 'AI应用' / '卡片'
PENDING_DIR = Path(ROOT) / '02-Areas' / 'AI应用' / '待人工复核'


def slug_from_claim(claim: str) -> str:
    """Generate file-system-safe slug from claim text. ASCII alnum + Chinese, 60 char max."""
    s = claim.lower().strip()
    # 保留 ASCII 字母数字 + 中文字符，其他替换为 -
    s = re.sub(r'[^\w\s一-鿿-]', '-', s)
    s = re.sub(r'\s+', '-', s).strip('-')
    return s[:60]


def card_id(claim: str) -> str:
    """Stable UUID-like ID from claim hash."""
    return hashlib.sha1(claim.encode('utf-8')).hexdigest()[:12]


def split_cards(text: str) -> list:
    """Split text into candidate cards. Stub: returns 1 card (whole text as claim)."""
    claim = text.strip().split('\n')[0][:200]
    return [{
        'claim': claim,
        'sources': [],
        'tags': [],
        'confidence': 'low',
    }]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('inbox_file', help='Inbox 草稿路径')
    ap.add_argument('--commit', action='store_true', help='写到 卡片/（默认 dry-run）')
    args = ap.parse_args()

    text = Path(args.inbox_file).read_text(encoding='utf-8')
    cards = split_cards(text)

    if not args.commit:
        print(f'dry-run: {len(cards)} candidate cards')
        for c in cards:
            print(json.dumps(c, ensure_ascii=False, indent=2))
        return

    for c in cards:
        slug = slug_from_claim(c['claim'])
        date = datetime.date.today().isoformat()
        path = CARDS_DIR / f'{date}-{slug}.md'
        path.parent.mkdir(parents=True, exist_ok=True)
        # type/status/confidence 枚举值用中文（spec §六 命名约定 9）
        confidence_cn = {'low': '低', 'medium': '中', 'high': '高'}.get(c.get('confidence', 'low'), '低')
        sources_yaml = json.dumps(c.get('sources', []), ensure_ascii=False)
        tags_yaml = json.dumps(c.get('tags', []), ensure_ascii=False)
        fm = f"""---
id: {card_id(c['claim'])}
type: 卡片
claim: {c['claim']}
sources: {sources_yaml}
confidence: {confidence_cn}
tags: {tags_yaml}
created: {date}
last_updated: {date}
related: []
---

# {c['claim']}

## 证据
（来自 sources 引用）

## 反例/边界
（什么时候不成立）

## 相邻卡
（related 内链）
"""
        path.write_text(fm, encoding='utf-8')
        print(f'写入：{path.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
