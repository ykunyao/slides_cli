# 🎬 slides-cli

> 在终端里播放 Markdown 幻灯片

---

## 为什么做这个

- 厌倦了臃肿的 PPT 软件
- Markdown 写幻灯片更方便
- 终端演示 = 极客范儿拉满
- 开源、轻量、可定制

---

## 功能一览

| 功能 | 说明 |
|------|------|
| 📄 Markdown 渲染 | 标题、列表、表格、代码块 |
| 🌐 HTML 支持 | 自动转 Markdown 再渲染 |
| ⌨️ 键盘导航 | ← → 翻页，纯键盘操作 |
| ✏️ 实时编辑 | 按 `e` 调 VS Code 直接改 |
| 🔄 自动刷新 | 保存后实时重渲染 |

---

## 快捷键

```
← → / j k  翻页
e          编辑源文件 (VS Code)
r          刷新文件
g          跳转到指定页
q          退出
```

---

## 代码块也有语法高亮

```python
def fibonacci(n: int) -> int:
    if n <= 1:
        return n
    a, b = 0, 1
    for _ in range(n - 1):
        a, b = b, a + b
    return b

print(fibonacci(10))  # 55
```

---

## 未来计划

- [ ] 支持 presenter 模式（双屏：终端 + 浏览器预览）
- [ ] 导出为 PDF
- [ ] 自定义主题
- [ ] 演讲者备注
- [ ] 图片渲染（六向素 / kitty 协议）

---

# 🙏 谢谢观看哈哈哈

**slides-cli** — 写 Markdown，播幻灯片

`slides show talk.md`
