"""Test OBSIDIAN_ROOT env var support for ingest.py.

ROOT is module-level constant evaluated at import time.
Tests must (1) set env var / chdir, then (2) reload module.
"""
import os, sys
sys.path.insert(0, 'D:/obsidian-shared-scripts')


def _reload_ingest():
    """Force re-import so module-level ROOT re-evaluates."""
    if 'ingest' in sys.modules:
        del sys.modules['ingest']
    import ingest
    return ingest


def test_root_falls_back_to_cwd(monkeypatch, tmp_path):
    monkeypatch.delenv('OBSIDIAN_ROOT', raising=False)
    monkeypatch.chdir(tmp_path)
    ingest = _reload_ingest()
    assert ingest.ROOT == str(tmp_path)


def test_root_uses_env_var(monkeypatch, tmp_path):
    monkeypatch.setenv('OBSIDIAN_ROOT', str(tmp_path))
    ingest = _reload_ingest()
    assert ingest.ROOT == str(tmp_path)
