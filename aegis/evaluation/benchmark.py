from dataclasses import asdict, dataclass
from typing import Callable

from aegis.evaluation.datasets import EvaluationTask


@dataclass
class SystemOutput:
    answer: str = ""
    model: str = "unknown"
    retrieved_memory_keys: tuple[str, ...] = ()
    retrieved_sources: tuple[str, ...] = ()
    tool_names: tuple[str, ...] = ()
    tool_execution_success: bool | None = None
    duration_ms: float = 0.0
    error: str | None = None


@dataclass
class BenchmarkRecord:
    system: str
    task_id: str
    category: str
    model: str
    answer: str
    completed: bool
    retrieval_correct: bool | None
    tool_selection_correct: bool | None
    tool_execution_reliable: bool | None
    duration_ms: float
    error: str | None = None


def score_output(system: str, task: EvaluationTask, output: SystemOutput) -> BenchmarkRecord:
    answer = output.answer.casefold()
    completed = bool(answer) and all(term.casefold() in answer for term in task.expected_terms)

    retrieval_correct = None
    if task.expected_memory_key is not None:
        retrieval_correct = task.expected_memory_key in output.retrieved_memory_keys
    elif task.expected_source is not None:
        retrieval_correct = task.expected_source in output.retrieved_sources

    tool_selection_correct = None
    tool_execution_reliable = None
    if task.expected_tool is not None:
        tool_selection_correct = task.expected_tool in output.tool_names
        tool_execution_reliable = output.tool_execution_success is True

    if output.error:
        completed = False
        if retrieval_correct is not None:
            retrieval_correct = False
        if tool_selection_correct is not None:
            tool_selection_correct = False
        if tool_execution_reliable is not None:
            tool_execution_reliable = False

    return BenchmarkRecord(
        system=system,
        task_id=task.task_id,
        category=task.category,
        model=output.model,
        answer=output.answer,
        completed=completed,
        retrieval_correct=retrieval_correct,
        tool_selection_correct=tool_selection_correct,
        tool_execution_reliable=tool_execution_reliable,
        duration_ms=output.duration_ms,
        error=output.error,
    )


def run_benchmark(
    tasks: tuple[EvaluationTask, ...],
    systems: dict[str, Callable[[EvaluationTask], SystemOutput]],
) -> list[BenchmarkRecord]:
    """Run every system against the same task sequence and keep all outcomes."""
    records = []
    for task in tasks:
        for system_name, run_task in systems.items():
            try:
                output = run_task(task)
            except Exception as error:
                output = SystemOutput(error=f"{type(error).__name__}: {error}")
            records.append(score_output(system_name, task, output))
    return records


def records_as_dicts(records: list[BenchmarkRecord]) -> list[dict]:
    return [asdict(record) for record in records]
