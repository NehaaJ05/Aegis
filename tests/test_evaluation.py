from aegis.evaluation.benchmark import SystemOutput, run_benchmark, score_output
from aegis.evaluation.datasets import EVALUATION_TASKS, EvaluationTask
from aegis.evaluation.metrics import summarize


def test_dataset_has_thirty_unique_tasks_in_three_categories():
    ids = [task.task_id for task in EVALUATION_TASKS]
    categories = {task.category for task in EVALUATION_TASKS}

    assert len(ids) == 30
    assert len(set(ids)) == 30
    assert categories == {"memory", "document", "tool"}
    assert sum(task.category == "memory" for task in EVALUATION_TASKS) == 10
    assert sum(task.category == "document" for task in EVALUATION_TASKS) == 10
    assert sum(task.category == "tool" for task in EVALUATION_TASKS) == 10


def test_score_checks_answer_retrieval_and_tool_behavior():
    task = EvaluationTask(
        task_id="test-1",
        category="tool",
        prompt="Calculate it",
        expected_terms=("42",),
        expected_source="answer.md",
        expected_tool="calculate",
    )

    record = score_output(
        "aegis",
        task,
        SystemOutput(
            answer="The answer is 42.",
            retrieved_sources=("answer.md",),
            tool_names=("calculate",),
            tool_execution_success=True,
        ),
    )

    assert record.completed is True
    assert record.retrieval_correct is True
    assert record.tool_selection_correct is True
    assert record.tool_execution_reliable is True


def test_runner_uses_same_task_for_each_system_and_records_failures():
    task = EvaluationTask(
        task_id="test-2",
        category="memory",
        prompt="What is saved?",
        expected_terms=("blue",),
        expected_memory_key="color",
    )
    seen = []

    def baseline(received_task):
        seen.append(("baseline", received_task.task_id))
        return SystemOutput(answer="The color is blue.", model="test-model")

    def failed_system(received_task):
        seen.append(("aegis", received_task.task_id))
        raise RuntimeError("model unavailable")

    records = run_benchmark(
        (task,),
        {"baseline": baseline, "aegis": failed_system},
    )

    assert seen == [("baseline", "test-2"), ("aegis", "test-2")]
    assert records[0].completed is True
    assert records[1].completed is False
    assert "model unavailable" in records[1].error


def test_metrics_use_only_applicable_tasks():
    task = EvaluationTask(
        task_id="test-3",
        category="tool",
        prompt="Add numbers",
        expected_terms=("5",),
        expected_tool="calculate",
    )
    record = score_output(
        "aegis",
        task,
        SystemOutput(
            answer="5",
            tool_names=("calculate",),
            tool_execution_success=True,
        ),
    )

    metrics = summarize([record])["aegis"]

    assert metrics["task_completion_rate"] == 1.0
    assert metrics["retrieval_task_count"] == 0
    assert metrics["retrieval_accuracy"] is None
    assert metrics["tool_selection_accuracy"] == 1.0
    assert metrics["tool_execution_reliability"] == 1.0
