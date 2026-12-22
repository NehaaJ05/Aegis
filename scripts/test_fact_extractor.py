
from aegis.memory.extractor import FactExtractor


def main():
    extractor = FactExtractor()

    # British and American spellings
    assert extractor.extract("My favourite editor is VS Code.") == [
        {
            "key": "favorite_editor",
            "value": "VS Code",
            "category": "preference",
        }
    ]

    assert extractor.extract("My favorite editor is PyCharm!") == [
        {
            "key": "favorite_editor",
            "value": "PyCharm",
            "category": "preference",
        }
    ]

    # Basic facts
    assert extractor.extract("I am studying Computer Science.") == [
        {
            "key": "field_of_study",
            "value": "Computer Science",
            "category": "fact",
        }
    ]

    assert extractor.extract("I study Data Science.") == [
        {
            "key": "field_of_study",
            "value": "Data Science",
            "category": "fact",
        }
    ]

    # Messages that should not produce facts
    assert extractor.extract("Hello Aegis!") == []
    assert extractor.extract("Which editor should I use?") == []
    assert extractor.extract("VS Code is popular.") == []
    # Natural phrasing
    assert extractor.extract("I prefer VS Code for coding.") == [
        {
            "key": "favorite_editor",
            "value": "VS Code",
            "category": "preference",
        }
    ]

    # Explicit corrections are still captured as preferences.
    assert extractor.extract("Actually, I prefer PyCharm for coding.") == [
        {
            "key": "favorite_editor",
            "value": "PyCharm",
            "category": "preference",
        }
    ]

    assert extractor.extract("My field of study is Computer Science.") == [
        {
            "key": "field_of_study",
            "value": "Computer Science",
            "category": "fact",
        }
    ]

    # Ambiguous statements must not be treated as explicit preferences.
    assert extractor.extract("I use PyCharm now.") == []
    assert extractor.extract("Actually, I use PyCharm now.") == []

    print("All fact extractor tests passed.")


if __name__ == "__main__":
    main()
