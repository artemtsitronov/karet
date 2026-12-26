from pathlib import Path

import pyperclip
from rich.segment import Segment, Segments
from rich.style import Style
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.scrollbar import ScrollBar, ScrollBarRender
from textual.widgets import TabbedContent, TabPane, TextArea
from textual.widgets.text_area import TextAreaTheme

COLORS = {
    "magenta": [
        "keyword",
        "keyword.function",
        "keyword.return",
        "keyword.operator",
        "conditional",
        "repeat",
        "exception",
        "include",
    ],
    "blue": ["function", "function.call", "method", "method.call"],
    "cyan": ["type", "type.class", "type.builtin", "class", "operator"],
    "red": ["number", "float", "boolean", "constant.builtin", "variable.builtin"],
    "green": ["string"],
    "yellow": ["string.documentation"],
}

styles = {name: Style(color=color) for color, names in COLORS.items() for name in names}
styles["comment"] = Style(dim=True, italic=True)

TERMINAL = TextAreaTheme(
    name="terminal",
    syntax_styles=styles,
    selection_style=Style(bgcolor="bright_black"),
)


class ThinScrollBar(ScrollBarRender):
    @classmethod
    def render_bar(
        cls,
        size=25,
        virtual_size=50,
        window_size=20,
        position=0,
        thickness=1,
        vertical=True,
        **colors,
    ):
        if vertical or not window_size or virtual_size <= window_size:
            return super().render_bar(
                size, virtual_size, window_size, position, thickness, vertical, **colors
            )
        thumb = max(1, round(size * window_size / virtual_size))
        start = round((size - thumb) * position / (virtual_size - window_size))

        def track(width, action):
            return [Segment(" ", Style(meta={"@mouse.down": action}))] * width

        bar = Segment(
            "▄", Style(color=colors["bar_color"], meta={"@mouse.down": "grab"})
        )
        return Segments(
            track(start, "scroll_up")
            + [bar] * thumb
            + track(size - start - thumb, "scroll_down")
        )


ScrollBar.renderer = ThinScrollBar


class Editor(TextArea):
    BINDINGS = [
        Binding("ctrl+a", "select_all", "Select all", show=False),
    ]
    path: Path

    def action_paste(self) -> None:
        if self.read_only:
            return
        try:
            text = pyperclip.paste()
        except pyperclip.PyperclipException:
            text = self.app.clipboard
        if result := self.replace(
            text, *self.selection, maintain_selection_offset=False
        ):
            self.move_cursor(result.end_location)


class Karet(App):
    CSS_PATH = "style.css"

    def __init__(self) -> None:
        super().__init__()
        self.files: dict[Path, str] = {
            Path("__init__.py"): "print('hi')",
            Path("__main__.py"): "print('hi2')",
        }

    def compose(self) -> ComposeResult:
        with TabbedContent():
            for path, content in self.files.items():
                with TabPane(path.name):
                    editor = Editor.code_editor(
                        content,
                        language="python",
                        classes="code_editor",
                        theme="dracula",
                    )
                    editor.path = path
                    yield editor

    def on_mount(self) -> None:
        self.theme = "ansi-dark"
        for editor in self.query(Editor):
            editor.register_theme(TERMINAL)
            editor.theme = "terminal"

    @property
    def editor(self) -> Editor:
        return self.query_one(TabbedContent).active_pane.query_one(Editor)


def main():
    Karet().run()


if __name__ == "__main__":
    main()
