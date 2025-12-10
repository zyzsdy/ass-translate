from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Header, Footer, Input, Button, Select, Label
from textual.containers import Vertical, Horizontal
from textual import events
from .file_open import FileOpenScreen
from .settings import SettingsScreen
from .about import AboutScreen
from .edit_screen import EditScreen
from core.parser import parse_subtitle
from pathlib import Path

class MainScreen(Screen):
    CSS = """
    MainScreen {
        align: center middle;
    }

    #main-container {
        width: 80%;
        height: auto;
        border: solid $accent;
        padding: 2;
        background: $surface;
    }

    .row {
        height: auto;
        margin-bottom: 1;
        align-vertical: middle;
    }

    Label {
        width: 15;
        text-align: right;
        margin-right: 2;
    }

    Input {
        width: 1fr;
    }

    #browse-btn {
        width: auto;
        min-width: 10;
        margin-left: 1;
    }

    Select {
        width: 1fr;
    }

    #action-buttons {
        margin-top: 2;
        align: center middle;
        height: auto;
    }

    #action-buttons Button {
        margin: 0 1;
        min-width: 12;
    }

    #hint-text {
        width: 100%;
        text-align: center;
        color: gray;
        margin-top: 1;
        margin-right: 0;
    }
    """

    SUBTITLE_TYPES = [
        ("SRT", "srt"),
        ("ASS", "ass"),
        ("CapCut字幕", "capcut"),
    ]

    def compose(self) -> ComposeResult:
        yield Header()
        with Vertical(id="main-container"):
            with Horizontal(classes="row"):
                yield Label("原始字幕:")
                yield Input(placeholder="请输入或选择文件路径", id="input-file")
                yield Button("浏览...", id="browse-btn")
            
            with Horizontal(classes="row"):
                yield Label("字幕类型:")
                yield Select(self.SUBTITLE_TYPES, prompt="请选择字幕类型", id="select-type")

            with Horizontal(id="action-buttons"):
                yield Button("开始", variant="primary", id="btn-start")
                yield Button("设置", id="btn-settings")
                yield Button("关于", id="btn-about")
                yield Button("退出", variant="error", id="btn-exit")
            
            yield Label("建议使用Windows Terminal以获得最佳体验", id="hint-text")
        yield Footer()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        btn_id = event.button.id
        if btn_id == "btn-exit":
            self.app.exit()
        elif btn_id == "browse-btn":
            self.app.push_screen(FileOpenScreen(), self.on_file_selected)
        elif btn_id == "btn-start":
            input_file = self.query_one("#input-file", Input).value
            sub_type = self.query_one("#select-type", Select).value
            
            if not input_file:
                self.notify("请选择原始字幕文件", severity="error")
                return
            
            if not Path(input_file).exists():
                self.notify("文件不存在", severity="error")
                return
                
            if sub_type == Select.BLANK or not sub_type:
                self.notify("请选择字幕类型", severity="error")
                return
                
            try:
                subtitles = parse_subtitle(input_file, sub_type)
                if not subtitles:
                    self.notify("未找到有效字幕内容", severity="warning")
                    return
                self.app.push_screen(EditScreen(subtitles, input_file))
            except Exception as e:
                self.notify(f"解析失败: {str(e)}", severity="error")
        elif btn_id == "btn-settings":
            self.app.push_screen(SettingsScreen())
        elif btn_id == "btn-about":
            self.app.push_screen(AboutScreen())

    def on_file_selected(self, path: str | None) -> None:
        if path:
            input_file = self.query_one("#input-file", Input)
            input_file.value = path
            self.detect_subtitle_type(path)

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "input-file":
            self.detect_subtitle_type(event.value)

    def on_paste(self, event: events.Paste) -> None:
        """Handle paste events (e.g. drag and drop files)."""
        path = event.text.strip()
        # Remove quotes if present (common in terminal drag/drop)
        if path.startswith('"') and path.endswith('"'):
            path = path[1:-1]
        elif path.startswith("'") and path.endswith("'"):
            path = path[1:-1]
            
        input_file = self.query_one("#input-file", Input)
        input_file.value = path
        self.detect_subtitle_type(path)

    def detect_subtitle_type(self, path_str: str) -> None:
        if not path_str:
            return
        
        try:
            path = Path(path_str)
            ext = path.suffix.lower()
            select_type = self.query_one("#select-type", Select)
            
            if ext == ".srt":
                select_type.value = "srt"
            elif ext == ".ass":
                select_type.value = "ass"
            elif ext == ".json":
                select_type.value = "capcut"
        except Exception:
            pass # Ignore invalid paths during typing
