from textual.screen import ModalScreen
from textual.widgets import DirectoryTree, Button, Label, Select, Input
from textual.containers import Vertical, Horizontal
from textual.events import Mount
import os
from pathlib import Path

class FileSaveScreen(ModalScreen[str]):
    """Screen for selecting a directory and entering a filename to save."""

    CSS = """
    FileSaveScreen {
        align: center middle;
    }

    FileSaveScreen > Vertical {
        width: 80%;
        height: 80%;
        border: solid green;
        background: $surface;
        padding: 1;
    }

    #drive-select {
        margin-bottom: 1;
    }

    DirectoryTree {
        height: 1fr;
        border: solid $accent;
    }

    #filename-container {
        height: auto;
        margin-top: 1;
        align-vertical: middle;
    }
    
    #filename-label {
        width: auto;
        margin-right: 1;
    }
    
    #filename-input {
        width: 1fr;
    }

    #buttons {
        height: auto;
        dock: bottom;
        align: right bottom;
        margin-top: 1;
    }

    Button {
        margin-left: 1;
    }
    """

    def __init__(self, initial_path: str | None = None, default_filename: str = ""):
        super().__init__()
        self.initial_path = initial_path or os.getcwd()
        # Ensure initial path is a directory
        if os.path.isfile(self.initial_path):
            self.initial_path = os.path.dirname(self.initial_path)
        self.default_filename = default_filename

    def compose(self):
        with Vertical():
            yield Label("选择保存位置:", id="title")
            
            # Add drive selector for Windows
            if os.name == 'nt':
                try:
                    drives = os.listdrives()
                    drive_options = [(d, d) for d in drives]
                    # Find current drive
                    current_drive = os.path.splitdrive(self.initial_path)[0] + "\\"
                    yield Select(drive_options, prompt="选择驱动器", value=current_drive, id="drive-select")
                except AttributeError:
                    # Fallback for older python versions if os.listdrives is missing
                    import string
                    drives = [f"{d}:\\" for d in string.ascii_uppercase if os.path.exists(f"{d}:")]
                    drive_options = [(d, d) for d in drives]
                    current_drive = os.path.splitdrive(self.initial_path)[0] + "\\"
                    yield Select(drive_options, prompt="选择驱动器", value=current_drive, id="drive-select")

            yield DirectoryTree(self.initial_path, id="tree")
            
            with Horizontal(id="filename-container"):
                yield Label("文件名:", id="filename-label")
                yield Input(self.default_filename, id="filename-input")

            with Horizontal(id="buttons"):
                yield Button("取消", variant="error", id="cancel")
                yield Button("保存", variant="primary", id="save")

    def on_mount(self, event: Mount) -> None:
        self.query_one(DirectoryTree).focus()

    def on_select_changed(self, event: Select.Changed) -> None:
        if event.select.id == "drive-select" and event.value != Select.BLANK:
            tree = self.query_one(DirectoryTree)
            tree.path = str(event.value)

    def on_directory_tree_directory_selected(self, event: DirectoryTree.DirectorySelected) -> None:
        """Called when the user selects a directory."""
        # Just update the tree path, handled by DirectoryTree automatically usually, 
        # but we might want to capture the current path for saving.
        pass

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss(None)
        elif event.button.id == "save":
            tree = self.query_one(DirectoryTree)
            # Get the currently selected directory from the tree cursor
            # DirectoryTree cursor_node.data.path gives the path of the selected item.
            # If it's a file, we take its parent. If it's a directory, we take it.
            node = tree.cursor_node
            if node and node.data:
                path = node.data.path
                if path.is_file():
                    directory = path.parent
                else:
                    directory = path
            else:
                # Fallback to tree root if nothing selected (unlikely)
                directory = Path(tree.path)
            
            filename = self.query_one("#filename-input", Input).value
            if filename:
                full_path = directory / filename
                self.dismiss(str(full_path))
            else:
                # Maybe show error? For now just don't dismiss
                pass
