"""Test topic_clusterer.py."""
import sys
sys.path.insert(0, 'D:/obsidian-shared-scripts')
from topic_clusterer import cluster_by_tag, build_topic_frontmatter


def test_cluster_by_tag_groups_cards():
    cards = [
        {'id': 'a1', 'tags': ['superpowers']},
        {'id': 'a2', 'tags': ['superpowers', 'v6']},
        {'id': 'b1', 'tags': ['seedance']},
    ]
    clusters = cluster_by_tag(cards)
    assert 'superpowers' in clusters
    assert len(clusters['superpowers']) == 2
    assert 'seedance' in clusters
    assert len(clusters['seedance']) == 1


def test_cluster_skips_cards_without_tags():
    cards = [{'id': 'a1', 'tags': []}]
    clusters = cluster_by_tag(cards)
    assert clusters == {}


def test_build_topic_frontmatter_chinese_values():
    fm = build_topic_frontmatter('superpowers-减重', ['a1', 'a2'])
    assert 'type: 主题' in fm
    assert 'superpowers-减重' in fm
    assert 'a1' in fm and 'a2' in fm
    assert 'status: 草稿' in fm
