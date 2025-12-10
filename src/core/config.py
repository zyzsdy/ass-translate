import tomlkit
from pathlib import Path
from typing import Any, Dict, List

CONFIG_PATH = Path("config.toml")

DEFAULT_SYSTEM_PROMPT = """你是一个高水平的翻译家，精通电视剧、广播节目和娱乐视频的翻译字幕制作。
你能将视频中的对话信息精准的翻译成简体中文，简洁，尽最大可能保留原格式，且不失风趣幽默。
提供给你的原文字幕来自语音识别，因此可能有一些错误，请尽可能的推测真实含义。
你需要翻译的文本内容是直播或娱乐节目，内容涉及到偶像、娱乐活动、游戏和日常聊天。

请将下面以JSON格式给出的文本翻译成简体中文。对于JSON中的每一个对象，你都需要将其中的“text”字段翻译成简体中文。
请严格按照给出的例子，返回翻译好的JSON格式，**请只输出JSON内容，不要将JSON包裹在代码块中，也不要包含任何的附加内容**。"""

DEFAULT_USER_PROMPT = """
参考字典：
{{user_dict}}

待翻译内容（JSON格式）：
{{json}}
"""

DEFAULT_CONFIG = {
    "api": {
        "base_url": "https://api.openai.com/v1",
        "api_key": "",
        "model": "gpt-5-mini",
    },
    "translation": {
        "use_json_schema": False,
        "use_stream": False,
        "system_prompt": DEFAULT_SYSTEM_PROMPT,
        "user_prompt": DEFAULT_USER_PROMPT,
        "workers_count": 10
    },
    "output": {
        "save_original": True,
        "save_translation": True,
    },
    "user_dictionary": [
        {
            "source": "LLM",
            "target": "LLM",
            "note": "AI专有名词保留原文不翻译",
        }
    ],
}

class ConfigManager:
    def __init__(self, config_path: Path = CONFIG_PATH):
        self.config_path = config_path
        self._config = self._load_config()

    def _load_config(self) -> tomlkit.TOMLDocument:
        if not self.config_path.exists():
            return self._create_default_config()
        
        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                return tomlkit.load(f)
        except Exception:
            return self._create_default_config()

    def _create_default_config(self) -> tomlkit.TOMLDocument:
        doc = tomlkit.document()
        
        api = tomlkit.table()
        api.add("base_url", DEFAULT_CONFIG["api"]["base_url"])
        api.add("api_key", DEFAULT_CONFIG["api"]["api_key"])
        api.add("model", DEFAULT_CONFIG["api"]["model"])
        doc.add("api", api)

        translation = tomlkit.table()
        translation.add("use_json_schema", DEFAULT_CONFIG["translation"]["use_json_schema"])
        translation.add("use_stream", DEFAULT_CONFIG["translation"]["use_stream"])
        translation.add("system_prompt", DEFAULT_CONFIG["translation"]["system_prompt"])
        translation.add("user_prompt", DEFAULT_CONFIG["translation"]["user_prompt"])
        translation.add("workers_count", DEFAULT_CONFIG["translation"]["workers_count"])
        doc.add("translation", translation)

        output = tomlkit.table()
        output.add("save_original", DEFAULT_CONFIG["output"]["save_original"])
        output.add("save_translation", DEFAULT_CONFIG["output"]["save_translation"])
        doc.add("output", output)

        user_dictionary = tomlkit.aot()
        for item in DEFAULT_CONFIG["user_dictionary"]:
            table = tomlkit.table()
            table.add("source", item["source"])
            table.add("target", item["target"])
            table.add("note", item["note"])
            user_dictionary.append(table)
        doc.add("user_dictionary", user_dictionary)

        self.save_config(doc)
        return doc

    def get_config(self) -> tomlkit.TOMLDocument:
        return self._config

    def save_config(self, config: tomlkit.TOMLDocument = None):
        if config is None:
            config = self._config
        with open(self.config_path, "w", encoding="utf-8") as f:
            tomlkit.dump(config, f)
        self._config = config

    def get(self, key: str, default: Any = None) -> Any:
        keys = key.split(".")
        value = self._config
        for k in keys:
            if hasattr(value, "get"):
                value = value.get(k)
            else:
                return default
        return value if value is not None else default

config_manager = ConfigManager()
