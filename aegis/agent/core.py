from pathlib import Path
from typing import Callable
from aegis.memory.extractor import FactExtractor
from aegis.agent.llm import LocalLLM
from aegis.memory.store import MemoryStore
from aegis.rag.store import DocumentStore


class AegisAgent:
    """Core Aegis agent responsible for reasoning, memory, and tools."""

    def __init__(
        self,
        model: str = "llama3:latest",
        memory_path: str = "data/aegis.db",
        documents_path: str | None = None,
    ):
        self.llm = LocalLLM(model=model)
        self.memory = MemoryStore(memory_path)
        if documents_path is None:
            documents_path = str(Path(memory_path).with_name("aegis_documents.db"))
        self.documents = DocumentStore(documents_path)
        self.extractor = FactExtractor()
        self.tools: dict[str, Callable] = {}
        self.history: list[dict[str, str]] = []

    def register_tool(self, name: str, function: Callable) -> None:
        """Register a callable tool with the agent."""
        self.tools[name] = function

    def run(self, prompt: str) -> str:
        """Process a user request using conversation and persistent memory."""

        self.history.append(
            {
                "role": "user",
                "content": prompt,
            }
        )

        memories = self.memory.search(prompt)
        document_chunks = self.documents.search(prompt)

        context_messages = []

        if memories or document_chunks:
            context_sections = []

            if memories:
                memory_context = "\n".join(f"- {memory}" for memory in memories)
                context_sections.append(
                    "Relevant memories about the user:\n" + memory_context
                )

            if document_chunks:
                document_context = "\n\n".join(
                    f"[Source: {chunk['source']}]\n{chunk['text']}"
                    for chunk in document_chunks
                )
                context_sections.append(
                    "Relevant excerpts from local documents. Use these as evidence "
                    "and name the source in your answer:\n" + document_context
                )

            context_messages.append(
                {
                    "role": "system",
                    "content": (
                        "Use the following retrieved context when it is relevant. "
                        "Do not claim a document supports something unless its "
                        "excerpt does.\n\n"
                        + "\n\n".join(context_sections)
                    ),
                }
            )

        context_messages.extend(self.history)

        response = self.llm.generate(context_messages)

        self.history.append({"role": "assistant", "content": response})

        for fact in self.extractor.extract(prompt):
            self.memory.remember(
                key=fact["key"],
                value=fact["value"],
                category=fact["category"],
            )

        return response
