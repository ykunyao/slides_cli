"""Textual slideshow app — renders markdown slides in the terminal."""

import subprocess
import os
from pathlib import Path

from textual.app import App, ComposeResult
from textual.widgets import Markdown, Header, Footer, Static, Input
from textual.binding import Binding
from textual.containers import Container, VerticalScroll
from textual.screen import ModalScreen


class GotoScreen(ModalScreen[int | None]):
    """Modal screen for jumping to a specific slide number."""

    CSS = """
    GotoScreen {
        align: center middle;
    }

    #goto-dialog {
        width: 40;
        height: auto;
        border: thick $accent;
        background: $surface;
        padding: 1 2;
    }

    #goto-dialog Static {
        width: 100%;
        text-align: center;
        padding-bottom: 1;
    }

    #goto-dialog Input {
        width: 100%;
    }
    """

    def __init__(self, max_slide: int):
        super().__init__()
        self.max_slide = max_slide

    def compose(self) -> ComposeResult:
        with Container(id="goto-dialog"):
            yield Static(f"跳转到哪一页? (1-{self.max_slide})")
            yield Input(placeholder=f"输入页码...", id="goto-input")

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


class SlideApp(App):
    """Terminal slide presentation app.

    Keyboard controls:
        ← → / j k / space — navigate slides
        e — edit source file in VS Code (or $EDITOR)
        r — reload file from disk
        g — jump to slide number
        q — quit
    """

    CSS = """
    Screen {
        background: #1a1a2e;
    }

    #slide-container {
        width: 90%;
        height: 1fr;
        margin: 1 2;
        border: thick $primary;
        background: #16213e;
    }

    #slide-scroll {
        height: 100%;
        overflow-y: auto;
        padding: 1 3;
    }

    Markdown {
        background: transparent;
    }

    #status {
        dock: bottom;
        height: 1;
        background: $panel;
        color: $text-muted;
        padding: 0 2;
    }

    #hint {
        dock: bottom;
        height: 1;
        background: $surface;
        color: $text-disabled;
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
        self.title = f"Slides — {self.filepath.name}"
        self.load_slides()
        self.show_slide()

    def load_slides(self) -> None:
        from .parser import parse_file

        try:
            self.slides, self.file_type = parse_file(str(self.filepath))
            if self.current >= len(self.slides):
                self.current = max(0, len(self.slides) - 1)
        except Exception as e:
            self.slides = [f"# ⚠ 加载失败\n\n```\n{e}\n```"]
            self.current = 0

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Container(id="slide-container"):
            with VerticalScroll(id="slide-scroll"):
                yield Markdown("", id="slide-content")
        yield Static("", id="status")
        yield Static(
            "← → / j k 翻页 | e 编辑 | r 刷新 | g 跳转 | q 退出",
            id="hint",
        )

    def show_slide(self) -> None:
        if not self.slides:
            return

        slide = self.slides[self.current]
        md = self.query_one("#slide-content", Markdown)
        md.update(slide)

        # Scroll to top
        scroll = self.query_one("#slide-scroll", VerticalScroll)
        scroll.scroll_home(animate=False)

        status = self.query_one("#status", Static)
        total = len(self.slides)
        pct = round((self.current + 1) / total * 100) if total > 0 else 100
        filename = self.filepath.name
        status.update(
            f"  [{self.current + 1}/{total}]  {filename}  ({pct}%)"
        )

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
        editor = os.environ.get("EDITOR", os.environ.get("VISUAL", "code"))
        try:
            if editor in ("code", "code.cmd") or editor.endswith(
                ("code", "code.cmd")
            ):
                subprocess.run(
                    [editor, "--wait", str(self.filepath)], check=True
                )
            else:
                subprocess.run([editor, str(self.filepath)], check=True)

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
