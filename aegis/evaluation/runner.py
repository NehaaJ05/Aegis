import json
import time
from tempfile import TemporaryDirectory

from aegis.agent.core import AegisAgent
from aegis.agent.llm import LocalLLM
from aegis.evaluation.benchmark import SystemOutput, run_benchmark
from aegis.evaluation.datasets import EVALUATION_TASKS, EvaluationTask


def _calculate(operation: str, left: float, right: float) -> float:
    if operation == "add":
        return left + right
    if operation == "subtract":
        return left - right
    if operation == "multiply":
        return left * right
    if operation == "divide":
        if right == 0:
            raise ValueError("Cannot divide by zero")
        return left / right
    raise ValueError(f"Unknown operation: {operation}")


def _tool_calls(agent: AegisAgent) -> tuple[str, ...]:
    names = []
    for message in agent.history:
        for call in message.get("tool_calls", []):
            function = call.get("function", call)
            if function.get("name"):
                names.append(function["name"])
    return tuple(names)


def run_baseline(task: EvaluationTask, model: str) -> SystemOutput:
    started = time.perf_counter()
    try:
        answer = LocalLLM(model=model).generate(
            [{"role": "user", "content": task.prompt}]
        )
        return SystemOutput(
            answer=answer,
            model=model,
            tool_execution_success=False if task.expected_tool else None,
            duration_ms=(time.perf_counter() - started) * 1000,
        )
    except Exception as error:
        return SystemOutput(
            model=model,
            tool_execution_success=False if task.expected_tool else None,
            duration_ms=(time.perf_counter() - started) * 1000,
            error=f"{type(error).__name__}: {error}",
        )


def run_aegis(task: EvaluationTask, model: str) -> SystemOutput:
    started = time.perf_counter()
    try:
        with TemporaryDirectory() as temp_dir:
            agent = AegisAgent(
                model=model,
                memory_path=f"{temp_dir}/memory.db",
                documents_path=f"{temp_dir}/documents.db",
            )

            if task.memory_fact is not None:
                agent.memory.remember(*task.memory_fact)
            if task.document is not None:
                agent.documents.ingest_text(*task.document)

            agent.register_tool(
                "calculate",
                _calculate,
                "Perform addition, subtraction, multiplication or division.",
                {
                    "type": "object",
                    "properties": {
                        "operation": {
                            "type": "string",
                            "enum": ["add", "subtract", "multiply", "divide"],
                        },
                        "left": {"type": "number"},
                        "right": {"type": "number"},
                    },
                    "required": ["operation", "left", "right"],
                },
            )

            retrieved_memory_keys = tuple(
                item.split(":", 1)[0]
                for item in agent.memory.search(task.prompt)
                if ":" in item
            )
            retrieved_sources = tuple(
                chunk["source"] for chunk in agent.documents.search(task.prompt)
            )
            answer = agent.run(task.prompt)
            tool_names = _tool_calls(agent)
            execution_success = None

            if task.expected_tool is not None:
                execution_success = False
                for message in agent.history:
                    if message.get("role") != "tool":
                        continue
                    if message.get("tool_name") != task.expected_tool:
                        continue
                    result = json.loads(message["content"])
                    execution_success = execution_success or result.get("ok") is True

            return SystemOutput(
                answer=answer,
                model=model,
                retrieved_memory_keys=retrieved_memory_keys,
                retrieved_sources=retrieved_sources,
                tool_names=tool_names,
                tool_execution_success=execution_success,
                duration_ms=(time.perf_counter() - started) * 1000,
            )
    except Exception as error:
        return SystemOutput(
            model=model,
            tool_execution_success=False if task.expected_tool else None,
            duration_ms=(time.perf_counter() - started) * 1000,
            error=f"{type(error).__name__}: {error}",
        )


def run_local_benchmark(model: str):
    systems = {
        "baseline": lambda task: run_baseline(task, model),
        "aegis": lambda task: run_aegis(task, model),
    }
    return run_benchmark(EVALUATION_TASKS, systems)
