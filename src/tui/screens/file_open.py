from textual.screen import ModalScreen
from textual.widgets import DirectoryTree, Button, Label, Select
from textual.containers import Vertical, Horizontal
from textual.events import Mount
import os
import sys

class FileOpenScreen(ModalScreen[str]):
    """Screen for selecting a file."""

    CSS = """
    FileOpenScreen {
        align: center middle;
    }

    FileOpenScreen > Vertical {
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

    def __init__(self, initial_path: str | None = None):
        super().__init__()
        self.initial_path = initial_path or os.getcwd()

    def compose(self):
        with Vertical():
            yield Label("选择文件:", id="title")
            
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
            with Horizontal(id="buttons"):
                yield Button("取消", variant="error", id="cancel")
                yield Button("选择", variant="primary", id="select")

    def on_mount(self, event: Mount) -> None:
        self.query_one(DirectoryTree).focus()

    def on_select_changed(self, event: Select.Changed) -> None:
        if event.select.id == "drive-select" and event.value != Select.BLANK:
            tree = self.query_one(DirectoryTree)
            tree.path = str(event.value)

    def on_directory_tree_file_selected(self, event: DirectoryTree.FileSelected) -> None:
        """Called when the user clicks a file in the directory tree."""
        self.dismiss(str(event.path))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss(None)
        elif event.button.id == "select":
            # If a file is selected in the tree, return it.
            # Note: DirectoryTree.FileSelected is triggered on double click or enter.
            # For single click + Select button, we might need to track the cursor.
            # But for simplicity, let's rely on the tree's selection or just double click.
            # Actually, let's just use the currently highlighted node if it's a file.
            tree = self.query_one(DirectoryTree)
            node = tree.cursor_node
            if node and node.data:
                # node.data in DirectoryTree is the path (Path object)
                path = node.data.path
                if path.is_file():
                    self.dismiss(str(path))
