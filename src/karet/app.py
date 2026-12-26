from pathlib import Path

import pyperclip
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.widgets import TabbedContent, TabPane, TextArea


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
        self.theme = "dracula"

    @property
    def editor(self) -> Editor:
        return self.query_one(TabbedContent).active_pane.query_one(Editor)


def main():
    Karet().run()


if __name__ == "__main__":
    main()
