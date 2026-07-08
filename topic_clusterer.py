"""Code vault topic clusterer — obsidian-shared-scripts/topic_clusterer.py

用法：
    python3 99-System/topic_clusterer.py --batch          # 扫 卡片/ 聚类 → 写 主题/
    python3 99-System/topic_clusterer.py --batch --dry-run # 仅打印

行为：
1. 读 卡片/ 下所有 .md frontmatter
2. 按 tags 聚类（每个 tag → 1 个 topic）
3. 生成 主题/<tag>.md，frontmatter 含 card_ids
"""
import os, re, sys, argparse, datetime
from pathlib import Path
from collections import defaultdict

ROOT = os.environ.get('OBSIDIAN_ROOT') or os.getcwd()
CARDS_DIR = Path(ROOT) / '02-Areas' / 'AI应用' / '卡片'
TOPICS_DIR = Path(ROOT) / '02-Areas' / 'AI应用' / '主题'


def cluster_by_tag(cards: list) -> dict:
    """Group cards by tag. Returns {tag: [card_id, ...]}."""
    clusters = defaultdict(list)
    for c in cards:
        for tag in c.get('tags', []):
            clusters[tag].append(c['id'])
    return dict(clusters)


def build_topic_frontmatter(title: str, card_ids: list) -> str:
    date = datetime.date.today().isoformat()
    ids_yaml = json_dumps(card_ids)
    return f"""---
id: {title}
type: 主题
title: {title}
card_ids: {ids_yaml}
status: 草稿
created: {date}
last_updated: {date}
related: []
---
"""


def json_dumps(obj) -> str:
    import json
    return json.dumps(obj, ensure_ascii=False)


def collect_cards() -> list:
    cards = []
    if not CARDS_DIR.exists():
        return cards
    for md in CARDS_DIR.glob('*.md'):
        text = md.read_text(encoding='utf-8')
        m = re.match(r'^---\n(.+?)\n---', text, re.DOTALL)
        if not m:
            continue
        fm = {}
        for line in m.group(1).split('\n'):
            if ':' in line:
                k, v = line.split(':', 1)
                fm[k.strip()] = v.strip().strip('[]"\'')
        # 解析 tags 数组 (简单 split by comma)
        tags_str = fm.get('tags', '').strip('[]')
        tags = [t.strip().strip('"').strip("'") for t in tags_str.split(',') if t.strip()]
        cards.append({
            'id': fm.get('id', md.stem),
            'tags': tags,
        })
    return cards


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--batch', action='store_true', help='扫 卡片/ 聚类')
    ap.add_argument('--dry-run', action='store_true', help='仅打印，不写')
    args = ap.parse_args()

    if not args.batch:
        ap.error('需要 --batch')

    cards = collect_cards()
    clusters = cluster_by_tag(cards)

    for tag, ids in clusters.items():
        print(f'  {tag}: {len(ids)} cards')
        if not args.dry_run:
            TOPICS_DIR.mkdir(parents=True, exist_ok=True)
            path = TOPICS_DIR / f'{tag}.md'
            path.write_text(build_topic_frontmatter(tag, ids), encoding='utf-8')
            print(f'  写入：{path.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
