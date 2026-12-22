# Aegis

A local assistant built with Python, Ollama and SQLite. Aegis keeps the active
conversation in memory, saves explicitly stated facts between runs, and can
retrieve relevant excerpts from local text and Markdown documents.

## Run the assistant

Use Python 3.12 and install the project requirements. Ollama must be running
with the default `llama3:latest` model available.

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python scripts/run_aegis.py
```

## Add a document

The first document search version supports UTF-8 `.txt` and `.md` files. Add a
file with:

```powershell
python scripts/ingest_document.py .\data\documents\notes.md
```

Aegis splits the file into overlapping chunks and stores them in
`data/aegis_documents.db`. When a question matches a chunk, that excerpt and
the source filename are sent to Ollama as context. Search currently uses local
TF-IDF word matching, so it does not understand synonyms. No document text is
sent to an embedding service.

The document database contains local document text. Keep it out of Git along
with `data/aegis.db` and other personal data.
