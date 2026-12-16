#!/usr/bin/env python3
"""Build a graphite article fragment and a validated preview from Markdown."""
import argparse
import re
import sys
from html import escape
from pathlib import Path

from wrap_preview import load_template, render_preview

try:
    from markdown_it import MarkdownIt
    from markdown_it.tree import SyntaxTreeNode
except ImportError:
    sys.exit("缺少 Markdown 解析器，请运行 python -m pip install -r requirements.txt")

BASE = ("max-width:677px;margin:0 auto;padding:0 10px;box-sizing:border-box;"
        "background:#fff;color:#52525B;font-size:15px;line-height:1.8;letter-spacing:0.3px;"
        "font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Microsoft YaHei',sans-serif;"
        "overflow-wrap:anywhere;")
UNDERLINE = "border-bottom:2px solid #52525B;font-weight:600;color:#27272A;"
HIGHLIGHT = "background:#F4F4F5;padding:1px 4px;color:#27272A;font-weight:600;"
MONO = "font-family:Consolas,Monaco,monospace;"
MARKS = re.compile(r"(\+\+|==)(\S(?:.*?\S)?)\1|<u>(.+?)</u>")
NUMBER = re.compile(r"^(?:\d+[、.)．\s]|[一二三四五六七八九十]+[、.]|第.+?[章节]|[（(]\d+[）)])")
IMAGE = "max-width:100%;height:auto;display:block;margin:0 auto;"


def leaf(text):
    return '<span leaf="">' + escape(text, quote=False) + '</span>'


def marked(text):
    parts = []
    start = 0
    for match in MARKS.finditer(text):
        if match.start() > start:
            parts.append(leaf(text[start:match.start()]))
        style = HIGHLIGHT if match[1] == "==" else UNDERLINE
        parts.append(f'<span style="{style}">{leaf(match[2] or match[3])}</span>')
        start = match.end()
    if start < len(text):
        parts.append(leaf(text[start:]))
    return "".join(parts)


def plain(node):
    if node.type in {"softbreak", "hardbreak"}:
        return " "
    if node.children:
        return "".join(plain(child) for child in node.children)
    return node.content


def inline(node):
    kind = node.type
    if kind == "text":
        return marked(node.content)
    if kind in {"softbreak", "hardbreak"}:
        return '<span leaf=""><br></span>'
    if kind == "code_inline":
        return f'<span style="{MONO}background:#F4F4F5;padding:1px 4px;">{leaf(node.content)}</span>'
    if kind == "image":
        src = escape(node.attrGet("src"))
        return f'<span leaf=""><img alt="{escape(plain(node))}" src="{src}" style="{IMAGE}"></span>'
    inner = "".join(inline(item) for item in node.children)
    if kind == "inline":
        return inner
    if kind == "link":
        href = escape(node.attrGet("href"))
        return f'<a href="{href}" style="color:#3F3F46;text-decoration:underline;">{inner}</a>'
    if kind == "strong":
        return f'<strong style="color:#27272A;">{inner}</strong>'
    if kind == "em":
        return f'<em>{inner}</em>'
    if kind == "s":
        return f'<span style="text-decoration:line-through;color:#71717A;">{inner}</span>'
    raise ValueError(f"未支持的行内标记 {kind}")


def code_block(node):
    label = node.info.strip().split(maxsplit=1)
    header = (f'<p style="margin:0 0 10px;font-size:12px;color:#D4D4D8;">{leaf(label[0])}</p>'
              if label else "")
    rows = []
    for line in node.content.removesuffix("\n").split("\n"):
        text = leaf(line.expandtabs(4).replace(" ", "\u00a0")) if line else '<span leaf=""><br></span>'
        rows.append(f'<p style="margin:0;">{text}</p>')
    return (f'<section style="margin:0 0 22px;background:#27272A;color:#FAFAFA;{MONO}'
            f'font-size:13px;line-height:1.6;padding:14px;border-radius:6px;">'
            + header + "".join(rows) + '</section>')


def heading(node, number, last):
    title = inline(node.children[0])
    if node.tag != "h2":
        return (f'<h4 style="font-size:17px;color:#27272A;border-left:3px solid #52525B;'
                f'padding-left:12px;margin:28px 0 16px;">{title}</h4>')
    text = plain(node).strip()
    mark = "∞" if last and text in {"结语", "写在最后", "尾声", "结尾"} else f"{number:02d}"
    badge = "" if not number or NUMBER.match(text) else (
        f'<p style="color:#D4D4D8;margin:0 0 8px;font-size:24px;line-height:1;font-weight:900;">'
        f'{leaf(mark)}</p>')
    return (f'<section style="margin:40px 0 24px;padding-bottom:16px;border-bottom:1px solid #E4E4E7;">'
            f'{badge}<h3 style="font-size:20px;color:#27272A;line-height:1.4;margin:0;">{title}</h3></section>')


def quote_card(inner):
    return ('<section style="margin:12px 0 32px;padding:24px 18px 2px;'
            'border-top:1px solid #E4E4E7;border-bottom:1px solid #E4E4E7;'
            'font-size:18px;font-weight:700;line-height:1.7;color:#27272A;">'
            '<p style="font-size:11px;color:#71717A;font-weight:500;letter-spacing:3px;'
            'margin:0 0 14px;"><span leaf="">QUOTE</span></p>'
            f'{inner}</section>')


def block(node):
    kind = node.type
    if kind == "paragraph":
        line = node.children[0]
        if len(line.children) == 1 and line.children[0].type == "image":
            alt = plain(line.children[0])
            caption = (f'<p style="font-size:13px;color:#71717A;text-align:center;margin:8px 0 0;">'
                       f'{leaf(alt)}</p>') if alt else ""
            return f'<section style="margin:0 0 24px;">{inline(line)}{caption}</section>'
        margin = "0 0 8px" if node.hidden else "0 0 22px"
        return f'<p style="margin:{margin};">{inline(line)}</p>'
    if kind == "inline":
        return inline(node)
    if kind in {"fence", "code_block"}:
        return code_block(node)
    if kind == "hr":
        return '<section style="height:1px;background:#E4E4E7;margin:32px 0;"><span leaf=""><br></span></section>'
    if kind == "heading":
        return heading(node, 0, False)
    inner = "".join(block(child) for child in node.children)
    if kind == "blockquote":
        return ('<section style="color:#27272A;margin:16px 0 30px;'
                f'border-left:3px solid #52525B;padding:0 0 0 18px;">{inner}</section>')
    if kind in {"ordered_list", "bullet_list"}:
        start = f' start="{int(node.attrGet("start") or 1)}"' if kind == "ordered_list" else ""
        return f'<{node.tag}{start} style="padding-left:24px;margin:0 0 22px;">{inner}</{node.tag}>'
    if kind == "list_item":
        return f'<li>{inner}</li>'
    if kind == "table":
        return ('<section style="overflow-x:auto;margin:0 0 24px;">'
                f'<table style="width:100%;border-collapse:collapse;font-size:14px;">{inner}</table></section>')
    if kind in {"thead", "tbody", "tr"}:
        return f'<{kind}>{inner}</{kind}>'
    if kind in {"th", "td"}:
        style = "background:#27272A;color:white;" if kind == "th" else "border-bottom:1px solid #E4E4E7;"
        align = node.attrGet("style") or "text-align:left"
        return f'<{kind} style="padding:8px;{style}{escape(align)};">{inner}</{kind}>'
    raise ValueError(f"未支持的结构 {kind}")


def opening_quote(nodes, quote):
    """Consume a leading paragraph or quote, never move text out of a later section."""
    if quote and quote.strip():
        return quote_card(f'<p style="margin:0 0 22px;">{leaf(quote.strip())}</p>')
    if nodes and nodes[0].type == "blockquote" and plain(nodes[0]).strip():
        return quote_card("".join(block(child) for child in nodes.pop(0).children))
    for index, node in enumerate(nodes):
        if node.type != "paragraph" or any(child.type == "image" for child in node.walk()):
            continue
        text = plain(node).strip()
        if not text:
            continue
        if index == 0:
            return quote_card(block(nodes.pop(0)))
        # A chapter or figure comes first. Pull an intact sentence from the
        # article as an excerpt and keep its original paragraph in context.
        if any(child.type == "code_inline" for child in node.walk()):
            continue
        text = MARKS.sub(lambda m: m[2] or m[3], text)
        end = re.search(r'[。！？][”’」』]*|[.!?]["\u201d]*(?=\s|$)', text)
        sentence = text[:end.end()] if end else text
        return quote_card(f'<p style="margin:0 0 22px;">{leaf(sentence)}</p>')
    return ""


def parse_article(source, fallback_title):
    # Only a single title field is metadata here. Never drop arbitrary front matter.
    meta = re.match(r"\A---\n[ \t]*title:[ \t]+([^\n]+)\n---(?:\n|$)", source)
    title = fallback_title
    if meta:
        title = meta[1].strip().strip("\"'")
        source = source[meta.end():]
    parser = MarkdownIt("commonmark", {"html": False}).enable(["table", "strikethrough"])
    nodes = SyntaxTreeNode(parser.parse(source)).children
    if nodes and nodes[0].type == "heading" and nodes[0].tag == "h1":
        if not meta or plain(nodes[0]) == title:
            title = plain(nodes.pop(0))
    return title, nodes


def cover_copy(title, nodes, custom_title=None):
    def clean(text):
        return MARKS.sub(lambda m: m[2] or m[3], text).strip()

    headings = [clean(plain(n)) for n in nodes if n.type == "heading" and n.tag == "h2"]
    opener = next((clean(plain(n)) for n in nodes if n.type in ("paragraph", "blockquote")
                   and not any(child.type in ("image", "code_inline") for child in n.walk())), "")
    first_sentence = re.split(r"(?<=[。！？])", opener, maxsplit=1)[0]
    headline = custom_title or clean(title) or (headings[0] if headings else first_sentence)
    return headline, headings or [first_sentence]


def render_markdown(source, fallback_title, *, numbering=True, quote=None):
    title, nodes = parse_article(source, fallback_title)
    return title, render_body(nodes, numbering, quote)


def render_body(nodes, numbering, quote):
    nodes = list(nodes)
    total = sum(node.type == "heading" and node.tag == "h2" for node in nodes)
    number = 0
    lead = opening_quote(nodes, quote)
    parts = [lead] if lead else []
    for node in nodes:
        if node.type == "heading" and node.tag == "h2":
            number += 1
            parts.append(heading(node, number if numbering else 0, number == total))
        else:
            parts.append(block(node))
    return f'<section style="{BASE}">\n' + "\n".join(parts) + "\n</section>\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source", type=Path, help="UTF-8 Markdown 稿件")
    ap.add_argument("--no-numbering", action="store_true", help="保留原有章节标题，不添加数字或结语标记")
    ap.add_argument("--quote", help="指定开头引言，适合以章节或图片起稿的文章")
    ap.add_argument("--cover-title", help="只用于封面的短标题")
    ap.add_argument("--cover-art", type=Path, help="与主题相关的方形插画")
    ap.add_argument("--font", type=Path, help="封面中文字体文件")
    ap.add_argument("--no-cover", action="store_true", help="跳过封面")
    ap.add_argument("--force", action="store_true", help="替换已有的同名产物")
    args = ap.parse_args()
    if args.no_cover and (args.cover_title or args.cover_art or args.font):
        ap.error("--no-cover 不能与封面参数一起使用")
    src = args.source.resolve()
    if src.suffix.lower() not in {".md", ".markdown"}:
        ap.error("请提供 .md 或 .markdown 文件")
    body = src.with_suffix(".html")
    preview = src.with_name(src.stem + "_预览.html")
    cover = src.with_name(src.stem + "_封面.png")
    outputs = [body, preview] if args.no_cover else [body, preview, cover]
    inputs = [src] + [p for p in (args.cover_art, args.font) if p]
    try:
        for path in outputs:
            if path.is_symlink() or (path.exists() and (not args.force or any(path.samefile(p) for p in inputs))):
                raise ValueError(f"无法覆盖 {path}，请确认文件名或使用 --force 更新产物")
        title, nodes = parse_article(src.read_text(encoding="utf-8-sig"), "")
        content = render_body(nodes, not args.no_numbering, args.quote)
        png = None
        if not args.no_cover:
            from cover import draw_cover
            headline, topics = cover_copy(title, nodes, args.cover_title)
            png = draw_cover(headline or src.stem, topics, art=args.cover_art, font=args.font)
        title = title or src.stem
        page, warnings = render_preview(content, title, load_template(), source=src, cover=png)
        for path, data in [(body, content.encode()), (preview, page.encode()), (cover, png)]:
            if data is not None:
                with path.open("wb" if args.force else "xb") as out:
                    out.write(data)
    except ImportError:
        ap.error("封面需要 Pillow，请运行 python -m pip install -r requirements.txt")
    except (OSError, ValueError) as exc:
        print(f"生成失败：{exc}", file=sys.stderr)
        return 1
    print(f"标题：{title}\n正文：{body}\n预览：{preview}\nERROR=0 WARNING={len(warnings)}")
    if png:
        print(f"封面：{cover}（1880 × 800，2.35∶1）")
    for warning in warnings:
        print("WARNING: " + warning)
    return 0


if __name__ == "__main__":
    sys.exit(main())
