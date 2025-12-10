from textual.screen import Screen, ModalScreen
from textual.app import ComposeResult
from textual.widgets import Header, Footer, Input, Button, Switch, Label, TextArea, DataTable, Static
from textual.containers import Vertical, Horizontal, Grid, Container
from textual.binding import Binding
from textual import on
from core.config import config_manager
import tomlkit

class DictionaryEditScreen(ModalScreen):
    CSS = """
    DictionaryEditScreen {
        align: center middle;
    }

    #dialog {
        grid-size: 2;
        grid-gutter: 1 2;
        grid-rows: auto;
        padding: 0 1;
        width: 60;
        height: auto;
        border: thick $background 80%;
        background: $surface;
    }

    #title {
        column-span: 2;
        height: 1;
        width: 100%;
        content-align: center middle;
        text-style: bold;
    }

    Label {
        column-span: 1;
        height: 3;
        content-align: left middle;
    }

    Input {
        column-span: 1;
        width: 100%;
    }

    #buttons {
        column-span: 2;
        align: center middle;
        height: auto;
        margin-top: 1;
    }

    Button {
        margin: 0 1;
        height: 3;
        min-width: 10;
    }
    """

    def __init__(self, source="", target="", note="", row_key=None):
        super().__init__()
        self.initial_source = source
        self.initial_target = target
        self.initial_note = note
        self.row_key = row_key

    def compose(self) -> ComposeResult:
        buttons = [
            Button("保存", variant="primary", id="save"),
            Button("取消", variant="default", id="cancel"),
        ]
        
        if self.row_key:
            buttons.insert(1, Button("删除", variant="error", id="delete"))

        yield Container(
            Label("编辑字典项" if self.row_key else "添加字典项", id="title"),
            Label("原文:"),
            Input(value=self.initial_source, id="source_input"),
            Label("译文:"),
            Input(value=self.initial_target, id="target_input"),
            Label("说明:"),
            Input(value=self.initial_note, id="note_input"),
            Horizontal(
                *buttons,
                id="buttons",
            ),
            id="dialog",
        )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "save":
            source = self.query_one("#source_input", Input).value
            target = self.query_one("#target_input", Input).value
            note = self.query_one("#note_input", Input).value
            self.dismiss((source, target, note, self.row_key, "save"))
        elif event.button.id == "delete":
            self.dismiss((None, None, None, self.row_key, "delete"))
        elif event.button.id == "cancel":
            self.dismiss(None)


class SettingsScreen(Screen):
    CSS = """
    SettingsScreen {
        align: center middle;
    }

    #settings-container {
        width: 90%;
        height: 90%;
        border: solid $accent;
        background: $surface;
        padding: 1 2;
        overflow-y: auto;
    }

    .section-title {
        text-style: bold;
        margin-top: 1;
        margin-bottom: 1;
        color: $accent;
    }

    .setting-row {
        height: auto;
        margin-bottom: 1;
        align-vertical: middle;
    }

    .setting-label {
        width: 20;
        text-align: right;
        margin-right: 2;
    }

    .input-field {
        width: 1fr;
    }

    #system-prompt {
        height: 15;
        margin-bottom: 1;
    }

    #dict-table {
        height: 15;
        margin-bottom: 1;
    }

    #dict-buttons {
        margin-bottom: 2;
        height: auto;
    }
    
    #dict-buttons Button {
        margin-right: 1;
        height: 3;
        min-width: 8;
    }

    #footer-buttons {
        align: right middle;
        margin-top: 2;
        margin-bottom: 1;
        height: auto;
    }

    #footer-buttons Button {
        margin-left: 2;
        height: 3;
        min-width: 10;
    }
    """

    BINDINGS = [("escape", "cancel", "关闭设置")]

    def compose(self) -> ComposeResult:
        config = config_manager.get_config()
        api_config = config.get("api", {})
        trans_config = config.get("translation", {})
        output_config = config.get("output", {})

        # API Key masking logic
        api_key = api_config.get("api_key", "")
        masked_key = ""
        if api_key and len(api_key) > 8:
            masked_key = f"{api_key[:4]}{'*' * (len(api_key) - 8)}{api_key[-4:]}"
        elif api_key:
            masked_key = "*" * len(api_key)

        yield Header()
        with Vertical(id="settings-container"):
            yield Label("API 设置", classes="section-title")
            
            with Horizontal(classes="setting-row"):
                yield Label("API 地址:", classes="setting-label")
                yield Input(value=api_config.get("base_url", ""), id="api_url", classes="input-field")

            with Horizontal(classes="setting-row"):
                yield Label("API 密钥:", classes="setting-label")
                yield Input(placeholder=masked_key, password=False, id="api_key", classes="input-field")

            with Horizontal(classes="setting-row"):
                yield Label("模型名称:", classes="setting-label")
                yield Input(value=api_config.get("model", ""), id="model_name", classes="input-field")

            yield Label("翻译设置", classes="section-title")

            with Horizontal(classes="setting-row"):
                yield Label("使用 JSON Schema:", classes="setting-label")
                yield Switch(value=trans_config.get("use_json_schema", False), id="use_json_schema")

            with Horizontal(classes="setting-row"):
                yield Label("使用流式传输:", classes="setting-label")
                yield Switch(value=trans_config.get("use_stream", False), id="use_stream")

            with Horizontal(classes="setting-row"):
                yield Label("并发请求数:", classes="setting-label")
                yield Input(value=str(trans_config.get("workers_count", 10)), id="workers_count", classes="input-field")

            yield Label("保存设置", classes="section-title")

            with Horizontal(classes="setting-row"):
                yield Label("保存原文:", classes="setting-label")
                yield Switch(value=output_config.get("save_original", True), id="save_original")

            with Horizontal(classes="setting-row"):
                yield Label("保存译文:", classes="setting-label")
                yield Switch(value=output_config.get("save_translation", True), id="save_translation")

            yield Label("System Prompt:", classes="section-title")
            yield TextArea(trans_config.get("system_prompt", ""), id="system-prompt")

            yield Label("用户字典", classes="section-title")
            yield DataTable(id="dict-table", cursor_type="row")
            
            with Horizontal(id="dict-buttons"):
                yield Button("添加", id="add-dict", variant="success")

            with Horizontal(id="footer-buttons"):
                yield Button("保存", variant="primary", id="save-settings")
                yield Button("取消", variant="default", id="cancel-settings")
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one("#dict-table", DataTable)
        self.col_keys = table.add_columns("原文", "译文", "说明")
        
        config = config_manager.get_config()
        user_dict = config.get("user_dictionary", [])
        
        for item in user_dict:
            table.add_row(item.get("source", ""), item.get("target", ""), item.get("note", ""))

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        table = self.query_one("#dict-table", DataTable)
        row_key = event.row_key
        row = table.get_row(row_key)
        
        def handle_result(result):
            if result:
                source, target, note, r_key, action = result
                if action == "save":
                    # Use keys from table.columns to ensure validity
                    col_keys = list(table.columns.keys())
                    table.update_cell(r_key, col_keys[0], source)
                    table.update_cell(r_key, col_keys[1], target)
                    table.update_cell(r_key, col_keys[2], note)
                elif action == "delete":
                    table.remove_row(r_key)

        self.app.push_screen(DictionaryEditScreen(row[0], row[1], row[2], row_key), handle_result)

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        pass

    @on(Button.Pressed, "#add-dict")
    def add_dict_entry(self):
        def handle_result(result):
            if result:
                source, target, note, _, action = result
                if action == "save":
                    table = self.query_one("#dict-table", DataTable)
                    table.add_row(source, target, note)
        
        self.app.push_screen(DictionaryEditScreen(), handle_result)

    @on(Button.Pressed, "#save-settings")
    def save_settings(self):
        config = config_manager.get_config()
        
        # API
        config["api"]["base_url"] = self.query_one("#api_url", Input).value
        
        new_key = self.query_one("#api_key", Input).value
        if new_key: # Only update if user entered something
            config["api"]["api_key"] = new_key
            
        config["api"]["model"] = self.query_one("#model_name", Input).value
        
        # Translation
        config["translation"]["use_json_schema"] = self.query_one("#use_json_schema", Switch).value
        config["translation"]["use_stream"] = self.query_one("#use_stream", Switch).value
        config["translation"]["system_prompt"] = self.query_one("#system-prompt", TextArea).text
        config["translation"]["workers_count"] = int(self.query_one("#workers_count", Input).value or 10)
        
        # Output
        if "output" not in config:
            config["output"] = tomlkit.table()
        config["output"]["save_original"] = self.query_one("#save_original", Switch).value
        config["output"]["save_translation"] = self.query_one("#save_translation", Switch).value

        # Dictionary
        table = self.query_one("#dict-table", DataTable)
        new_dict = []
        for row in table.rows:
            # row is a list of values
            # But table.rows returns an iterator of keys? No, let's check docs or assume standard behavior.
            # Actually table.rows is a property that returns a mapping-like object in recent Textual versions?
            # Or we can iterate over row keys.
            pass
        
        # Correct way to iterate rows in DataTable
        # table.rows is {row_key: Row(...)}
        # We need to reconstruct the list of dicts
        
        user_dictionary = tomlkit.aot()
        for row_key in table.rows:
            row_data = table.get_row(row_key)
            item = tomlkit.table()
            item.add("source", row_data[0])
            item.add("target", row_data[1])
            item.add("note", row_data[2])
            user_dictionary.append(item)
            
        config["user_dictionary"] = user_dictionary
        
        config_manager.save_config(config)
        self.app.pop_screen()
        self.app.notify("设置已保存")

    @on(Button.Pressed, "#cancel-settings")
    def cancel_settings(self):
        self.app.pop_screen()

    def action_cancel(self):
        self.app.pop_screen()
