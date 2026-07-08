"""Test card_splitter.py."""
import sys
sys.path.insert(0, 'D:/obsidian-shared-scripts')
from card_splitter import slug_from_claim, card_id, split_cards


def test_slug_from_english_claim():
    s = slug_from_claim('Superpowers bootstrap is 3063 bytes')
    assert 'superpowers' in s
    assert 'bootstrap' in s
    assert '3063' in s


def test_slug_from_chinese_claim_keeps_chars():
    s = slug_from_claim('superpowers 减重调查')
    assert 'superpowers' in s
    assert '减重调查' in s


def test_slug_truncates_at_60_chars():
    long = 'a' * 200
    assert len(slug_from_claim(long)) <= 60


def test_slug_strips_unsafe_chars():
    s = slug_from_claim('what is AI?')
    assert '?' not in s
    s2 = slug_from_claim('* emphasis *')
    assert '*' not in s2


def test_card_id_is_stable_hash():
    id1 = card_id('test claim')
    id2 = card_id('test claim')
    id3 = card_id('different claim')
    assert id1 == id2
    assert id1 != id3
    assert len(id1) == 12


def test_split_cards_stub_returns_one_card():
    result = split_cards('This is a test claim.')
    assert isinstance(result, list)
    assert len(result) == 1
    assert result[0]['claim'].startswith('This is a test claim')
    assert result[0]['confidence'] == 'low'
