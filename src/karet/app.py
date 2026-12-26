from textual.app import App, ComposeResult
from textual.widgets import TextArea


class Karet(App):
    def compose(self) -> ComposeResult:
        yield TextArea()


def main():
    Karet().run()
