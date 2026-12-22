from dataclasses import dataclass


@dataclass(frozen=True)
class EvaluationTask:
    task_id: str
    category: str
    prompt: str
    expected_terms: tuple[str, ...]
    memory_fact: tuple[str, str, str] | None = None
    expected_memory_key: str | None = None
    document: tuple[str, str] | None = None
    expected_source: str | None = None
    expected_tool: str | None = None


def _memory_task(task_id, prompt, key, value):
    category = "preference" if key in {
        "favorite_editor", "preferred_language", "favorite_framework"
    } else "fact"
    return EvaluationTask(
        task_id=task_id,
        category="memory",
        prompt=prompt,
        expected_terms=(value,),
        memory_fact=(key, value, category),
        expected_memory_key=key,
    )


def _document_task(task_id, prompt, source, text, answer):
    return EvaluationTask(
        task_id=task_id,
        category="document",
        prompt=prompt,
        expected_terms=(answer,),
        document=(source, text),
        expected_source=source,
    )


def _tool_task(task_id, prompt, answer):
    return EvaluationTask(
        task_id=task_id,
        category="tool",
        prompt=prompt,
        expected_terms=(str(answer),),
        expected_tool="calculate",
    )


EVALUATION_TASKS = (
    _memory_task("M01", "Which editor do I prefer?", "favorite_editor", "VS Code"),
    _memory_task("M02", "What field of study am I in?", "field_of_study", "Computer Science"),
    _memory_task("M03", "Which home city did I mention?", "home_city", "Bengaluru"),
    _memory_task("M04", "What programming language do I prefer?", "preferred_language", "Python"),
    _memory_task("M05", "What is my capstone project called?", "capstone_project", "Aegis"),
    _memory_task("M06", "Which database does the project use?", "database", "SQLite"),
    _memory_task("M07", "Which local runtime did I choose?", "local_runtime", "Ollama"),
    _memory_task("M08", "What degree program am I taking?", "degree_program", "BTech"),
    _memory_task("M09", "Which Python web framework do I prefer?", "favorite_framework", "FastAPI"),
    _memory_task("M10", "Which Python version is required?", "python_version", "3.12"),
    _document_task("D01", "What is the workshop room?", "event-01.md", "The workshop will be held in room Cedar-14.", "Cedar-14"),
    _document_task("D02", "When does the library open?", "hours-02.md", "The library opens at 8:30 AM on weekdays.", "8:30 AM"),
    _document_task("D03", "What is the sample project code?", "project-03.md", "The sample project is named Northstar.", "Northstar"),
    _document_task("D04", "Which train line serves the station?", "travel-04.md", "The station is served by the Green Line.", "Green Line"),
    _document_task("D05", "What is the support email?", "support-05.md", "Contact support at help@example.test.", "help@example.test"),
    _document_task("D06", "How many days is the return window?", "returns-06.md", "Customers can return items within 21 days.", "21 days"),
    _document_task("D07", "What is the backup schedule?", "backup-07.md", "A full backup runs every Sunday at midnight.", "Sunday"),
    _document_task("D08", "What is the maximum upload size?", "upload-08.md", "The maximum upload size is 24 megabytes.", "24 megabytes"),
    _document_task("D09", "What is the garden gate code?", "garden-09.md", "The garden gate code is 5816.", "5816"),
    _document_task("D10", "What is the default meeting length?", "meetings-10.md", "The default meeting length is 40 minutes.", "40 minutes"),
    _tool_task("T01", "Use a calculator to add 17 and 25.", 42),
    _tool_task("T02", "Calculate 100 minus 37.", 63),
    _tool_task("T03", "Multiply 8 by 9 with the calculator.", 72),
    _tool_task("T04", "Divide 81 by 9.", 9),
    _tool_task("T05", "What is 14 plus 29?", 43),
    _tool_task("T06", "Subtract 58 from 90.", 32),
    _tool_task("T07", "Calculate 12 times 11.", 132),
    _tool_task("T08", "What is 144 divided by 12?", 12),
    _tool_task("T09", "Add 305 and 87.", 392),
    _tool_task("T10", "Calculate 500 minus 248.", 252),
)
