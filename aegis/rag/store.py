import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from sklearn.feature_extraction.text import TfidfVectorizer


class DocumentStore:
    """Store local text chunks and retrieve them with TF-IDF similarity."""

    def __init__(self, db_path: str | Path = "data/aegis_documents.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.db_path)
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS document_chunks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source TEXT NOT NULL,
                    source_id TEXT NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    content TEXT NOT NULL,
                    UNIQUE(source_id, chunk_index)
                )
                """
            )

    @staticmethod
    def chunk_text(text: str, chunk_size: int = 800, overlap: int = 120) -> list[str]:
        if chunk_size <= 0:
            raise ValueError("chunk_size must be greater than zero")
        if overlap < 0 or overlap >= chunk_size:
            raise ValueError("overlap must be between zero and chunk_size")

        text = text.strip()
        if not text:
            return []

        chunks = []
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            if end < len(text):
                boundary = text.rfind(" ", start, end)
                if boundary > start + chunk_size // 2:
                    end = boundary

            chunks.append(text[start:end].strip())
            if end == len(text):
                break
            start = end - overlap

        return chunks

    def ingest_text(
        self,
        source: str,
        text: str,
        *,
        source_id: str | None = None,
        chunk_size: int = 800,
        overlap: int = 120,
    ) -> int:
        """Replace a source's chunks and return the number stored."""
        source = source.strip()
        if not source:
            raise ValueError("source must not be empty")

        chunks = self.chunk_text(text, chunk_size=chunk_size, overlap=overlap)
        if not chunks:
            raise ValueError("document text must not be empty")

        source_id = source_id or source
        with self._connect() as connection:
            connection.execute(
                "DELETE FROM document_chunks WHERE source_id = ?",
                (source_id,),
            )
            connection.executemany(
                """
                INSERT INTO document_chunks (source, source_id, chunk_index, content)
                VALUES (?, ?, ?, ?)
                """,
                [
                    (source, source_id, index, chunk)
                    for index, chunk in enumerate(chunks)
                ],
            )

        return len(chunks)

    def ingest_file(self, path: str | Path) -> int:
        path = Path(path)
        if path.suffix.casefold() not in {".txt", ".md"}:
            raise ValueError("Only .txt and .md files are supported")

        text = path.read_text(encoding="utf-8")
        return self.ingest_text(
            path.name,
            text,
            source_id=str(path.resolve()),
        )

    def search(self, query: str, limit: int = 3) -> list[dict[str, str | float]]:
        """Return the most relevant excerpts with source names and scores."""
        query = query.strip()
        if not query or limit <= 0:
            return []

        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT source, content
                FROM document_chunks
                ORDER BY id ASC
                """
            ).fetchall()

        if not rows:
            return []

        try:
            vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
            vectors = vectorizer.fit_transform([row[1] for row in rows] + [query])
        except ValueError:
            return []

        query_vector = vectors[-1]
        scores = (vectors[:-1] @ query_vector.T).toarray().ravel()
        ranked = sorted(
            enumerate(scores),
            key=lambda item: (-float(item[1]), item[0]),
        )

        results = []
        for row_index, score in ranked:
            if score <= 0:
                continue
            source, content = rows[row_index]
            results.append(
                {"source": source, "text": content, "score": float(score)}
            )
            if len(results) == limit:
                break

        return results
