import pytest

from aegis.tools.registry import ToolRegistry


def add(left, right):
    return left + right


@pytest.fixture
def registry():
    tools = ToolRegistry()
    tools.register(
        "add_numbers",
        add,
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
    return tools


def test_schemas_expose_registered_tool_to_model(registry):
    schema = registry.schemas()[0]["function"]

    assert schema["name"] == "add_numbers"
    assert schema["parameters"]["required"] == ["left", "right"]
    assert schema["parameters"]["additionalProperties"] is False


def test_execute_validates_and_calls_tool(registry):
    assert registry.execute("add_numbers", {"left": 2, "right": 3}) == {
        "ok": True,
        "result": 5,
    }


@pytest.mark.parametrize(
    ("name", "arguments", "message"),
    [
        ("unknown", {}, "Unknown tool"),
        ("add_numbers", {"left": 1}, "Missing required"),
        ("add_numbers", {"left": 1, "right": 2, "extra": 3}, "Unexpected"),
        ("add_numbers", {"left": True, "right": 2}, "must be integer"),
    ],
)
def test_execute_rejects_unknown_or_invalid_calls(registry, name, arguments, message):
    result = registry.execute(name, arguments)

    assert result["ok"] is False
    assert message in result["error"]


def test_register_rejects_invalid_schema():
    registry = ToolRegistry()

    with pytest.raises(ValueError, match="JSON object schema"):
        registry.register("bad", add, "Bad schema", {"type": "array"})


def test_register_rejects_duplicate_tool_name(registry):
    with pytest.raises(ValueError, match="already registered"):
        registry.register(
            "add_numbers",
            add,
            "Another add tool.",
            {
                "type": "object",
                "properties": {},
                "required": [],
            },
        )


def test_tool_exception_is_returned_as_an_error():
    registry = ToolRegistry()

    def fail():
        raise RuntimeError("offline")

    registry.register(
        "fail",
        fail,
        "A tool that fails.",
        {"type": "object", "properties": {}, "required": []},
    )

    assert registry.execute("fail", {}) == {
        "ok": False,
        "error": "RuntimeError: offline",
    }
