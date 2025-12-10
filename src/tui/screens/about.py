import tomllib
from pathlib import Path
import webbrowser
from textual.screen import Screen
from textual.widgets import Label, Static
from textual.containers import Container
from textual import on

class AboutScreen(Screen):
    CSS = """
    AboutScreen {
        align: center middle;
        background: rgba(0,0,0,0.5);
    }

    #about-dialog {
        width: 60;
        height: auto;
        border: thick $primary;
        background: $surface;
        padding: 2 4;
        align: center middle;
    }

    .text-center {
        text-align: center;
        width: 100%;
    }

    #app-title {
        text-style: bold;
        margin-bottom: 1;
        text-align: center;
    }

    #author {
        color: $text-muted;
        text-align: center;
    }

    #spacer {
        height: 1;
    }

    #github-link {
        color: $accent;
        text-style: underline;
        text-align: center;
    }
    
    #github-link:hover {
        color: $accent-lighten-2;
        text-style: bold underline;
    }
    
    #footer-hint {
        margin-top: 2;
        color: $text-muted;
        text-align: center;
    }
    """

    BINDINGS = [("escape", "app.pop_screen", "Close")]

    def compose(self):
        version = self.get_version()
        
        with Container(id="about-dialog"):
            yield Label(f"AI ASS Translator ({version})", id="app-title", classes="text-center")
            yield Label("by Ted Zyzsdy", id="author", classes="text-center")
            yield Static("", id="spacer")
            yield Label("https://github.com/zyzsdy/ass-translate", id="github-link", classes="text-center")
            yield Label("Press ESC to close", id="footer-hint", classes="text-center")

    def get_version(self) -> str:
        try:
            # Try to find pyproject.toml relative to this file
            # src/tui/screens/about.py -> ../../../pyproject.toml
            current_path = Path(__file__).resolve().parent
            # Go up 3 levels: screens -> tui -> src -> root
            project_root = current_path.parent.parent.parent
            pyproject_path = project_root / "pyproject.toml"
            
            if pyproject_path.exists():
                with open(pyproject_path, "rb") as f:
                    data = tomllib.load(f)
                    return data.get("project", {}).get("version", "0.1.0")
        except Exception:
            pass
        return "0.1.0"

    def on_click(self, event) -> None:
        if event.widget.id == "github-link":
            webbrowser.open("https://github.com/zyzsdy/ass-translate")
        elif event.widget == self:
            self.app.pop_screen()
