from aegis.agent.core import AegisAgent


class FakeLLM:
    """Predictable test double; integration tests never call Ollama."""

    def __init__(self):
        self.calls = []
        self.last_tool_calls = []

    def generate(self, messages, tools=None):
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


def test_agent_executes_tool_and_returns_result_to_llm(tmp_path):
    class ToolCallingLLM(FakeLLM):
        def generate(self, messages, tools=None):
            self.calls.append(messages)
            if len(self.calls) == 1:
                self.last_tool_calls = [
                    {
                        "function": {
                            "name": "add_numbers",
                            "arguments": {"left": 2, "right": 3},
                        }
                    }
                ]
                return ""

            self.last_tool_calls = []
            return "The result is 5."

    agent = AegisAgent(memory_path=str(tmp_path / "aegis.db"))
    fake_llm = ToolCallingLLM()
    agent.llm = fake_llm
    agent.register_tool(
        "add_numbers",
        lambda left, right: left + right,
        "Add two numbers.",
        {
            "type": "object",
            "properties": {
                "left": {"type": "integer"},
                "right": {"type": "integer"},
            },
            "required": ["left", "right"],
        },
    )

    response = agent.run("Add 2 and 3.")

    assert response == "The result is 5."
    assert fake_llm.calls[0][0]["role"] == "user"
    assert fake_llm.calls[1][-1]["role"] == "tool"
    assert '"result": 5' in fake_llm.calls[1][-1]["content"]


def test_agent_has_a_registered_task_tool(tmp_path):
    class TaskCallingLLM(FakeLLM):
        def generate(self, messages, tools=None):
            self.calls.append(messages)
            self.offered_tools = tools
            if len(self.calls) == 1:
                self.last_tool_calls = [
                    {
                        "function": {
                            "name": "add_task",
                            "arguments": {"title": "Submit the project report"},
                        }
                    }
                ]
                return ""
            self.last_tool_calls = []
            return "I added that task."

    agent = AegisAgent(memory_path=str(tmp_path / "aegis.db"))
    fake_llm = TaskCallingLLM()
    agent.llm = fake_llm

    answer = agent.run("Remember to submit the project report.")

    assert answer == "I added that task."
    assert agent.tasks.list()[0]["title"] == "Submit the project report"
    tool_names = [item["function"]["name"] for item in fake_llm.offered_tools]
    assert "add_task" in tool_names
    assert "list_tasks" in tool_names
    assert "complete_task" in tool_names


def test_web_search_is_opt_in(tmp_path):
    local_agent = AegisAgent(memory_path=str(tmp_path / "local.db"))
    web_agent = AegisAgent(
        memory_path=str(tmp_path / "web.db"),
        enable_web_search=True,
    )

    local_tool_names = [tool["function"]["name"] for tool in local_agent.tools.schemas()]
    web_tool_names = [tool["function"]["name"] for tool in web_agent.tools.schemas()]

    assert "web_search" not in local_tool_names
    assert "web_search" in web_tool_names


def test_web_search_tool_returns_mocked_results_to_llm(tmp_path, monkeypatch):
    from aegis.tools import web_search as search_module

    class WebCallingLLM(FakeLLM):
        def generate(self, messages, tools=None):
            self.calls.append(messages)
            if len(self.calls) == 1:
                self.last_tool_calls = [
                    {
                        "function": {
                            "name": "web_search",
                            "arguments": {"query": "Aegis project", "max_results": 2},
                        }
                    }
                ]
                return ""
            self.last_tool_calls = []
            return "The result refers to the Aegis project."

    class FakeResponse:
        text = """
        <a class="result__a" href="https://example.test/aegis">Aegis project</a>
        <a class="result__snippet">A local assistant project.</a>
        """

        def raise_for_status(self):
            return None

    requests_made = []

    def fake_get(*args, **kwargs):
        requests_made.append((args, kwargs))
        return FakeResponse()

    monkeypatch.setattr(search_module.requests, "get", fake_get)
    agent = AegisAgent(
        memory_path=str(tmp_path / "aegis.db"),
        enable_web_search=True,
    )
    fake_llm = WebCallingLLM()
    agent.llm = fake_llm

    answer = agent.run("Search the web for the Aegis project.")

    assert answer == "The result refers to the Aegis project."
    assert len(requests_made) == 1
    assert '"title": "Aegis project"' in fake_llm.calls[1][-1]["content"]
