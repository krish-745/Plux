from prototype.api import admin_turns as t


def test_clean_hides_keys_and_env_values():
    out = t._clean({"api_key": "abc", "keywords": "gradient", "n": {"Authorization": "Bearer abcdefgh12"},
                    "text": "use sk-abcdefghij1234 now", "ok": [1, "fine"]})
    assert out["api_key"] == "[hidden]" and out["keywords"] == "gradient"
    assert out["n"]["Authorization"] == "[hidden]"
    assert "sk-abcdefghij" not in out["text"] and out["ok"] == [1, "fine"]
