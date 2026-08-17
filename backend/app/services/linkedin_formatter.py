import re


def format_linkedin_post(text: str) -> str:
    """
    Format generated content for a clean LinkedIn appearance.

    This only changes presentation:
    - removes excessive blank lines
    - keeps paragraphs readable
    - adds spacing around numbered points
    - prevents excessive spaces
    """

    if not text:
        return ""

    text = text.strip()

    # Normalize line endings
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    # Remove excessive spaces
    text = re.sub(r"[ \t]+", " ", text)

    # Remove more than 2 consecutive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Clean spaces around line breaks
    lines = []

    for line in text.split("\n"):
        line = line.strip()

        if line:
            lines.append(line)
        elif lines and lines[-1] != "":
            lines.append("")

    text = "\n".join(lines).strip()

    # Add spacing before numbered points
    text = re.sub(
        r"\s*(\d+[.)])\s+",
        r"\n\n\1 ",
        text,
    )

    # Add spacing before bullet points
    text = re.sub(
        r"\s*([-•])\s+",
        r"\n\1 ",
        text,
    )

    # Clean excessive blank lines again
    text = re.sub(
        r"\n{3,}",
        "\n\n",
        text,
    )

    return text.strip()