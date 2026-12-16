# 公众号写作与石墨极简排版

`weiqing-graphite-writer` 把公众号写作、封面、图表和排版放在同一个 Skill 里。给主题可以写新稿，给现成文章可以按要求润色或只排版。已有 Markdown 时，也可以直接用命令生成正文和可复制预览。

[查看示例源稿](examples/石墨极简_效果示例.md) · [查看生成的正文](examples/石墨极简_效果示例.html) · [阅读 Skill](SKILL.md)

![公众号配图，手机上看得清吗？](examples/石墨极简_效果示例_封面.png)

## 安装

需要 Python 3.10 或以上。以下示例用 Windows PowerShell。其他系统可克隆到 `~/.agents/skills/weiqing-graphite-writer`，将 `py -3` 换成 `python3`。

```powershell
$skill = "$env:USERPROFILE\.agents\skills\weiqing-graphite-writer"
git clone https://github.com/weiqing010305-art/weiqing-graphite-writer-skill.git "$skill"
Set-Location -LiteralPath $skill
py -3 -m pip install -r requirements.txt
```

已有同名目录时先保留本地修改。Git 安装可在该目录运行 `git pull --ff-only`，然后更新依赖。校验和预览已有 HTML 只用 Python 标准库。依赖清单包含 Markdown 解析器 markdown-it-py 和用于绘制封面、流程图的 Pillow。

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

命令检查正文和本地图片路径，生成同目录下的 `稿件_封面.png`、`稿件.html` 和 `稿件_预览.html`。默认保护已有文件，确认可以重新生成所有产物时加 `--force`。

### 2.35∶1 公众号封面

封面固定为 **1880 × 800 像素**。预览顶部可单独复制或下载，点击“复制到公众号”时正文仍以 QUOTE 开篇。

- 让助手写稿时，它会根据主题和正文选择封面文案与插画。生图工具不可用时可交付文字版。
- 单独运行脚本时，默认从标题、章节或开场句取材生成文字封面。用 `--cover-title` 指定短标题，用 `--cover-art` 加入主题插画，推荐白底方图。脚本不会联网生成插画。
- 使用 `--font "字体文件路径"` 指定中文字体。无需封面时用 `--no-cover`。已有正文 HTML 时，`wrap_preview.py` 可通过 `--cover "封面.png"` 加载同一比例的封面。

### 正文和预览

- 首个一级标题或仅含 `title` 的头部元数据用作平台标题。开头的 `> 引言` 或首个普通文字段落会排成 QUOTE 引言卡。以章节、图片等开头时，从后续文字段落摘取首句，原段保留。也可以使用 `--quote "一句开场引言"` 添加引言卡。二级标题自动编号，三级标题显示为小节。需要逐字保留标题时加 `--no-numbering`，不会添加数字或结语标记。
- 支持引用、列表、表格、链接、代码、图片、加粗、删除线，以及简单的 `++下划线++`、`<u>下划线</u>` 和 `==高亮==`。独立图片的非空说明会成为图注。
- 复杂布局、多字段元数据和嵌套标记需人工检查。原始 HTML 默认作为文字显示。需要定制时参照[组件库](references/theme-graphite-minimal.md)。
- 用浏览器打开预览，桌面可切到 375px。点击“复制到公众号”后粘贴到编辑器。如果自动复制失败，直接按 Ctrl/⌘+C 复制已选中的正文。标题单独填写。**图文可一起复制**。若编辑器漏图，点击预览里的图片或“复制图片 N”，再到对应位置粘贴。
- 预览会嵌入稿件目录及其子目录中的 PNG、JPEG、GIF、WebP，可以单文件分享。干净正文仍使用原路径。单图复制输出 PNG，动图只复制静态帧。外链保留原地址，受跨域限制时可右键复制图像。微信编辑器可能过滤图片，请核对粘贴结果，必要时使用原文件。

已有干净的 HTML 正文片段时，直接运行以下命令。预览外壳含工具栏，不能用作校验输入。

```powershell
py -3 scripts/validate_gzh_html.py "稿件.html"
py -3 scripts/wrap_preview.py "稿件.html"
```

校验器遇到错误返回 1，输入读取失败返回 2。使用 `--strict` 时警告也返回 1，包括图片粘贴检查提醒。预览脚本拒绝覆盖已有文件，可用第二个参数指定新文件名。

## 复现带图示例

下载仓库后，用浏览器打开 [示例预览](examples/石墨极简_效果示例_预览.html)。示例预览已内嵌封面和流程图，重新生成时需保留 `images/` 和 `sources/` 目录。GitHub 在线文件页展示 HTML 源码。可编辑 [流程图输入](examples/sources/flow.json) 再运行以下命令。

```powershell
py -3 scripts/draw_flow.py examples/sources/flow.json examples/images/flow.png --force
py -3 scripts/build_article.py examples/石墨极简_效果示例.md --cover-title "公众号配图，手机上看得清吗？" --cover-art examples/sources/cover-art.png --force
```

找不到中文字体时给绘图命令加 `--font "字体文件路径"`。可用 `py -3 -m unittest discover -s tests` 跑自动化测试，另有 `node tests/test_clipboard.cjs` 测试剪贴板回退逻辑。装有 Playwright 和 Chromium 时，运行 `node tests/test_preview.cjs` 可验证浏览器内粘贴和单图复制，测试会拦截剪贴板写入。

## 来源与许可

组件库改编自 gzh-design（甲木 × 摸鱼小李），原 AGPL-3.0 许可证见 [LICENSE-gzh-design.txt](LICENSE-gzh-design.txt)。
