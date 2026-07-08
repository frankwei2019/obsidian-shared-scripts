"""Test lint.py cross-vault wikilink prefix check."""
import sys
sys.path.insert(0, 'D:/obsidian-shared-scripts')
from lint import check_cross_vault_wikilink


def test_check_cross_vault_idiom_ref_in_code_vault():
    body = '参考 [[02-Areas/成语故事/已发布/杯水车薪]] 的方法。'
    issues = check_cross_vault_wikilink(body, vault='code')
    assert any('idiom:' in i for i in issues)


def test_check_cross_vault_local_ref_ok():
    body = '参考 [[02-Areas/AI应用/方法论]] 本 vault 内容。'
    issues = check_cross_vault_wikilink(body, vault='code')
    assert issues == []


def test_check_cross_vault_explicit_prefix_ok():
    body = '参考 [[idiom:02-Areas/成语故事/已发布/杯水车薪]] 显式前缀。'
    issues = check_cross_vault_wikilink(body, vault='code')
    assert issues == []


def test_check_cross_vault_idiom_vault_not_checked():
    """idiom vault 不被强制要求 idiom: 前缀（它就是 idiom）。"""
    body = '参考 [[02-Areas/成语故事/已发布/杯水车薪]] 的方法。'
    issues = check_cross_vault_wikilink(body, vault='idiom')
    assert issues == []


def test_check_cross_vault_idiom_story_workshop():
    body = '见 [[02-Areas/AI应用/idiom-story-workshop]] 方法。'
    issues = check_cross_vault_wikilink(body, vault='code')
    assert any('idiom:' in i for i in issues)
