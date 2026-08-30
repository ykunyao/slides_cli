"""Unit tests for slides_cli.parser (pagination + decoding) and _find_vscode."""

import asyncio
import shutil

from slides_cli.app import SlideApp, _find_vscode
from slides_cli.parser import parse_file, parse_markdown


# ── 分页策略 1：独立成行的 '---' 水平线 ──────────────────────────────────

def test_split_on_hr():
    assert parse_markdown("# A\n\n---\n\n# B") == ["# A", "# B"]


def test_hr_empty_parts_are_dropped():
    assert parse_markdown("# A\n---\n---\n\n---\n# B") == ["# A", "# B"]


def test_hr_allows_surrounding_spaces():
    assert parse_markdown("# A\n ---  \n# B") == ["# A", "# B"]


def test_hr_takes_priority_over_h2():
    assert parse_markdown("## A\n---\n## B") == ["## A", "## B"]


def test_leading_and_trailing_hr_are_ignored():
    assert parse_markdown("---\n\n# A\n\n---") == ["# A"]


def test_hr_inside_code_fence_does_not_split():
    content = "```text\n---\n```\n\n## Next"
    assert parse_markdown(content) == ["```text\n---\n```", "## Next"]


# ── 分页策略 2：'## ' 二级标题 ───────────────────────────────────────────

def test_split_on_h2_when_no_hr():
    assert parse_markdown("intro\n\n## First\nbody\n\n## Second\nmore") == [
        "intro",
        "## First\nbody",
        "## Second\nmore",
    ]


def test_h2_inside_code_fence_does_not_split():
    content = "# A\n\n```python\n## not a heading\n```\n\n## Real"
    assert parse_markdown(content) == [
        "# A\n\n```python\n## not a heading\n```",
        "## Real",
    ]


# ── 分页策略 3：整文件一页 ───────────────────────────────────────────────

def test_no_separators_yields_whole_file():
    content = "# Title\n\nsome text\n"
    assert parse_markdown(content) == [content.strip()]


# ── parse_file：文件类型与编码容错 ───────────────────────────────────────

def test_parse_file_markdown(tmp_path):
    f = tmp_path / "talk.md"
    f.write_text("# A\n\n---\n\n## B", encoding="utf-8")
    slides, ftype = parse_file(str(f))
    assert ftype == "md"
    assert slides == ["# A", "## B"]


def test_parse_file_strips_utf8_bom(tmp_path):
    f = tmp_path / "bom.md"
    f.write_bytes(b"\xef\xbb\xbf# \xe6\xa0\x87\xe9\xa2\x98\n\n---\n\n# B")
    slides, _ = parse_file(str(f))
    assert slides[0] == "# 标题"


def test_parse_file_gbk_chinese(tmp_path):
    f = tmp_path / "gbk.md"
    f.write_bytes("# 中文标题\n\n正文内容".encode("gbk"))
    slides, _ = parse_file(str(f))
    assert slides == ["# 中文标题\n\n正文内容"]


def test_parse_file_html(tmp_path):
    f = tmp_path / "index.html"
    f.write_text("<h1>A</h1><hr><h2>B</h2>", encoding="utf-8")
    slides, ftype = parse_file(str(f))
    assert ftype == "html"
    assert len(slides) == 2
    assert "A" in slides[0]
    assert "B" in slides[1]


# ── _find_vscode：编辑器查找 ─────────────────────────────────────────────

def test_find_vscode_uses_path(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: R"C:\Tools\code.cmd")
    assert _find_vscode() == R"C:\Tools\code.cmd"


def test_find_vscode_falls_back_to_user_install(monkeypatch, tmp_path):
    monkeypatch.setattr(shutil, "which", lambda name: None)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    install = tmp_path / R"Programs\Microsoft VS Code\bin\code.cmd"
    install.parent.mkdir(parents=True)
    install.write_text("", encoding="utf-8")
    assert _find_vscode() == str(install)


def test_find_vscode_returns_none(monkeypatch, tmp_path):
    monkeypatch.setattr(shutil, "which", lambda name: None)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setenv("ProgramFiles", str(tmp_path))
    monkeypatch.setenv("ProgramFiles(x86)", str(tmp_path))
    assert _find_vscode() is None


# ── 文件监听：保存即刷新 ─────────────────────────────────────────────────

async def test_watcher_reloads_on_save(tmp_path):
    f = tmp_path / "talk.md"
    f.write_text("# A\n\n---\n\n# B", encoding="utf-8")
    app = SlideApp(str(f))
    async with app.run_test() as pilot:
        assert len(app.slides) == 2

        f.write_text("# A\n\n---\n\n# B\n\n---\n\n# C", encoding="utf-8")
        for _ in range(50):  # 最多等 5 秒让 watcher 触发
            await asyncio.sleep(0.1)
            if len(app.slides) == 3:
                break
        await pilot.pause()
        assert len(app.slides) == 3
        assert app.slides[-1] == "# C"
