import sys
from pathlib import Path

import pyperclip
from rich.segment import Segment, Segments
from rich.style import Style
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.geometry import Region
from textual.scrollbar import ScrollBar, ScrollBarRender
from textual.widgets import Static, TabbedContent, TabPane, TextArea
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
        glyph = "█" if vertical else "▄"
        thumb, start = 0, 0
        if window_size and virtual_size > window_size:
            thumb = max(1, round(size * window_size / virtual_size))
            start = round((size - thumb) * position / (virtual_size - window_size))

        def cell(char, style):
            return [Segment(char, style)] + ([Segment.line()] if vertical else [])

        up = Style(meta={"@mouse.down": "scroll_up"})
        down = Style(meta={"@mouse.down": "scroll_down"})
        grab = Style(color=colors["bar_color"], meta={"@mouse.down": "grab"})
        return Segments(
            cell(" ", up) * start
            + cell(glyph, grab) * thumb
            + cell(" ", down) * (size - start - thumb)
        )


ScrollBar.renderer = ThinScrollBar


class Editor(TextArea):
    BINDINGS = [
        Binding("ctrl+a", "select_all", "Select all", show=False),
    ]
    path: Path
    saved_text: str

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

    def _arrange_scrollbars(self, region):
        for widget, area in super()._arrange_scrollbars(region):
            if widget is self.vertical_scrollbar and self.show_horizontal_scrollbar:
                area = Region(area.x, area.y, area.width, area.height + 1)
            elif widget not in (self.vertical_scrollbar, self.horizontal_scrollbar):
                continue
            yield widget, area


class Karet(App):
    CSS_PATH = "style.css"
    BINDINGS = [("ctrl+s", "save", "Save")]

    def __init__(self) -> None:
        super().__init__()
        self.closing: str | None = None
        skip = {".git", ".venv", "__pycache__"}

        paths = []
        for arg in sys.argv[1:]:
            path = Path(arg)
            if path.is_dir():
                paths += sorted(
                    file
                    for file in path.rglob("*")
                    if file.is_file()
                    and not skip.intersection(file.relative_to(path).parts)
                )
            else:
                paths.append(path)

        self.files: dict[Path, str] = {}
        for path in paths:
            try:
                content = path.read_text(encoding="utf-8") if path.exists() else ""
            except (UnicodeDecodeError, OSError):
                continue
            self.files[path] = content

        if not self.files:
            self.files[Path("untitled.py")] = ""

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
                    editor.saved_text = editor.text
                    yield editor

        empty = Static(
            "Karet 0.1, Artem Tsitronov\nNo files open, Ctrl+Q to quit", id="empty"
        )
        empty.display = False
        yield empty

    def on_mount(self) -> None:
        self.theme = "gruvbox"
        for editor in self.query(Editor):
            editor.register_theme(TERMINAL)
            editor.theme = "terminal"
            self.update_tab(editor)

    @property
    def editor(self) -> Editor:
        return self.query_one(TabbedContent).active_pane.query_one(Editor)

    def update_tab(self, editor: Editor) -> None:
        pane_id = editor.parent.id
        label = editor.path.name
        if editor.text != editor.saved_text:
            label += " ·"
        label += f"  [@click=app.close_tab('{pane_id}')]×[/]"
        self.query_one(TabbedContent).get_tab(pane_id).label = label

    def on_text_area_changed(self, event: TextArea.Changed) -> None:
        self.update_tab(event.text_area)

    def action_save(self) -> None:
        if self.query_one(TabbedContent).active_pane is None:
            return

        editor = self.editor
        try:
            editor.path.write_text(editor.text, encoding="utf-8")
        except OSError as error:
            self.notify(str(error), severity="error", markup=False)
        else:
            editor.saved_text = editor.text
            self.update_tab(editor)
            self.notify(f"Saved {editor.path.name}", timeout=2)

    def action_close_tab(self, pane_id: str) -> None:
        tabs = self.query_one(TabbedContent)
        editor = tabs.get_pane(pane_id).query_one(Editor)
        if editor.text != editor.saved_text and self.closing != pane_id:
            self.closing = pane_id
            self.notify(
                "Unsaved changes. Click × again to discard.", severity="warning"
            )
            return
        self.closing = None

        async def remove() -> None:
            await tabs.remove_pane(pane_id)
            no_tabs = tabs.tab_count == 0
            tabs.display = not no_tabs
            self.query_one("#empty").display = no_tabs

        self.set_timer(0.05, remove)


def main():
    Karet().run()


if __name__ == "__main__":
    main()
