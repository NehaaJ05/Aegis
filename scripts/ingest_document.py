import argparse
from pathlib import Path

from aegis.rag.store import DocumentStore


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Add a local text or Markdown file to Aegis document search."
    )
    parser.add_argument("path", type=Path, help="Path to a .txt or .md file")
    args = parser.parse_args()

    documents = DocumentStore()
    chunk_count = documents.ingest_file(args.path)
    print(f"Added {chunk_count} chunks from {args.path.name}.")


if __name__ == "__main__":
    main()
