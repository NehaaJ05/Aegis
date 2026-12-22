import pytest

from aegis.memory.store import MemoryStore


def test_remember_updates_existing_key_instead_of_duplicating_it(tmp_path):
    memory = MemoryStore(tmp_path / "memory.db")
    memory.remember("favorite_editor", "VS Code", category="preference")
    memory.remember(" Favorite_Editor ", "PyCharm", category="Preference")

    assert memory.search("editor") == ["favorite_editor: PyCharm"]
    assert memory.get_all() == ["favorite_editor: PyCharm"]


def test_forget_removes_structured_memory_and_reports_result(tmp_path):
    memory = MemoryStore(tmp_path / "memory.db")
    memory.remember("favorite_editor", "VS Code", category="preference")

    assert memory.forget(" FAVORITE_EDITOR ") is True
    assert memory.forget("favorite_editor") is False
    assert memory.get_all() == []


@pytest.mark.parametrize(
    ("key", "value", "category"),
    [
        ("", "value", "fact"),
        ("key", "", "fact"),
        ("key", "value", ""),
        ("   ", "value", "fact"),
    ],
)
def test_remember_rejects_empty_fields(tmp_path, key, value, category):
    memory = MemoryStore(tmp_path / "memory.db")

    with pytest.raises(ValueError, match="must not be empty"):
        memory.remember(key, value, category)
