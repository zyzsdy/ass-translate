from textual.app import ComposeResult
from textual.message import Message
from textual.screen import Screen, ModalScreen
from textual.widgets import Header, Footer, Button, DataTable, Input, Label, Select, ProgressBar
from textual.containers import Vertical, Horizontal, Grid
from rich.text import Text
from textual import on, work
from pathlib import Path
import time
import threading
from core.config import ConfigManager
from core.exporter import gen_ass, gen_srt
from core.translator import Translator
from .file_save import FileSaveScreen
from .settings import SettingsScreen

class EditDialog(ModalScreen):
    BINDINGS = [
        ("escape", "cancel", "取消"),
    ]

    CSS = """
    EditDialog {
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

    #dialog Label {
        column-span: 2;
        height: 1;
        margin-top: 1;
    }

    #dialog Input {
        column-span: 2;
        margin-bottom: 1;
    }
    
    .time-input {
        column-span: 1;
    }

    #buttons {
        column-span: 2;
        align: center middle;
        margin-top: 1;
    }

    #buttons Button {
        margin: 0 1;
    }
    """

    def __init__(self, row_key, start, end, original, translated):
        super().__init__()
        self.row_key = row_key
        self.start_time = start
        self.end_time = end
        self.original_text = original
        self.translated_text = translated

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Label("开始时间:")
            yield Input(str(self.start_time), id="start", classes="time-input")
            yield Label("结束时间:")
            yield Input(str(self.end_time), id="end", classes="time-input")
            
            yield Label("原文:")
            yield Input(str(self.original_text), id="original")
            
            yield Label("译文:")
            yield Input(str(self.translated_text), id="translated")

            with Horizontal(id="buttons"):
                yield Button("保存", variant="primary", id="save")
                yield Button("删除", variant="error", id="delete")
                yield Button("取消", id="cancel")

    @on(Button.Pressed, "#save")
    def on_save(self):
        start = self.query_one("#start", Input).value
        end = self.query_one("#end", Input).value
        original = self.query_one("#original", Input).value
        translated = self.query_one("#translated", Input).value
        self.dismiss({"action": "save", "key": self.row_key, "data": (start, end, original, translated)})

    @on(Button.Pressed, "#delete")
    def on_delete(self):
        self.dismiss({"action": "delete", "key": self.row_key})

    @on(Button.Pressed, "#cancel")
    def on_cancel(self):
        self.dismiss(None)

    def action_cancel(self):
        self.dismiss(None)


class ConfirmDialog(ModalScreen):
    CSS = """
    ConfirmDialog {
        align: center middle;
    }

    #dialog {
        width: 60;
        height: auto;
        border: thick $background 80%;
        background: $surface;
        padding: 1 2;
    }

    #question {
        width: 100%;
        content-align: center middle;
        margin-top: 1;
        margin-bottom: 2;
        color: #ffffff;
    }

    #buttons {
        width: 100%;
        align: center middle;
        height: auto;
    }

    #buttons Button {
        margin: 0 2;
    }
    """

    def __init__(self, message: str):
        super().__init__()
        self.message = message

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Label(self.message, id="question")
            with Horizontal(id="buttons"):
                yield Button("确定", variant="primary", id="confirm")
                yield Button("取消", id="cancel")

    @on(Button.Pressed, "#confirm")
    def on_confirm(self):
        self.dismiss(True)

    @on(Button.Pressed, "#cancel")
    def on_cancel(self):
        self.dismiss(False)


class SubtitleTable(DataTable):
    class EditRow(Message):
        def __init__(self, row_key):
            self.row_key = row_key
            super().__init__()

    BINDINGS = [
        ("enter", "edit_row", "编辑"),
    ]

    def action_edit_row(self):
        if self.cursor_coordinate:
            row_key = self.coordinate_to_cell_key(self.cursor_coordinate).row_key
            self.post_message(self.EditRow(row_key))


class EditScreen(Screen):
    CSS = """
    #top-bar {
        height: auto;
        dock: top;
        margin-top: 1;
        background: $surface;
        border-bottom: solid $accent;
    }

    .bar-row {
        height: auto;
        margin-bottom: 1;
        align-vertical: middle;
    }

    #top-bar Label {
        margin-right: 1;
    }

    #save-path-input {
        width: 1fr;
    }

    #browse-save-btn {
        min-width: 8;
        margin-left: 1;
    }

    #output-type-select {
        width: 20;
        margin-right: 2;
    }

    DataTable {
        width: 100%;
        height: 1fr;
    }

    #progress-container {
        height: auto;
        dock: bottom;
        margin: 0 1 1 1;
    }

    #progress {
        width: 1fr;
    }

    #progress-stats {
        width: auto;
        margin-left: 1;
        padding-right: 2;
    }
    """

    OUTPUT_TYPES = [
        ("ASS", "ass"),
        ("SRT", "srt"),
    ]

    BINDINGS = [
        ("escape", "back_to_main", "返回主界面"),
        ("n", "merge_next", "与下一条合并"),
        ("ctrl+o", "open_settings", "打开设置"),
        ("ctrl+z", "undo", "撤销"),
        ("ctrl+s", "save", "保存"),
    ]

    def __init__(self, subtitles, original_path):
        super().__init__()
        self.subtitles = subtitles
        self.original_path = Path(original_path)
        stem = self.original_path.stem
        self.default_save_path = self.original_path.parent / f"{stem}_translated.ass"
        self.history = []

    def compose(self) -> ComposeResult:
        yield Header()
        with Vertical(id="top-bar"):
            with Horizontal(classes="bar-row"):
                yield Label("输出类型:")
                yield Select(self.OUTPUT_TYPES, value="ass", id="output-type-select", allow_blank=False)
                
                yield Label("保存路径:")
                yield Input(str(self.default_save_path), id="save-path-input")
                yield Button("浏览", id="browse-save-btn")
                
                yield Button("开始翻译", variant="primary", id="start-translate-btn")

        yield SubtitleTable(cursor_type="row")
        with Horizontal(id="progress-container"):
            yield ProgressBar(total=100, show_eta=False, id="progress")
            yield Label("", id="progress-stats")
        yield Footer()

    def on_mount(self):
        table = self.query_one(DataTable)
        table.add_columns("开始时间", "结束时间", "原文                                 ", "译文                                 ")
        
        for i, sub in enumerate(self.subtitles):
            # We use the index as the row key
            label = Text(str(i + 1), style="#888888 bold")
            table.add_row(
                sub['start'],
                sub['end'],
                sub['original_text'],
                sub['translated_text'],
                key=str(i),
                label=label
            )

    @on(Select.Changed, "#output-type-select")
    def on_type_changed(self, event: Select.Changed):
        # Update extension in save path
        current_path = Path(self.query_one("#save-path-input").value)
        new_ext = f".{event.value}"
        if current_path.suffix != new_ext:
            new_path = current_path.with_suffix(new_ext)
            self.query_one("#save-path-input").value = str(new_path)

    @on(Button.Pressed, "#browse-save-btn")
    def on_browse(self):
        # Use FileSaveScreen
        current_path = Path(self.query_one("#save-path-input").value)
        default_filename = current_path.name
        initial_dir = str(current_path.parent)
        
        self.app.push_screen(
            FileSaveScreen(initial_path=initial_dir, default_filename=default_filename), 
            self.on_save_path_selected
        )

    def on_save_path_selected(self, path: str):
        if path:
            self.query_one("#save-path-input").value = path

    @on(Button.Pressed, "#start-translate-btn")
    def on_start_translate(self):
        btn = self.query_one("#start-translate-btn", Button)
        if str(btn.label) == "重新翻译":
            self.app.push_screen(ConfirmDialog("重新翻译将清空当前已有译文，是否继续"), self.on_retranslate_confirm)
        elif str(btn.label) == "停止翻译":
            self.stop_translation()
        else:
            self.start_translation()

    def stop_translation(self):
        if hasattr(self, 'cancel_event'):
            self.cancel_event.set()
        
        btn = self.query_one("#start-translate-btn", Button)
        btn.disabled = True
        btn.label = "正在停止..."

    def on_retranslate_confirm(self, confirm: bool):
        if confirm:
            self.start_translation()

    def update_progress_stats(self):
        if not hasattr(self, 'translation_start_time'):
            return
            
        elapsed = time.time() - self.translation_start_time
        elapsed_str = time.strftime("%H:%M:%S", time.gmtime(elapsed))
        
        if self.completed_batches > 0:
            avg_time_per_batch = elapsed / self.completed_batches
            remaining_batches = self.total_batches - self.completed_batches
            eta_seconds = avg_time_per_batch * remaining_batches
            eta_str = time.strftime("%H:%M:%S", time.gmtime(eta_seconds))
        else:
            eta_str = "--:--:--"
            
        stats_text = f"{self.completed_batches}/{self.total_batches} | 耗时: {elapsed_str} | ETA: {eta_str}"
        self.query_one("#progress-stats", Label).update(stats_text)

    def start_translation(self):
        # Clear undo history
        self.history = []
        
        # Update button
        btn = self.query_one("#start-translate-btn", Button)
        btn.label = "停止翻译"
        btn.variant = "error"
        
        # Get data
        table = self.query_one(DataTable)
        subtitles = []
        row_keys = []
        for key in table.rows:
            row_data = table.get_row(key)
            subtitles.append({
                'original_text': row_data[2],
                'translated_text': row_data[3]
            })
            row_keys.append(key)
            
        # Reset progress bar
        progress = self.query_one("#progress", ProgressBar)
        total_batches = (len(subtitles) + 9) // 10
        progress.update(total=total_batches, progress=0)

        # Initialize stats
        self.total_batches = total_batches
        self.completed_batches = 0
        self.translation_start_time = time.time()
        self.update_progress_stats()
        
        # Start timer for updating stats every second
        if hasattr(self, 'stats_timer') and self.stats_timer:
            self.stats_timer.stop()
        self.stats_timer = self.set_interval(1.0, self.update_progress_stats)

        self.cancel_event = threading.Event()
        self.translation_worker(subtitles, row_keys, self.cancel_event)

    @work(thread=True)
    def translation_worker(self, subtitles, row_keys, cancel_event):
        translator = Translator()
        
        for batch_result, start_index in translator.translate_ass(subtitles, cancel_event):
            if isinstance(batch_result, Exception):
                self.app.call_from_thread(self.show_error, str(batch_result))
            else:
                self.app.call_from_thread(self.update_translation_batch, batch_result, start_index, row_keys)
            
        self.app.call_from_thread(self.on_translation_finished)

    def update_translation_batch(self, batch_result, start_index, row_keys):
        table = self.query_one(DataTable)
        progress = self.query_one("#progress", ProgressBar)
        
        # Update table
        col_keys = list(table.columns.keys())
        trans_col_key = col_keys[3] # 4th column is translated text
        
        for i, item in enumerate(batch_result):
            if start_index + i < len(row_keys):
                row_key = row_keys[start_index + i]
                try:
                    table.update_cell(row_key, trans_col_key, item['translated_text'])
                except Exception:
                    # Row might have been deleted
                    pass
        
        # Update progress
        progress.advance(1)
        self.completed_batches += 1
        self.update_progress_stats()
        table.refresh(layout=True)

    def on_translation_finished(self):
        if hasattr(self, 'stats_timer') and self.stats_timer:
            self.stats_timer.stop()
            self.stats_timer = None
            
        btn = self.query_one("#start-translate-btn", Button)
        btn.disabled = False
        btn.label = "重新翻译"
        btn.variant = "primary"
        
        if hasattr(self, 'cancel_event') and self.cancel_event.is_set():
            self.notify("翻译已停止")
        else:
            self.notify("翻译完成")

    def show_error(self, message):
        self.notify(message, severity="error")

    @on(SubtitleTable.EditRow)
    def on_edit_row(self, event: SubtitleTable.EditRow):
        row_key = event.row_key
        table = self.query_one(DataTable)
        row_data = table.get_row(row_key)
        # row_data is a list of values
        start, end, original, translated = row_data
        
        self.app.push_screen(
            EditDialog(row_key, start, end, original, translated),
            self.on_dialog_result
        )

    def on_dialog_result(self, result):
        if not result:
            return
        
        action = result.get("action")
        key = result.get("key")
        
        table = self.query_one(DataTable)
        
        if action in ["delete", "save"]:
            self.save_snapshot()
        
        if action == "delete":
            table.remove_row(key)
        elif action == "save":
            data = result.get("data")
            cols = list(table.columns.values())

            col_keys = [col.key for col in cols]
            table.update_cell(key, col_keys[0], data[0])
            table.update_cell(key, col_keys[1], data[1])
            table.update_cell(key, col_keys[2], data[2])
            table.update_cell(key, col_keys[3], data[3])

    def save_snapshot(self):
        table = self.query_one(DataTable)
        snapshot = []
        # table.rows is an OrderedDict
        for key in table.rows:
            row_data = table.get_row(key)
            snapshot.append((key, row_data))
        
        self.history.append({
            'rows': snapshot,
            'cursor': table.cursor_row
        })
        
        if len(self.history) > 1000:
            self.history.pop(0)

    def action_undo(self):
        if not self.history:
            self.notify("没有可撤销的操作")
            return

        state = self.history.pop()
        self.restore_snapshot(state)
        self.notify("撤销成功")

    def action_save(self):
        save_path = self.query_one("#save-path-input").value
        output_type = self.query_one("#output-type-select").value
        
        if not save_path:
            self.notify("请选择保存路径", severity="error")
            return

        config = ConfigManager()._config
        save_original = config["output"]["save_original"]
        save_translation = config["output"]["save_translation"]
        
        if not save_original and not save_translation:
            self.notify("配置错误：原文和译文均设置为不保存", severity="error")
            return

        table = self.query_one(DataTable)
        subtitles = []
        for key in table.rows:
            row_data = table.get_row(key)
            subtitles.append({
                'start': row_data[0],
                'end': row_data[1],
                'original_text': row_data[2],
                'translated_text': row_data[3]
            })
            
        try:
            if output_type == "ass":
                gen_ass(subtitles, save_path, save_original, save_translation)
            elif output_type == "srt":
                gen_srt(subtitles, save_path, save_original, save_translation)
            
            self.notify(f"字幕文件已保存在 {save_path}")
        except Exception as e:
            self.notify(f"保存失败: {str(e)}", severity="error")

    def restore_snapshot(self, state):
        table = self.query_one(DataTable)
        table.clear()
        
        rows = state['rows']
        cursor = state['cursor']
        
        for i, (key, data) in enumerate(rows):
            label = Text(str(i + 1), style="#888888 bold")
            table.add_row(*data, key=key, label=label)
            
        if cursor is not None and cursor < len(rows):
            table.move_cursor(row=cursor)

    def action_back_to_main(self) -> None:
        def check_confirm(confirm: bool) -> None:
            if confirm:
                self.app.pop_screen()
        
        self.app.push_screen(ConfirmDialog("已编辑的内容将被放弃，确定要返回吗？"), check_confirm)

    def action_open_settings(self) -> None:
        self.app.push_screen(SettingsScreen())

    def action_merge_next(self):
        table = self.query_one(DataTable)
        cursor_row = table.cursor_row
        
        if cursor_row is None:
            self.notify("请先选择一行", severity="error")
            return
            
        # table.rows is an OrderedDict, so we can convert keys to list to index them
        row_keys = list(table.rows.keys())
        
        if cursor_row >= len(row_keys) - 1:
            self.notify("没有下一行可以合并", severity="error")
            return

        current_key = row_keys[cursor_row]
        next_key = row_keys[cursor_row + 1]
        
        current_row = table.get_row(current_key)
        next_row = table.get_row(next_key)
        
        self.save_snapshot()
        
        # current_row: [start, end, original, translated]
        new_end = next_row[1]
        new_original = f"{current_row[2]}{next_row[2]}"
        new_translated = f"{current_row[3]}{next_row[3]}"
        
        col_keys = list(table.columns.keys())
        
        table.update_cell(current_key, col_keys[1], new_end)
        table.update_cell(current_key, col_keys[2], new_original)
        table.update_cell(current_key, col_keys[3], new_translated)
        
        table.remove_row(next_key)
        
        # Re-focus the table to ensure cursor stays valid/visible
        table.focus()

