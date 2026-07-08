"""Test OBSIDIAN_ROOT env var support for lint.py."""
import os, sys
sys.path.insert(0, 'D:/obsidian-shared-scripts')


def _reload_lint():
    if 'lint' in sys.modules:
        del sys.modules['lint']
    import lint
    return lint


def test_lint_root_uses_env_var(monkeypatch, tmp_path):
    monkeypatch.setenv('OBSIDIAN_ROOT', str(tmp_path))
    lint = _reload_lint()
    assert lint.ROOT == str(tmp_path)
