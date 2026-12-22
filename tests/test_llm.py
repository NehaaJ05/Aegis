from aegis.agent import llm as llm_module
from aegis.agent.llm import LocalLLM


def test_generate_passes_tools_to_ollama_and_keeps_tool_calls(monkeypatch):
    tool_definition = {
        "type": "function",
        "function": {
            "name": "add_numbers",
            "description": "Add two integers.",
            "parameters": {"type": "object", "properties": {}},
        },
    }
    tool_call = {
        "function": {
            "name": "add_numbers",
            "arguments": {"left": 2, "right": 3},
        }
    }
    captured = {}

    def fake_chat(**kwargs):
        captured.update(kwargs)
        return {
            "message": {
                "content": "",
                "tool_calls": [tool_call],
            }
        }

    monkeypatch.setattr(llm_module, "chat", fake_chat)
    model = LocalLLM(model="test-model")

    response = model.generate(
        [{"role": "user", "content": "Add 2 and 3."}],
        tools=[tool_definition],
    )

    assert response == ""
    assert captured["tools"] == [tool_definition]
    assert model.last_tool_calls == [tool_call]
