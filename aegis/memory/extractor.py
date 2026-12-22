
import re


class FactExtractor:
    """Extract explicit facts and preferences from user messages."""

    PATTERNS = [
        # Explicit editor preferences, including British and US spelling.
        (
            re.compile(
                r"^(?:actually,?\s*)?my favou?rite editor is\s+(?P<value>.+?)$",
                re.IGNORECASE,
            ),
            "favorite_editor",
            "preference",
        ),
        (
            re.compile(
                r"^(?:actually,?\s*)?i prefer\s+(?P<value>.+?)\s+(?:as my editor|for coding)$",
                re.IGNORECASE,
            ),
            "favorite_editor",
            "preference",
        ),
        (
            re.compile(
                r"^(?:actually,?\s*)?i(?:'m| am) studying\s+(?P<value>.+?)$",
                re.IGNORECASE,
            ),
            "field_of_study",
            "fact",
        ),
        (
            re.compile(
                r"^(?:actually,?\s*)?i study\s+(?P<value>.+?)$",
                re.IGNORECASE,
            ),
            "field_of_study",
            "fact",
        ),
        (
            re.compile(
                r"^(?:actually,?\s*)?my field of study is\s+(?P<value>.+?)$",
                re.IGNORECASE,
            ),
            "field_of_study",
            "fact",
        ),
    ]

    def extract(self, message: str) -> list[dict[str, str]]:
        """Return structured facts explicitly stated in a message."""
        text = message.strip()

        if not text:
            return []

        facts = []
        # Keep each match local to one sentence so a fact cannot absorb the
        # next statement. This extractor intentionally handles simple prose.
        sentences = re.split(r"(?<=[.!?])\s+|\n+", text)

        for sentence in sentences:
            sentence = sentence.strip().rstrip(".!? ")
            if not sentence:
                continue

            for pattern, key, category in self.PATTERNS:
                match = pattern.fullmatch(sentence)
                if not match:
                    continue

                value = match.group("value").strip().rstrip(".!? ")
                if value:
                    facts.append(
                        {
                            "key": key,
                            "value": value,
                            "category": category,
                        }
                    )
                break

        return facts
