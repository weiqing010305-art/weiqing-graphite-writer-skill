#!/usr/bin/env python3
"""Wrap a validated section fragment in the local copy preview."""
import argparse
import base64
import html
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit
import sys
from pathlib import Path
from validate_gzh_html import validate


def image_uri(path):
    data = path.read_bytes()
    if data.startswith(b'\x89PNG\r\n\x1a\n'):
        mime = 'png'
    elif data.startswith(b'\xff\xd8\xff'):
        mime = 'jpeg'
    elif data.startswith((b'GIF87a', b'GIF89a')):
        mime = 'gif'
    elif data.startswith(b'RIFF') and data[8:12] == b'WEBP':
        mime = 'webp'
    else:
        raise ValueError(f'{path.name} 不是受支持的 PNG、JPEG、GIF 或 WebP 图片')
    return f'data:image/{mime};base64,' + base64.b64encode(data).decode('ascii')


class PreviewImages(HTMLParser):
    """Replace only local img elements, leaving all other source bytes intact."""

    def __init__(self, content, source):
        super().__init__()
        self.root = Path(source).resolve().parent
        self.content = content
        self.offsets = [0]
        for line in content.split('\n'):
            self.offsets.append(self.offsets[-1] + len(line) + 1)
        self.parts = []
        self.cursor = 0

    def handle_starttag(self, tag, attrs):
        if tag != 'img':
            return
        url = urlsplit(dict(attrs)['src'].strip())
        if url.scheme in ('http', 'https'):
            return
        path = (self.root / unquote(url.path)).resolve()
        if not path.is_relative_to(self.root):
            raise ValueError('请将本地图片放到稿件目录或其子目录，再用相对路径引用')
        uri = image_uri(path)
        line, column = self.getpos()
        start = self.offsets[line - 1] + column
        self.parts.append(self.content[self.cursor:start])
        self.cursor = start + len(self.get_starttag_text())
        fields = []
        for key, value in attrs:
            if key == 'src':
                value = uri
            fields.append(key if value is None else f'{key}="{html.escape(value)}"')
        self.parts.append('<img ' + ' '.join(fields) + '>')

    def embed(self):
        self.feed(self.content)
        self.close()
        return ''.join(self.parts) + self.content[self.cursor:]


def render_preview(content, title, template, *, source='<input>', cover=None):
    errors, warnings, _ = validate(content, source)
    if errors:
        raise ValueError('正文校验失败：' + '；'.join(errors))
    if template.count('<!--GZH_CONTENT-->') != 1 or '{{TITLE}}' not in template:
        raise ValueError('预览模板缺少或重复插槽')
    # Replace template slots before inserting user content: literal {{TITLE}}
    # inside the article must never be rewritten.
    page = template.replace('{{TITLE}}', html.escape(title, quote=True))
    panel = ""
    if cover is not None:
        if template.count('<!--GZH_COVER-->') != 1:
            raise ValueError('预览模板缺少或重复封面插槽')
        if not cover.startswith(b"\x89PNG\r\n\x1a\n") or len(cover) < 24:
            raise ValueError("请提供 PNG 格式封面")
        width, height = int.from_bytes(cover[16:20], "big"), int.from_bytes(cover[20:24], "big")
        if not width or width * 20 != height * 47:
            raise ValueError("封面宽高比必须为 2.35∶1")
        uri = "data:image/png;base64," + base64.b64encode(cover).decode("ascii")
        panel = (f'<aside id="cover"><img id="coverImage" src="{uri}" alt="公众号封面">'
                 f'<div><span>封面 · {width} × {height}</span>'
                 '<button id="copyCover">复制封面</button>'
                 '<button id="saveCover">下载封面</button></div></aside>')
    page = page.replace("<!--GZH_COVER-->", panel)
    embedded = PreviewImages(content, source).embed()
    return page.replace('<!--GZH_CONTENT-->', embedded), warnings


def load_template():
    path = Path(__file__).resolve().parents[1] / 'assets' / 'preview-template.html'
    return path.read_text(encoding='utf-8-sig')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('file', type=Path)
    ap.add_argument('output', nargs='?', type=Path)
    ap.add_argument('--cover', type=Path, help='独立的 2.35∶1 PNG 封面')
    args = ap.parse_args()
    src = args.file.resolve()
    out = (args.output or src.with_name(src.stem + '_预览.html')).resolve()
    if src == out:
        ap.error('预览路径不能覆盖正文文件')
    if out.exists():
        ap.error('预览文件已存在，请指定新的输出路径')
    try:
        content = src.read_text(encoding='utf-8-sig').strip()
        template = load_template()
        page, warnings = render_preview(content, src.stem, template, source=src,
                                        cover=args.cover.read_bytes() if args.cover else None)
        # Relative images and links resolve relative to their original article.
        if out.parent != src.parent and any(x in content.lower() for x in ('src', 'href')):
            raise ValueError('预览须与正文位于同一目录，以保留相对图片和链接')
        with out.open('x', encoding='utf-8') as handle:
            handle.write(page)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f'生成失败：{exc}', file=sys.stderr)
        return 1
    print(f'已生成预览：{out}')
    for warning in warnings:
        print('WARNING: ' + warning)
    print('打开预览，复制正文，再粘贴到公众号。')
    return 0

if __name__ == '__main__':
    sys.exit(main())
