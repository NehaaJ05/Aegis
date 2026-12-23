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

Web search is optional and disabled by default. Enable it when you want Aegis
to search external sources:

```powershell
python scripts/run_aegis.py --web-search
```

This sends the search query to DuckDuckGo. Aegis returns titles, URLs and
snippets to the model; it does not open result pages or download files.
The parser uses DuckDuckGo's HTML results page, so a provider markup change may
require an update. Network timeouts and HTTP errors are returned as tool errors.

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

## Register a tool

Tools need a description and a JSON object schema. Aegis sends those details to
the model, checks the returned arguments, runs the Python function, and gives
the result back to the model.

```python
agent.register_tool(
    "add_numbers",
    lambda left, right: left + right,
    "Add two integers.",
    {
        "type": "object",
        "properties": {
            "left": {"type": "integer"},
            "right": {"type": "integer"},
        },
        "required": ["left", "right"],
    },
)
```

Tool handlers run as ordinary local Python functions. They should be small and
should not perform actions the user has not authorized.

Aegis also includes three task tools: `add_task`, `list_tasks` and
`complete_task`. Tasks are saved separately in `data/aegis_tasks.db` and remain
available after Aegis restarts.

## Run the evaluation benchmark

The benchmark uses the same 30 prompts for a base Ollama model and Aegis. It
includes memory, document and calculator tasks. To run it:

```powershell
python scripts/run_benchmark.py --model llama3:latest
```

The JSON report contains every response, failures, model name and separate
completion, retrieval, tool-selection and tool-execution metrics. The tasks use
synthetic data, and answer completion is checked with expected terms. Run the
benchmark before reporting results; the repository does not include fabricated
model scores.
