from prototype.api import config


def test_default_when_dimension_envs_are_unset(monkeypatch):
    monkeypatch.delenv("EMBEDDING_DIMENSIONS", raising=False)
    monkeypatch.delenv("EMBEDDING_DIM", raising=False)
    assert config.get_memory_settings().embedding_dim == 768


def test_default_when_dimensions_is_empty(monkeypatch):
    monkeypatch.setenv("EMBEDDING_DIMENSIONS", "")
    monkeypatch.delenv("EMBEDDING_DIM", raising=False)
    assert config.get_memory_settings().embedding_dim == 768


def test_explicit_768_dimension(monkeypatch):
    monkeypatch.setenv("EMBEDDING_DIMENSIONS", "768")
    assert config.get_memory_settings().embedding_dim == 768
