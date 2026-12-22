import re
from dataclasses import dataclass
from typing import Any, Callable


@dataclass
class RegisteredTool:
    name: str
    description: str
    parameters: dict[str, Any]
    function: Callable[..., Any]


class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, RegisteredTool] = {}

    def register(
        self,
        name: str,
        function: Callable[..., Any],
        description: str,
        parameters: dict[str, Any],
    ) -> None:
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", name):
            raise ValueError("Tool names may contain letters, numbers, _ and -")
        if not callable(function):
            raise TypeError("Tool function must be callable")
        if not description.strip():
            raise ValueError("Tool description must not be empty")
        if name in self._tools:
            raise ValueError(f"Tool '{name}' is already registered")

        properties = parameters.get("properties", {})
        required = parameters.get("required", [])
        if parameters.get("type") != "object" or not isinstance(properties, dict):
            raise ValueError("Tool parameters must be a JSON object schema")
        if not isinstance(required, list) or any(key not in properties for key in required):
            raise ValueError("Required tool arguments must be listed in properties")
        for property_schema in properties.values():
            if property_schema.get("type") not in {
                "string", "integer", "number", "boolean"
            }:
                raise ValueError("Tool arguments must use a supported JSON type")

        schema = {
            "type": "object",
            "properties": properties,
            "required": required,
            "additionalProperties": False,
        }
        self._tools[name] = RegisteredTool(name, description, schema, function)

    def schemas(self) -> list[dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.parameters,
                },
            }
            for tool in self._tools.values()
        ]

    def execute(self, name: str, arguments: Any) -> dict[str, Any]:
        tool = self._tools.get(name)
        if tool is None:
            return {"ok": False, "error": f"Unknown tool: {name}"}
        if not isinstance(arguments, dict):
            return {"ok": False, "error": "Tool arguments must be an object"}

        properties = tool.parameters["properties"]
        required = tool.parameters["required"]
        missing = [key for key in required if key not in arguments]
        unexpected = [key for key in arguments if key not in properties]
        if missing:
            return {"ok": False, "error": f"Missing required arguments: {', '.join(missing)}"}
        if unexpected:
            return {"ok": False, "error": f"Unexpected arguments: {', '.join(unexpected)}"}

        for key, value in arguments.items():
            expected_type = properties[key]["type"]
            valid = {
                "string": lambda item: isinstance(item, str),
                "integer": lambda item: isinstance(item, int) and not isinstance(item, bool),
                "number": lambda item: isinstance(item, (int, float)) and not isinstance(item, bool),
                "boolean": lambda item: isinstance(item, bool),
            }[expected_type](value)
            if not valid:
                return {
                    "ok": False,
                    "error": f"Argument '{key}' must be {expected_type}",
                }

            allowed = properties[key].get("enum")
            if allowed is not None and value not in allowed:
                return {
                    "ok": False,
                    "error": f"Argument '{key}' must be one of: {', '.join(map(str, allowed))}",
                }

        try:
            return {"ok": True, "result": tool.function(**arguments)}
        except Exception as error:
            return {"ok": False, "error": f"{type(error).__name__}: {error}"}
