from aegis.evaluation.benchmark import BenchmarkRecord


def _rate(values: list[bool]) -> float | None:
    if not values:
        return None
    return sum(values) / len(values)


def summarize(records: list[BenchmarkRecord]) -> dict[str, dict[str, float | int | None]]:
    systems = sorted({record.system for record in records})
    summary = {}

    for system in systems:
        selected = [record for record in records if record.system == system]
        summary[system] = {
            "task_count": len(selected),
            "task_completion_rate": _rate([record.completed for record in selected]),
            "retrieval_task_count": sum(record.retrieval_correct is not None for record in selected),
            "retrieval_accuracy": _rate([
                record.retrieval_correct
                for record in selected
                if record.retrieval_correct is not None
            ]),
            "tool_task_count": sum(record.tool_selection_correct is not None for record in selected),
            "tool_selection_accuracy": _rate([
                record.tool_selection_correct
                for record in selected
                if record.tool_selection_correct is not None
            ]),
            "tool_execution_reliability": _rate([
                record.tool_execution_reliable
                for record in selected
                if record.tool_execution_reliable is not None
            ]),
        }

    return summary
