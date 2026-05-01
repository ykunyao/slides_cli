# slides-cli 🎬

终端 Markdown/HTML 幻灯片播放器。

用 Markdown 写 PPT，在终端里放，按 `e` 直接调 VS Code 改源文件，保存即刷新。

## 安装

```bash
cd slides-cli
uv pip install -e .
```

## 使用

```bash
# 播放幻灯片
slides show talk.md

# 或者用 uv run（不需要装到系统 PATH）
uv run slides show talk.md

# 支持 HTML 文件（自动转 Markdown）
slides show index.html
```

## 快捷键

| 键 | 功能 |
|---|------|
| ← → / j k / space | 翻页 |
| e | 编辑源文件（调 VS Code，保存后自动刷新） |
| r | 重新加载文件 |
| g | 跳转到指定页 |
| q | 退出 |

## 分页规则

Markdown 文件：
1. 优先按 `---`（水平线）切页
2. 没有 `---` 则按 `## `（二级标题）切页
3. 都没有就把整个文件当一页

HTML 文件：
1. 按 `<hr>` 切页
2. HTML 标签自动转为 Markdown 再渲染

## 视觉设计

纯白背景（`#fcfcfc`），全屏无边框，内容居中留白。代码块使用亮色模式高亮，语法着色清晰可见。

## 技术栈

- **Textual** — TUI 框架（键盘交互、布局、模态框）
- **Rich** — Markdown 渲染（标题、表格、代码高亮）
- **html2text** — HTML → Markdown 转换
- **uv** — Python 包管理
