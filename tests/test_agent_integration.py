from aegis.agent.core import AegisAgent


class FakeLLM:
    """Predictable test double; integration tests never call Ollama."""

    def __init__(self):
        self.calls = []

    def generate(self, messages):
        self.calls.append(messages)
        return "Test response."


def test_agent_extracts_persists_and_retrieves_explicit_fact(tmp_path):
    agent = AegisAgent(memory_path=str(tmp_path / "aegis.db"))
    fake_llm = FakeLLM()
    agent.llm = fake_llm

    assert agent.run("My favourite editor is VS Code.") == "Test response."
    assert agent.memory.search("editor")
    assert "favorite_editor: VS Code" in agent.memory.search("editor")
    assert agent.memory.get_all() == ["favorite_editor: VS Code"]

    assert agent.run("What editor do I prefer?") == "Test response."
    system_context = fake_llm.calls[1][0]
    assert system_context["role"] == "system"
    assert "favorite_editor: VS Code" in system_context["content"]


def test_explicit_preference_update_is_persisted_across_agent_restart(tmp_path):
    db_path = str(tmp_path / "aegis.db")
    first_agent = AegisAgent(memory_path=db_path)
    first_agent.llm = FakeLLM()

    first_agent.run("My favorite editor is VS Code.")
    first_agent.run("My favorite editor is PyCharm.")

    reopened_agent = AegisAgent(memory_path=db_path)
    reopened_agent.llm = FakeLLM()

    assert reopened_agent.memory.search("editor")
    assert "favorite_editor: PyCharm" in reopened_agent.memory.search("editor")
    assert "favorite_editor: VS Code" not in reopened_agent.memory.search("editor")


def test_last_explicit_preference_in_one_message_is_current(tmp_path):
    agent = AegisAgent(memory_path=str(tmp_path / "aegis.db"))
    agent.llm = FakeLLM()

    agent.run(
        "My favorite editor is VS Code. Actually, I prefer PyCharm for coding."
    )

    assert "favorite_editor: PyCharm" in agent.memory.search("editor")
    assert "favorite_editor: VS Code" not in agent.memory.search("editor")


def test_ordinary_questions_stay_in_session_history_not_long_term_memory(tmp_path):
    agent = AegisAgent(memory_path=str(tmp_path / "aegis.db"))
    agent.llm = FakeLLM()

    agent.run("Which editor should I use for coding?")

    assert agent.history[0] == {
        "role": "user",
        "content": "Which editor should I use for coding?",
    }
    assert agent.memory.get_all() == []


def test_agent_includes_retrieved_document_text_and_source_for_llm(tmp_path):
    agent = AegisAgent(memory_path=str(tmp_path / "aegis.db"))
    fake_llm = FakeLLM()
    agent.llm = fake_llm
    agent.documents.ingest_text(
        "setup.md",
        "Aegis uses Ollama to run language models locally.",
    )

    agent.run("How does Aegis run language models?")

    system_context = fake_llm.calls[0][0]
    assert system_context["role"] == "system"
    assert "[Source: setup.md]" in system_context["content"]
    assert "Ollama" in system_context["content"]
