"""Code vault claim verifier — obsidian-shared-scripts/verifier.py

用法：
    python3 99-System/verifier.py <card_file>           # 验证单卡（dry-run）
    python3 99-System/verifier.py --batch <cards_dir>    # 批量验证

行为：
1. 读候选卡（frontmatter 含 claim）
2. 通过 exa MCP 跨 ≥2 源检索 claim
3. 计算 confidence：0 source = low, 1 = medium, 2+ = high
4. high confidence 卡进 卡片/；low/medium 进 待人工复核/
"""
import os, re, sys, argparse
from pathlib import Path

ROOT = os.environ.get('OBSIDIAN_ROOT') or os.getcwd()
CARDS_DIR = Path(ROOT) / '02-Areas' / 'AI应用' / '卡片'
PENDING_DIR = Path(ROOT) / '02-Areas' / 'AI应用' / '待人工复核'


def compute_confidence(sources: list) -> str:
    """低 (0) / 中 (1) / 高 (2+)."""
    n = len(sources)
    if n >= 2:
        return '高'
    if n == 1:
        return '中'
    return '低'


def should_promote_to_cards(confidence: str) -> bool:
    return confidence == '高'


def parse_card_frontmatter(text: str) -> dict:
    """Extract frontmatter from card markdown."""
    m = re.match(r'^---\n(.+?)\n---', text, re.DOTALL)
    if not m:
        return {}
    fm = {}
    for line in m.group(1).split('\n'):
        if ':' in line:
            k, v = line.split(':', 1)
            fm[k.strip()] = v.strip()
    return fm


def search_claim_via_exa(claim: str) -> list:
    """Search exa MCP for sources confirming claim. TODO: real exa integration."""
    return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('card_file', nargs='?', help='单卡文件路径')
    ap.add_argument('--batch', help='批量验证目录')
    args = ap.parse_args()

    if args.card_file:
        text = Path(args.card_file).read_text(encoding='utf-8')
        fm = parse_card_frontmatter(text)
        claim = fm.get('claim', '')
        sources = search_claim_via_exa(claim)
        conf = compute_confidence(sources)
        print(f'  claim: {claim[:60]}...')
        print(f'  sources: {len(sources)}')
        print(f'  confidence: {conf}')


if __name__ == '__main__':
    main()
