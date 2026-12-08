"""DATA_DIR redirects both SQLite and article files."""
import os
from pathlib import Path
import pytest
from paths import data_dir
import storage
import articles

@pytest.fixture
def tmp_data(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    # re-import so modules pick up the new path
    import importlib
    importlib.reload(storage)
    importlib.reload(articles)
    return tmp_path

def test_data_dir_creates_and_redirects(tmp_data):
    d = data_dir()
    assert d == tmp_data
    assert d.is_dir()

    storage.write_point("test", 1.0)
    assert (tmp_data / "metrics.db").exists()

    articles.save_articles([{"slug": "a"}])
    assert (tmp_data / "articles.json").exists()
    articles.save_pending({"d1": {"status": "ready"}})
    assert (tmp_data / "pending_articles.json").exists()
