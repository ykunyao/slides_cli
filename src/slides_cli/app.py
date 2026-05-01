"""Textual slideshow app — renders markdown slides in the terminal."""

import subprocess
import os
import shutil
from pathlib import Path

from textual.app import App, ComposeResult
from textual.widgets import Markdown, Static, Input
from textual.binding import Binding
from textual.containers import Container, VerticalScroll
from textual.screen import ModalScreen


# ── VS Code discovery (Windows) ──────────────────────────────────────────

def _find_vscode() -> str | None:
    """Find a usable VS Code command on Windows.

    Returns None when nothing is found.
    On Windows we need a .cmd / .exe file, *not* the sh wrapper script.
    """

    # 1) code.cmd on PATH (the only one subprocess can use on Windows)
    if shutil.which("code.cmd"):
        return "code.cmd"

    # 2) Well-known install locations
    candidates: list[str] = []

    local = os.environ.get("LOCALAPPDATA", "")
    if local:
        candidates += [
            Path(local) / R"Programs\Microsoft VS Code\bin\code.cmd",
            Path(local) / R"Programs\Microsoft VS Code Insiders\bin\code-insiders.cmd",
        ]

    prog = os.environ.get("ProgramFiles", R"C:\Program Files")
    candidates += [
        Path(prog) / R"Microsoft VS Code\bin\code.cmd",
    ]

    # 3) Also check F: drive (portable / non-standard install)
    candidates += [
        Path(R"F:\Microsoft VS Code\bin\code.cmd"),
    ]

    for p in candidates:
        if p.exists():
            return str(p)

    return None


# ── Go-to-slide modal ────────────────────────────────────────────────────

class GotoScreen(ModalScreen[int | None]):
    """Modal screen for jumping to a specific slide number."""

    CSS = """
    GotoScreen {
        align: center middle;
        background: rgba(0,0,0,0.25);
    }

    #goto-dialog {
        width: 36;
        height: auto;
        border: solid #555555;
        background: #ffffff;
        padding: 1 2;
    }

    #goto-dialog Static {
        width: 100%;
        text-align: center;
        padding-bottom: 1;
        color: #333333;
    }

    #goto-dialog Input {
        width: 100%;
        background: #eeeeee;
        color: #111111;
    }
    """

    def __init__(self, max_slide: int):
        super().__init__()
        self.max_slide = max_slide

    def compose(self) -> ComposeResult:
        with Container(id="goto-dialog"):
            yield Static(f"跳转到哪一页?  (1 – {self.max_slide})")
            yield Input(placeholder="输入页码后回车 …", id="goto-input")

    def on_input_submitted(self, event: Input.Submitted) -> None:
        try:
            num = int(event.value.strip())
            if 1 <= num <= self.max_slide:
                self.dismiss(num)
            else:
                self.dismiss(None)
        except ValueError:
            self.dismiss(None)

    def key_escape(self) -> None:
        self.dismiss(None)


# ── Main slideshow app ───────────────────────────────────────────────────

class SlideApp(App):
    """Terminal slide presentation app.

    Keyboard controls:
        ← → / j k / space — navigate slides
        e               — edit source file (VS Code / $EDITOR)
        r               — reload from disk
        g               — jump to slide number
        q               — quit
    """

    CSS = """
    Screen {
        background: #fcfcfc;
    }

    Header {
        display: none;
    }

    #slide-container {
        width: 100%;
        height: 1fr;
        background: #fcfcfc;
    }

    #slide-scroll {
        height: 100%;
        overflow-y: auto;
        padding: 1 6 0 6;
    }

    Markdown {
        background: transparent;
        color: #1a1a1a;
    }

    /* ── status bar ── */
    #status {
        dock: bottom;
        height: 1;
        background: #e8e8e8;
        color: #666666;
        padding: 0 2;
    }

    #hint {
        dock: bottom;
        height: 1;
        background: #f0f0f0;
        color: #aaaaaa;
        padding: 0 2;
    }
    """

    BINDINGS = [
        Binding("right,space,down,j", "next_slide", "下一页", show=True),
        Binding("left,up,k", "prev_slide", "上一页", show=True),
        Binding("e", "edit", "编辑", show=True),
        Binding("r", "reload", "刷新", show=True),
        Binding("g", "goto_slide", "跳转", show=True),
        Binding("q", "quit", "退出", show=True),
    ]

    def __init__(self, filepath: str):
        super().__init__()
        self.filepath = Path(filepath).resolve()
        self.slides: list[str] = []
        self.current = 0
        self.file_type = "md"

    def on_mount(self) -> None:
        # Force light mode so syntax highlighting uses light-theme colors
        self.dark = False

        self.title = f"slides — {self.filepath.name}"
        self.load_slides()
        self.show_slide()

    # ── slide loading ─────────────────────────────────────────────────

    def load_slides(self) -> None:
        from .parser import parse_file

        try:
            self.slides, self.file_type = parse_file(str(self.filepath))
            if self.current >= len(self.slides):
                self.current = max(0, len(self.slides) - 1)
        except Exception as e:
            self.slides = [f"# ⚠ 加载失败\n\n```\n{e}\n```"]
            self.current = 0

    # ── layout ────────────────────────────────────────────────────────

    def compose(self) -> ComposeResult:
        with Container(id="slide-container"):
            with VerticalScroll(id="slide-scroll"):
                yield Markdown("", id="slide-content")
        yield Static("", id="status")
        yield Static(
            "← → 翻页  |  e 编辑  |  r 刷新  |  g 跳转  |  q 退出",
            id="hint",
        )

    # ── slide rendering ───────────────────────────────────────────────

    def show_slide(self) -> None:
        if not self.slides:
            return

        slide = self.slides[self.current]
        md = self.query_one("#slide-content", Markdown)
        md.update(slide)

        # scroll back to top
        scroll = self.query_one("#slide-scroll", VerticalScroll)
        scroll.scroll_home(animate=False)

        status = self.query_one("#status", Static)
        total = len(self.slides)
        pct = round((self.current + 1) / total * 100) if total else 100
        filename = self.filepath.name
        status.update(
            f"  [{self.current + 1} / {total}]    {filename}    {pct}%"
        )

    # ── actions ───────────────────────────────────────────────────────

    def action_next_slide(self) -> None:
        if self.current < len(self.slides) - 1:
            self.current += 1
            self.show_slide()

    def action_prev_slide(self) -> None:
        if self.current > 0:
            self.current -= 1
            self.show_slide()

    def action_reload(self) -> None:
        self.load_slides()
        self.show_slide()
        self.notify("✅ 已刷新", timeout=2)

    def action_edit(self) -> None:
        editor = os.environ.get("EDITOR") or os.environ.get("VISUAL")
        if not editor:
            editor = _find_vscode()
        if not editor:
            self.notify(
                "❌ 找不到编辑器 — 请安装 VS Code 或设置 $EDITOR",
                severity="error",
                timeout=6,
            )
            return

        try:
            cmd = [editor]
            # `--wait` works with VS Code and most GUI editors
            if any(
                kw in editor.lower()
                for kw in ("code", "code.cmd", "code-insiders")
            ):
                cmd.append("--wait")
            cmd.append(str(self.filepath))

            subprocess.run(cmd, check=True)
            self.load_slides()
            self.show_slide()
            self.notify("✅ 文件已更新", timeout=2)
        except FileNotFoundError:
            self.notify(
                f"❌ 找不到编辑器: {editor}",
                severity="error",
                timeout=5,
            )
        except subprocess.CalledProcessError as e:
            self.notify(f"❌ 编辑失败: {e}", severity="error", timeout=5)

    def action_goto_slide(self) -> None:
        if not self.slides:
            return
        self.push_screen(GotoScreen(len(self.slides)), self._on_goto_result)

    def _on_goto_result(self, num: int | None) -> None:
        if num is not None and 1 <= num <= len(self.slides):
            self.current = num - 1
            self.show_slide()
