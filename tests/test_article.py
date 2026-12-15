"""Test conversion, the checked-in article and safe rebuilds."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_article import render_markdown
from validate_gzh_html import validate
from wrap_preview import load_template, render_preview


class ArticleTests(unittest.TestCase):
    def test_checked_in_example_is_reproducible(self):
        src = ROOT / "examples/石墨极简_效果示例.md"
        title, body = render_markdown(src.read_text(encoding="utf-8"), src.stem)
        page, warnings = render_preview(body, title, load_template(), source=src)
        self.assertEqual(len(warnings), 1)
        self.assertEqual(src.with_suffix(".html").read_text(encoding="utf-8"), body)
        self.assertEqual(src.with_name(src.stem + "_预览.html").read_text(encoding="utf-8"), page)

    def test_opening_quote_is_unique_and_preserves_source(self):
        for opening in ("> **开场**", "**开场**"):
            _, body = render_markdown(f"# 标题\n\n{opening}\n\n正文。\n\n> 另一次引用", "稿件")
            self.assertEqual(body.count(">QUOTE<"), 1)
            self.assertEqual(body.count("开场"), 1)
            self.assertLess(body.index(">QUOTE<"), body.index("开场"))
            self.assertIn("<strong", body)
            self.assertIn("border-left:3px", body)
            self.assertEqual(validate(body)[:2], ([], []))

    def test_heading_first_uses_an_excerpt_without_losing_original_paragraph(self):
        _, body = render_markdown("## 第一节\n\n**先看这里。**再看示例。", "稿件")
        self.assertLess(body.index(">QUOTE<"), body.index("第一节"))
        self.assertEqual(body.count("先看这里。"), 2)
        self.assertEqual(body.count("再看示例。"), 1)

    def test_explicit_quote_for_image_or_heading_first(self):
        for opening in ("## 章节", "![图](a.png)"):
            _, body = render_markdown(opening, "稿件", quote="A < B")
            self.assertIn(">QUOTE<", body)
            self.assertIn("A &lt; B", body)
            self.assertNotIn("作者", body)

    def test_title_numbering_and_untouched_text(self):
        title, body = render_markdown("# 标题\n\n## 01 原文\n\n保留,标点。\n\n## 结语\n\n完。", "稿")
        self.assertEqual(title, "标题")
        self.assertNotIn(title, body)
        self.assertEqual(body.count("01"), 1)
        self.assertIn("保留,标点。", body)
        self.assertIn("∞", body)
        self.assertNotIn("我是", body)
        self.assertNotIn("点赞", body)
        # The original punctuation is preserved both in the excerpt and in the body.
        errors, warnings, _ = validate(body)
        self.assertFalse(errors)
        self.assertEqual(len(warnings), 2)
        self.assertTrue(all("保留,标点。" in item for item in warnings))

    def test_no_numbering_preserves_heading_text(self):
        _, body = render_markdown("## 前言\n\n## 02 正文\n\n## 结语", "稿", numbering=False)
        self.assertNotIn("01", body)
        self.assertNotIn("∞", body)
        self.assertIn("02 正文", body)

    def test_code_and_plain_html_are_inert(self):
        _, body = render_markdown(
            '---\ntitle: 演示\n---\n<script>bad()</script>\n\n'
            '```python\nif x < 3:\n    print("中文,++")\n\n# end\n```', "稿")
        self.assertNotIn("<script>", body)
        self.assertIn('&lt;script&gt;', body)
        self.assertIn('\u00a0' * 4 + 'print("中文,++")', body)
        self.assertEqual(validate(body)[:2], ([], []))

    def test_inline_and_table(self):
        _, body = render_markdown(
            '++重点++ 与 ==高亮==、~~旧版~~、<u>另一个</u>。\n\n'
            '|列|值|\n|---|---|\n|A|[链接](https://example.com/?a=1&b=2)|\n\n'
            '3. **先读**\n4. `a < b`', "稿")
        for expected in ['border-bottom:2px', 'background:#F4F4F5', 'line-through',
                         '<table', 'a=1&amp;b=2', 'start="3"', '<strong', 'a &lt; b']:
            self.assertIn(expected, body)
        self.assertEqual(validate(body)[:2], ([], []))

    def test_empty_alt_does_not_get_a_caption(self):
        _, body = render_markdown('![](images/a.gif)', "稿")
        self.assertIn('alt=""', body)
        self.assertNotIn('<p ', body)

    def test_failed_build_writes_nothing_and_overwrite_is_explicit(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder) / "有 空格.md"
            body = src.with_suffix(".html")
            preview = src.with_name(src.stem + "_预览.html")

            def build(*flags):
                return subprocess.run([sys.executable, ROOT / "scripts/build_article.py",
                                       src, *flags], capture_output=True).returncode

            src.write_text("![图](missing.png)", encoding="utf-8")
            self.assertNotEqual(build(), 0)
            self.assertFalse(body.exists() or preview.exists())
            src.write_text("原文", encoding="utf-8-sig")
            preview.write_text("保留", encoding="utf-8")
            self.assertNotEqual(build(), 0)
            self.assertFalse(body.exists())
            self.assertEqual(preview.read_text(encoding="utf-8"), "保留")
            self.assertEqual(build("--force"), 0)
            self.assertIn("原文", body.read_text(encoding="utf-8"))
            self.assertIn("原文", preview.read_text(encoding="utf-8"))

    def test_flow_input_and_overflow(self):
        try:
            import PIL
        except ImportError:
            self.skipTest("Pillow not installed")
        from draw_flow import draw, FONTS
        font = next((font for font in FONTS if font.is_file()), None)
        if font is None:
            self.skipTest("No CJK font installed")
        data = json.loads((ROOT / "examples/sources/flow.json").read_text(encoding="utf-8"))
        self.assertEqual(draw(data, font).width, 1200)
        data["steps"][0]["detail"] = "超出边界" * 20
        with self.assertRaises(ValueError):
            draw(data, font)


if __name__ == "__main__":
    unittest.main()
