# 公众号写作与石墨极简排版

`weiqing-graphite-writer` 把公众号写作、图表和排版放在同一个 Skill 里。给主题可以写新稿，给现成文章可以按要求润色或只排版。已有 Markdown 时，也可以直接用命令生成正文和可复制预览。

[查看示例源稿](examples/石墨极简_效果示例.md) · [查看生成的正文](examples/石墨极简_效果示例.html) · [阅读 Skill](SKILL.md)

## 安装

需要 Python 3.10 或以上。以下示例用 Windows PowerShell。其他系统可克隆到 `~/.agents/skills/weiqing-graphite-writer`，将 `py -3` 换成 `python3`。

```powershell
$skill = "$env:USERPROFILE\.agents\skills\weiqing-graphite-writer"
git clone https://github.com/weiqing010305-art/weiqing-graphite-writer-skill.git "$skill"
Set-Location -LiteralPath $skill
py -3 -m pip install -r requirements.txt
```

已有同名目录时先保留本地修改。Git 安装可在该目录运行 `git pull --ff-only`，然后更新依赖。校验和预览已有 HTML 只用 Python 标准库。Markdown 排版依赖 markdown-it-py，绘制流程图另需 Pillow。

## 直接让助手处理

```text
用 $weiqing-graphite-writer 给新手写一篇公众号教程，讲怎么把会议纪要变成行动清单。配流程图，给我可复制预览。
用 $weiqing-graphite-writer 润色这篇文章的开头，保留后面的数据和引语，排好版。
用 $weiqing-graphite-writer 只排版这份 Word 稿，不改原文，不添加署名和关注提示。
```

Word、PDF 和纯文本由助手先整理成 Markdown。新写的常规长文默认配 3–5 张实际图片，至少一张信息图。只排版时保留原图。选题、事实核对和图表来源要求见[写作指南](references/writing-guide.md)。

## 用命令排版

在仓库根目录执行以下命令，稿件和相对路径图片放在同一份交付目录内。

```powershell
py -3 scripts/build_article.py "稿件.md"
```

命令检查正文和本地图片路径，生成同目录下的 `稿件.html` 和 `稿件_预览.html`。默认保护已有文件，确认可以重新生成两个 HTML 时加 `--force`。

- 首个一级标题或仅含 `title` 的头部元数据用作平台标题。二级标题自动编号，三级标题显示为小节。需要逐字保留标题时加 `--no-numbering`，不会添加数字或结语标记。
- 支持引用、列表、表格、链接、代码、图片、加粗、删除线，以及简单的 `++下划线++`、`<u>下划线</u>` 和 `==高亮==`。独立图片的非空说明会成为图注。
- 复杂布局、多字段元数据和嵌套标记需人工检查。原始 HTML 默认作为文字显示。需要定制时参照[组件库](references/theme-graphite-minimal.md)。
- 用浏览器打开预览，桌面可切到 375px。点击“复制到公众号”后粘贴到编辑器。如果自动复制失败，直接按 Ctrl/⌘+C 复制已选中的正文。标题单独填写。**本地图要另行上传**，外链也要核对实际粘贴效果。

已有干净的 HTML 正文片段时，直接运行以下命令。预览外壳含工具栏，不能用作校验输入。

```powershell
py -3 scripts/validate_gzh_html.py "稿件.html"
py -3 scripts/wrap_preview.py "稿件.html"
```

校验器遇到错误返回 1，输入读取失败返回 2。使用 `--strict` 时警告也返回 1，包括本地图片上传提醒。预览脚本拒绝覆盖已有文件，可用第二个参数指定新文件名。

## 复现带图示例

下载仓库后，用浏览器打开 [示例预览](examples/石墨极简_效果示例_预览.html)，保留旁边的 `images/` 目录。GitHub 在线文件页展示 HTML 源码。可编辑 [流程图输入](examples/sources/flow.json) 再运行以下命令。

```powershell
py -3 -m pip install "Pillow>=10"
py -3 scripts/draw_flow.py examples/sources/flow.json examples/images/flow.png --force
py -3 scripts/build_article.py examples/石墨极简_效果示例.md --force
```

找不到中文字体时给绘图命令加 `--font "字体文件路径"`。可用 `py -3 -m unittest discover -s tests` 跑自动化测试，另有 `node tests/test_clipboard.cjs` 测试剪贴板回退逻辑。

## 来源与许可

组件库改编自 gzh-design（甲木 × 摸鱼小李），原 AGPL-3.0 许可证见 [LICENSE-gzh-design.txt](LICENSE-gzh-design.txt)。
