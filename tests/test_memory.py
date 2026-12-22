from aegis.memory.store import MemoryStore


def test_add_get_all_and_search_use_temporary_database(tmp_path):
    memory = MemoryStore(tmp_path / "memory.db")

    row_id = memory.add("I am studying computer science.")

    assert row_id > 0
    assert memory.get_all() == ["I am studying computer science."]
    assert memory.search("computer science") == ["I am studying computer science."]


def test_search_returns_no_results_for_short_terms_or_non_positive_limit(tmp_path):
    memory = MemoryStore(tmp_path / "memory.db")
    memory.add("I prefer VS Code for coding.")

    assert memory.search("I") == []
    assert memory.search("coding", limit=0) == []
    assert memory.search("coding", limit=-1) == []


def test_search_prioritizes_structured_memory_and_deduplicates(tmp_path):
    memory = MemoryStore(tmp_path / "memory.db")
    memory.add("My favourite editor is VS Code.")
    memory.remember("favorite_editor", "VS Code", category="preference")

    assert memory.search("editor", limit=5) == [
        "favorite_editor: VS Code",
        "My favourite editor is VS Code.",
    ]


def test_search_ranks_memories_matching_more_query_terms_first(tmp_path):
    memory = MemoryStore(tmp_path / "memory.db")
    memory.add("python database schema notes")
    memory.add("python notes")

    assert memory.search("python database") == [
        "python database schema notes",
        "python notes",
    ]


def test_memory_persists_after_store_is_reopened(tmp_path):
    db_path = tmp_path / "memory.db"
    first_store = MemoryStore(db_path)
    first_store.add("I study Data Science.")
    first_store.remember("field_of_study", "Data Science")

    reopened_store = MemoryStore(db_path)

    assert reopened_store.get_all() == [
        "I study Data Science.",
        "field_of_study: Data Science",
    ]
