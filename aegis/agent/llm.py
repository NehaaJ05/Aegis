from typing import Any, Mapping, Sequence
from ollama import chat

class LocalLLM:
    """Interface btw Aegis and local running Ollama model"""

    def __init__(self, model: str = "llama3:latest"):
        self.model = model
        self.last_tool_calls: list[dict[str, Any]] = []

    def generate(
        self,
        messages: Sequence[Mapping[str, Any]],
        tools: Sequence[Mapping[str, Any]] | None = None,
    ) -> str:
        """Generate text and retain any structured tool calls from Ollama."""
        self.last_tool_calls = []
        response = chat(
            model=self.model,
            messages=list(messages),
            tools=list(tools or []),
        )
        message = response["message"]
        self.last_tool_calls = [
            call.model_dump() if hasattr(call, "model_dump") else dict(call)
            for call in (message.get("tool_calls") or [])
        ]
        return message.get("content") or ""
