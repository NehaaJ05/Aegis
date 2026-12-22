import pytest

from aegis.memory.extractor import FactExtractor


@pytest.fixture
def extractor() -> FactExtractor:
    return FactExtractor()


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        (
            "My favourite editor is VS Code.",
            {"key": "favorite_editor", "value": "VS Code", "category": "preference"},
        ),
        (
            "My favorite editor is PyCharm!",
            {"key": "favorite_editor", "value": "PyCharm", "category": "preference"},
        ),
        (
            "Actually, I prefer PyCharm for coding.",
            {"key": "favorite_editor", "value": "PyCharm", "category": "preference"},
        ),
        (
            "I am studying Computer Science.",
            {"key": "field_of_study", "value": "Computer Science", "category": "fact"},
        ),
        (
            "I study Data Science.",
            {"key": "field_of_study", "value": "Data Science", "category": "fact"},
        ),
        (
            "My field of study is Computer Science.",
            {"key": "field_of_study", "value": "Computer Science", "category": "fact"},
        ),
    ],
)
def test_extracts_explicit_facts_and_preferences(extractor, message, expected):
    assert extractor.extract(message) == [expected]


@pytest.mark.parametrize(
    "message",
    [
        "",
        "   ",
        "Hello Aegis!",
        "Which editor should I use?",
        "VS Code is popular.",
        "I use PyCharm now.",
        "Actually, I use PyCharm now.",
        "My favourite editor is !!!",
    ],
)
def test_ignores_questions_ambiguous_and_empty_values(extractor, message):
    assert extractor.extract(message) == []


def test_matching_is_case_insensitive_and_trims_value(extractor):
    assert extractor.extract("MY FAVOURITE EDITOR IS  VS Code!!") == [
        {"key": "favorite_editor", "value": "VS Code", "category": "preference"}
    ]


def test_extracts_multiple_explicit_facts_in_message_order(extractor):
    assert extractor.extract(
        "I study Computer Science. My favourite editor is VS Code."
    ) == [
        {"key": "field_of_study", "value": "Computer Science", "category": "fact"},
        {"key": "favorite_editor", "value": "VS Code", "category": "preference"},
    ]


def test_explicit_preference_corrections_keep_both_updates_in_order(extractor):
    assert extractor.extract(
        "My favorite editor is VS Code. Actually, I prefer PyCharm for coding."
    ) == [
        {"key": "favorite_editor", "value": "VS Code", "category": "preference"},
        {"key": "favorite_editor", "value": "PyCharm", "category": "preference"},
    ]
