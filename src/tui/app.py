from textual.app import App
from .screens.main_screen import MainScreen

class AssTranslateApp(App):
    TITLE = "AI ASS Translator"
    
    def on_mount(self) -> None:
        self.push_screen(MainScreen())

def run():
    app = AssTranslateApp()
    app.run()
