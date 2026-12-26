import pyperclip
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.widgets import Footer, TextArea


class Editor(TextArea):
    BINDINGS = [
        Binding("ctrl+a", "select_all", "Select all", show=False),
    ]


class Karet(App):
    CSS_PATH = "style.css"

    def compose(self) -> ComposeResult:
        yield Editor.code_editor("", language="python", classes="code_editor")
        yield Footer()

def main():
    Karet().run()


if __name__ == "__main__":
    main()
