"""Parse markdown and HTML files into slides."""

import re
from pathlib import Path
from html2text import HTML2Text


def parse_file(filepath: str) -> tuple[list[str], str]:
    """Parse a file into slides. Returns (slides, file_type)."""
    path = Path(filepath)
    content = path.read_text(encoding="utf-8")
    ext = path.suffix.lower()

    if ext in (".html", ".htm"):
        return parse_html(content), "html"
    else:
        return parse_markdown(content), "md"


def parse_markdown(content: str) -> list[str]:
    """Split markdown content into slides.

    Strategy:
    1. Split on '\\n---\\n' (horizontal rule as explicit slide separator)
    2. If no separators found, split on '## ' (level-2 headings)
    3. Fallback: treat whole content as one slide
    """
    # Strategy 1: explicit --- separators
    parts = re.split(r"\n---\n", content)
    if len(parts) > 1:
        return [p.strip() for p in parts if p.strip()]

    # Strategy 2: split on ## headings
    lines = content.split("\n")
    slides: list[str] = []
    current: list[str] = []

    for line in lines:
        if re.match(r"^##\s", line):
            if current:
                slides.append("\n".join(current).strip())
            current = [line]
        else:
            current.append(line)

    if current:
        slides.append("\n".join(current).strip())

    if len(slides) > 1:
        return slides

    # Strategy 3: whole file as one slide
    return [content.strip()]


def parse_html(content: str) -> list[str]:
    """Convert HTML to markdown, then parse as markdown slides.

    Also handles <hr> as explicit slide separators by converting them to ---.
    """
    # Replace <hr> with markdown --- separator
    content = re.sub(r"<hr\s*/?>", "\n---\n", content, flags=re.IGNORECASE)

    # Convert HTML to markdown
    converter = HTML2Text()
    converter.body_width = 0  # don't wrap lines
    converter.ignore_links = False
    converter.ignore_images = False
    markdown = converter.handle(content)

    return parse_markdown(markdown)
