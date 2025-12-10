# ASS Translate

ASS Translate 是一个基于 Textual 构建的终端用户界面 (TUI) 字幕翻译工具。它利用大语言模型 (LLM) 的能力，旨在为字幕组和个人用户提供高质量、可定制的字幕翻译体验。

## ✨ 功能特点

- **多格式支持**：支持读取 ASS、SRT 和 CapCut (JSON) 字幕格式，并可导出为 ASS 或 SRT 格式。
- **现代化 TUI 界面**：基于 Textual 框架，提供流畅的终端操作体验，支持鼠标和键盘操作。
- **LLM 驱动翻译**：支持接入 OpenAI 格式的 API (如 GPT-4, Claude, DeepSeek 等)，利用 AI 理解上下文进行精准翻译。
- **并发翻译**：支持多线程并发请求，大幅提高长视频字幕的翻译速度。
- **用户词典支持**：允许自定义术语表 (User Dictionary)，确保人名、地名和特定梗的翻译一致性。
- **灵活配置**：通过 `config.toml` 轻松配置 API 端点、模型、系统提示词 (System Prompt) 和并发数。
- **批量处理**：智能分批发送字幕文本，优化 Token 使用并保持上下文连贯。

## 🛠️ 安装

### 前置要求

- Python 3.13 或更高版本

### 安装步骤

1. **克隆仓库**
   ```bash
   git clone https://github.com/yourusername/ass-translate.git
   cd ass-translate
   ```

2. **安装依赖**

   本项目使用 `uv` 进行依赖管理。如果你尚未安装 `uv`，请参考 [官方文档](https://github.com/astral-sh/uv) 进行安装。

   ```bash
   uv sync
   ```

## 🚀 启动

在项目根目录下运行以下命令启动程序：

```bash
uv run src/main.py
```

启动后，你可以在 TUI 界面中直接进行配置（如 API Key、模型参数等），也可以手动修改 `config.toml` 文件。

以及：

1. 打开字幕文件。
2. 查看和编辑字幕内容。
3. 启动翻译任务。
4. 导出翻译结果。

可以使用：

```bash
.venv\Script\activate
pyinstaller main.spec
```

进行EXE独立文件的打包。

## 🤝 参与贡献

欢迎提交 Issue 和 Pull Request！

## 📅 未来计划 (Roadmap)

我们计划在未来版本中添加以下功能：

- [ ] **中止 AI 翻译**：在翻译过程中随时暂停或取消任务。
- [ ] **单句翻译**：支持选中特定行进行重新翻译或单独翻译。
- [ ] **增量翻译**：只翻译文件中尚未翻译（空缺）的字幕行，保留已有译文。

---

License: MIT
