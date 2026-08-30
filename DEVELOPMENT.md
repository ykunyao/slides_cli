# DEVELOPMENT.md — slides-cli

## 项目概述

终端 Markdown/HTML 幻灯片播放器。用 Markdown 写 PPT，在终端里播放，支持键盘翻页、实时编辑、HTML 自动转换。

## 技术选型

| 层 | 选择 | 理由 |
|---|---|---|
| TUI 框架 | Textual | 成熟的 Python TUI 库，内置 Markdown 组件、键盘绑定、模态框 |
| Markdown 渲染 | Rich (Textual 内置) | 标题、表格、代码高亮全部支持 |
| HTML 转换 | html2text | 将 HTML 还原为 Markdown，复用 Markdown 渲染管线 |
| 包管理 | uv | 快，现代 Python 包管理工具 |
| 编辑器集成 | watchfiles | 非阻塞打开编辑器，监听保存事件实时重渲染 |

## 开发流程

### 1. 项目初始化

```bash
uv init slides-cli --package
uv add textual html2text
```

### 2. 模块设计

```
src/slides_cli/
├── __init__.py       # 包入口
├── __main__.py       # python -m slides_cli
├── cli.py            # argparse CLI 入口
├── app.py            # Textual 应用（翻页/编辑/跳转/刷新）
└── parser.py         # 文件分页解析 + HTML→Markdown
```

### 3. 分页策略

**Markdown 文件：**
1. 优先按独立成行的 `---` 切页（显式水平线分隔）
2. 没有则按 `## ` 切页（二级标题作为幻灯片边界）
3. 再没有就把整个文件当一页
4. 代码块（``` / ~~~ 围栏）内的 `---` 和 `## ` 不参与分页

**文件读取：**
按 UTF-8（含 BOM）→ GB18030（GBK/GB2312 超集）顺序解码，失败时用替换字符兜底，GBK 编码的中文文件也能正常打开。

**HTML 文件：**
1. 先按 `<hr>` 切页（替换为 `\n---\n`）
2. 用 html2text 将 HTML 转为 Markdown
3. 走 Markdown 分页逻辑

### 4. TUI 实现

- `SlideApp` 继承 `textual.app.App`
- `Markdown` 组件渲染当前幻灯片内容
- `VerticalScroll` 包裹 Markdown，支持长内容滚动
- 隐藏 Header，幻灯片撑满全屏
- 纯白背景 (`#fcfcfc`)，无边框，左右留白 6 格
- 底部 `Static` 显示页码状态和快捷键提示
- `GotoScreen` 继承 `ModalScreen`，用 `Input` 组件实现页码输入
- 强制 `self.dark = False` 让代码高亮适配亮色背景

键盘绑定：
```
← → / j k    翻页
e            编辑源文件（调 VS Code --wait）
r            重新加载文件
g            弹模态框跳转页码
q            退出
```

### 5. 编辑功能

按 `e` 执行：
1. 检查 `$EDITOR` / `$VISUAL` 环境变量
2. 回退到 `_find_vscode()` 自动搜索 VS Code 安装路径
3. 用 `Popen` 非阻塞启动编辑器（不再 `--wait` 阻塞 TUI），编辑与预览并行
4. 后台 worker 用 watchfiles 监听源文件所在目录，过滤出本文件的保存事件，去抖 250ms 后重新解析并刷新当前页
5. 解析失败（文件写到一半）自动重试一次，仍失败则保持旧内容，可用 `r` 手动刷新
6. 编辑器已打开时重复按 `e` 不会重复启动

## 遇到的问题

### 问题 1：uv_build 包名与目录名不匹配

**现象：** 把 `src/slides_cli/` 重命名为 `src/slides/` 后，`uv pip install -e .` 报错 `Expected a Python module at: src\slides_cli\__init__.py`

**原因：** uv_build 后端从项目名 `slides-cli` 推导出包目录名 `slides_cli`（连字符→下划线），不会自动发现改名后的目录。

**解决：** 保持 `src/slides_cli/` 目录名不变，pyproject.toml 中入口点写 `slides_cli.cli:main`。

### 问题 2：`slides` 命令不在 PATH 中

**现象：** 安装后直接执行 `slides --help` 报 `command not found`。

**原因：** `uv pip install -e .` 安装到项目虚拟环境，但虚拟环境的 bin 目录不在当前 shell 的 PATH 中。

**解决：** 使用 `uv run slides` 代替直接调用。`uv run` 会自动激活虚拟环境并执行命令。

### 问题 3：Textual 8.2.5 不支持 Markdown(code_theme=...)

**现象：** `Markdown("", code_theme="one-dark")` 抛出 `TypeError: got an unexpected keyword argument 'code_theme'`。

**原因：** `code_theme` 参数是 Textual 8.3+ 才加入的构造参数。8.2.5 版本中，代码高亮主题通过 `HighlightTheme` 类（基于 Textual CSS 变量）控制，无法在 Markdown 组件构造时直接传入。

**解决：** 放弃传入 `code_theme`，改用 `self.dark = False` 强制亮色模式。亮色模式下 Textual 的 CSS 变量（`$text-primary`、`$text-success` 等）自动适配白色背景，代码高亮颜色自然可读。

### 问题 4：终端暗色模式与白色背景的 CSS 变量冲突

**现象：** 白色背景下代码块语法高亮颜色极淡，几乎看不清。

**原因：** Textual 自动检测终端主题，检测到暗色终端后应用 dark mode，CSS 变量 `$text-primary` 等被设为浅色值（适合黑底）。即使 CSS 中手动设 `background: #ffffff`，颜色变量仍然是暗色主题的值，导致浅色文字在白色背景上不可见。

**解决：** 在 `on_mount()` 中设置 `self.dark = False`，强制亮色模式。Textual 的 `current_theme.dark` 影响代码块高亮主题选择（`ANSILightHighlightTheme` vs `ANSIDarkHighlightTheme`），也影响 CSS 变量值。

### 问题 6：`uv tool install` 后命令仍不在 PATH

**现象：** `uv tool install .` 成功，但直接执行 `slides` 报 `command not found`。

**原因：** `uv tool install` 把可执行文件装到 `~/.local/bin`，但这个路径不一定在 PATH 中。Windows 的 MSYS2/Git Bash 环境下，`.local/bin` 通常不在默认 PATH。

**解决：** 执行 `uv tool update-shell`，它会自动修改 shell 配置文件（`.bashrc` 或 `.bash_profile`），把 `~/.local/bin` 加入 PATH。新终端窗口自动生效。

### 问题 5：Windows 上 VS Code `code` 命令是 sh 脚本

**现象：** Textual 中按 `e` 编辑报 `FileNotFoundError`，但终端中 `code` 命令正常。

**原因：** MSYS2/MinGW 环境下的 `code` 是一个 sh 脚本（`#!/usr/bin/env sh`），只能被 bash 执行。Python `subprocess.run()` 在 Windows 上无法直接运行 sh 脚本。需要调用同目录下的 `code.cmd`（Windows 批处理版本）。

**解决：** 编写 `_find_vscode()` 函数，优先级：
1. `shutil.which("code.cmd")` / `shutil.which("code")` — PATH 中的 Windows 可执行版本
2. `%LOCALAPPDATA%\Programs\Microsoft VS Code\bin\code.cmd`（含 Insiders 版）
3. `%ProgramFiles%` / `%ProgramFiles(x86)%` 下的安装路径
4. 找不到则返回 None，由调用方提示设置 `$EDITOR`（便携版安装路径无法穷举，不做硬编码）

## 学到了什么

- **uv_build 的命名约定：** 使用 `uv init --package` 创建的包，build backend 是 `uv_build`，它会严格根据 `[project] name` 推导模块目录名（连字符→下划线）。要改目录名的话需要换 hatchling 或 setuptools 后端。
- **uv run 的用法：** 在 uv 管理的项目中，`uv run <command>` 比 `pip install -e .` 后直接调命令更可靠，它自动处理虚拟环境激活和 PATH 注入。
- **Textual 的组件层级：** Markdown 组件不直接支持滚动，需要包一层 `VerticalScroll`。模态框用 `ModalScreen` + `push_screen` + 回调函数实现。
- **VS Code `--wait` 参数：** `code --wait <file>` 会阻塞直到文件关闭，适合做"编辑完再继续"的工作流，等效于 `$EDITOR` 的行为。
- **html2text 的取舍：** html2text 适合简单 HTML 的转换，但复杂嵌套布局会丢失结构。对于幻灯片场景（主要是语义标签 + `<hr>` 分隔）够用。
- **Textual 的 dark/light 模式与 CSS 变量：** Textual 根据终端主题自动选择 dark/light 模式，这影响全局 CSS 变量值。手动改 CSS `background` 不会改变模式检测结果，必须用 `self.dark = False` 显式切换。代码高亮主题 (`HighlightTheme`) 依赖这些 CSS 变量，所以改背景色必须配合模式切换。
- **Windows 下 sh 脚本 vs .cmd：** Python `subprocess` 在 Windows 上不能直接执行 sh 脚本。MSYS2 环境中的命令行工具通常提供 `.cmd` 后缀的 Windows 版本，调用时必须找到对应的 Windows 可执行文件。
- **Textual 版本差异：** 8.2.5 的 Markdown 组件没有 `code_theme` 参数（8.3+ 才有）。遇到 API 缺失时，优先检查版本兼容性和内部实现，而不是硬用不存在的参数。
- **`uv tool install` vs `uv pip install -e .`：** 前者是全局安装，可执行文件放到 `~/.local/bin`，适合终端工具分发；后者是开发模式安装到项目 venv，只有 `uv run` 或激活 venv 后才能用。用于 CLI 工具时优先用 `uv tool install`。
- **`uv tool update-shell`：** `uv tool install` 不会自动修改 PATH，需要手动运行 `uv tool update-shell` 把 `~/.local/bin` 注入 shell 配置。新终端窗口自动生效，当前窗口需 `export PATH="$HOME/.local/bin:$PATH"`。
