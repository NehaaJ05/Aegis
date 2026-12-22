from pathlib import Path

import pytest

from aegis.rag.store import DocumentStore


def test_chunk_text_splits_long_text_with_overlap():
    text = "alpha " * 120

    chunks = DocumentStore.chunk_text(text, chunk_size=100, overlap=20)

    assert len(chunks) > 1
    assert all(len(chunk) <= 100 for chunk in chunks)
    assert chunks[0][-10:] in chunks[1]


@pytest.mark.parametrize(
    ("chunk_size", "overlap"),
    [(0, 0), (10, -1), (10, 10)],
)
def test_chunk_text_rejects_invalid_sizes(chunk_size, overlap):
    with pytest.raises(ValueError):
        DocumentStore.chunk_text("some text", chunk_size, overlap)


def test_ingest_and_search_returns_relevant_source_excerpt(tmp_path):
    documents = DocumentStore(tmp_path / "documents.db")
    documents.ingest_text(
        "handbook.md",
        "Aegis runs inference locally with Ollama. User prompts stay on-device.",
    )
    documents.ingest_text(
        "recipes.txt",
        "Mix flour, water and yeast, then leave the dough to rise.",
    )

    results = documents.search("Where does Aegis run inference?", limit=2)

    assert results[0]["source"] == "handbook.md"
    assert "Ollama" in results[0]["text"]
    assert results[0]["score"] > 0


def test_reingesting_source_replaces_its_old_chunks(tmp_path):
    documents = DocumentStore(tmp_path / "documents.db")
    documents.ingest_text("notes.md", "Old policy about remote inference.")
    documents.ingest_text("notes.md", "New policy about local inference.")

    assert documents.search("remote") == []
    results = documents.search("local inference")
    assert len(results) == 1
    assert "New policy" in results[0]["text"]


def test_ingest_file_accepts_markdown_and_rejects_other_formats(tmp_path):
    documents = DocumentStore(tmp_path / "documents.db")
    markdown = tmp_path / "guide.md"
    markdown.write_text("Use local inference for private tasks.", encoding="utf-8")

    assert documents.ingest_file(markdown) == 1
    assert documents.search("private tasks")[0]["source"] == "guide.md"

    pdf_path = Path(tmp_path / "guide.pdf")
    pdf_path.write_bytes(b"not parsed here")
    with pytest.raises(ValueError, match="Only .txt and .md"):
        documents.ingest_file(pdf_path)
