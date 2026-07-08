"""Test verifier.py."""
import sys
sys.path.insert(0, 'D:/obsidian-shared-scripts')
from verifier import compute_confidence, should_promote_to_cards, parse_card_frontmatter


def test_confidence_zero_sources_is_low():
    assert compute_confidence([]) == '低'


def test_confidence_one_source_is_medium():
    assert compute_confidence(['https://example.com/1']) == '中'


def test_confidence_two_sources_is_high():
    assert compute_confidence(['https://example.com/1', 'https://example.com/2']) == '高'


def test_should_promote_high_confidence():
    assert should_promote_to_cards('高') is True
    assert should_promote_to_cards('中') is False
    assert should_promote_to_cards('低') is False


def test_parse_card_frontmatter_basic():
    text = """---
id: abc123
type: 卡片
claim: test claim
sources: []
confidence: 低
---

# test claim
"""
    fm = parse_card_frontmatter(text)
    assert fm['id'] == 'abc123'
    assert fm['type'] == '卡片'
    assert fm['claim'] == 'test claim'
    assert fm['confidence'] == '低'


def test_parse_card_frontmatter_missing():
    assert parse_card_frontmatter('no frontmatter') == {}
    assert parse_card_frontmatter('---\nbroken') == {}
