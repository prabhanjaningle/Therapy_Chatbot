import re
import unicodedata


def normalize_unicode(text: str) -> str:
    """Normalize Unicode and repair common PDF ligature artifacts."""

    replacements = {
        "\ufb00": "ff",
        "\ufb01": "fi",
        "\ufb02": "fl",
        "\ufb03": "ffi",
        "\ufb04": "ffl",
        "\ufb05": "st",
        "\ufb06": "st",
        "\u00a0": " ",
    }

    for old, new in replacements.items():
        text = re.sub(re.escape(old) + r"\s+(?=[a-z])", new, text)
        text = text.replace(old, new)

    return unicodedata.normalize("NFKC", text)


def repair_hyphenation(text: str) -> str:
    """Join words split by line-ending hyphens."""

    return re.sub(
        r"(?<=[A-Za-z])-\s*\n\s*(?=[a-z])",
        "",
        text
    )


def clean_text(text: str) -> str:
    """Clean extracted PDF text without removing its meaning."""

    if not text:
        return ""

    text = normalize_unicode(text)
    text = repair_hyphenation(text)

    # Repair capital letters separated from the rest of a word.
    text = re.sub(r"\b([A-Z])\n([a-z])", r"\1\2", text)

    # Remove unnecessary spaces before line breaks.
    text = re.sub(r"[ \t]+\n", "\n", text)

    # Normalize multiple horizontal spaces.
    text = re.sub(r"[ \t]{2,}", " ", text)

    # Preserve paragraphs while removing excessive blank lines.
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()
