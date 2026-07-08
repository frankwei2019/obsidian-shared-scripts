"""Test lint.py frontmatter checks for 卡片/主题/视频."""
import sys
sys.path.insert(0, 'D:/obsidian-shared-scripts')
from lint import check_card_frontmatter, check_topic_frontmatter, check_video_frontmatter


def test_check_card_frontmatter_missing_id():
    fm = {'type': '卡片', 'claim': 'test'}
    issues = check_card_frontmatter(fm)
    assert any('id' in i for i in issues)


def test_check_card_frontmatter_valid():
    fm = {
        'type': '卡片',
        'id': 'a1b2c3d4e5f6',
        'claim': 'test',
        'sources': '[]',
        'confidence': '低',
    }
    issues = check_card_frontmatter(fm)
    assert issues == []


def test_check_card_frontmatter_invalid_confidence():
    fm = {'type': '卡片', 'id': 'a', 'claim': 'b', 'sources': '[]', 'confidence': 'low'}
    issues = check_card_frontmatter(fm)
    assert any('confidence' in i for i in issues)


def test_check_topic_frontmatter_missing_card_ids():
    fm = {'type': '主题', 'status': '草稿'}
    issues = check_topic_frontmatter(fm)
    assert any('card_ids' in i for i in issues)


def test_check_topic_frontmatter_valid():
    fm = {'type': '主题', 'card_ids': '["a1"]', 'status': '草稿'}
    issues = check_topic_frontmatter(fm)
    assert issues == []


def test_check_topic_frontmatter_invalid_status():
    fm = {'type': '主题', 'card_ids': '[]', 'status': 'draft'}
    issues = check_topic_frontmatter(fm)
    assert any('status' in i for i in issues)


def test_check_video_missing_nn():
    fm = {'type': '视频', 'title': 'test', 'status': '候选'}
    issues = check_video_frontmatter(fm)
    assert any('nn' in i for i in issues)


def test_check_video_valid():
    fm = {'type': '视频', 'nn': 'NN12', 'cards': '[]', 'status': '候选'}
    issues = check_video_frontmatter(fm)
    assert issues == []


def test_check_non_matching_type_returns_empty():
    """非 卡片/主题/视频 type 的 frontmatter 不被检查。"""
    assert check_card_frontmatter({'type': '主题'}) == []
    assert check_topic_frontmatter({'type': '卡片'}) == []
    assert check_video_frontmatter({'type': '卡片'}) == []
