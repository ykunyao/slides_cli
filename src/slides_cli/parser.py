"""Parse markdown and HTML files into slides."""

import re
from pathlib import Path
from html2text import HTML2Text

_HR = re.compile(r"^\s*---\s*$")            # horizontal rule as slide separator
_H2 = re.compile(r"^##\s")                  # level-2 heading
_FENCE = re.compile(r"^\s*(`{3,}|~{3,})")   # fenced code block opener/closer


def parse_file(filepath: str) -> tuple[list[str], str]:
    """Parse a file into slides. Returns (slides, file_type)."""
    path = Path(filepath)
    content = _read_text(path)
    ext = path.suffix.lower()

    if ext in (".html", ".htm"):
        return parse_html(content), "html"
    else:
        return parse_markdown(content), "md"


def _read_text(path: Path) -> str:
    """Decode a file without crashing on non-UTF-8 encodings.

    Tries UTF-8 (with BOM) first, then GB18030 (superset of GBK/GB2312,
    common for Chinese text files on Windows); undecodable bytes still
    render as replacement characters instead of raising.
    """
    data = path.read_bytes()
    for encoding in ("utf-8-sig", "gb18030"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _iter_fenced_lines(content: str):
    """Yield (line, in_fence) for each line, tracking ``` / ~~~ code fences.

    A fence opens on a ``` or ~~~ line and closes on the next line starting
    with the same character; separator matches must ignore lines in_fence.
    """
    fence_char: str | None = None
    for line in content.split("\n"):
        m = _FENCE.match(line)
        if m:
            ch = m.group(1)[0]
            if fence_char is None:
                fence_char = ch
            elif ch == fence_char:
                fence_char = None
            yield line, True
        else:
            yield line, fence_char is not None


def parse_markdown(content: str) -> list[str]:
    """Split markdown content into slides.

    Strategy:
    1. Split on standalone '---' lines (horizontal rule as explicit slide separator)
    2. If no separators found, split on '## ' (level-2 headings)
    3. Fallback: treat whole content as one slide

    Lines inside fenced code blocks never act as separators.
    """
    # Strategy 1: explicit --- separators
    parts: list[str] = []
    current: list[str] = []
    found_hr = False
    for line, in_fence in _iter_fenced_lines(content):
        if not in_fence and _HR.match(line):
            parts.append("\n".join(current))
            current = []
            found_hr = True
        else:
            current.append(line)
    parts.append("\n".join(current))

    if found_hr:
        slides = [p.strip() for p in parts if p.strip()]
        if slides:
            return slides

    # Strategy 2: split on ## headings
    slides: list[str] = []
    current = []
    for line, in_fence in _iter_fenced_lines(content):
        if not in_fence and _H2.match(line):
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
