"""Typeset a 47:20 WeChat cover from the article's actual words."""
import re
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from draw_flow import FONTS

SIZE = (1880, 800)
INK = "#202024"
ORANGE = "#F56621"


def choose_font(path=None):
    if path:
        return Path(path)
    candidates = [FONTS[0].with_name("msyhbd.ttc"), *FONTS,
                  Path("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc")]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise ValueError("未找到中文字体，请用 --font 指定中文字体文件")


def wrap(text, face, width):
    """Measure real glyphs, preferring punctuation and keeping Latin words together."""
    rows = []
    for paragraph in text.splitlines():
        remaining = paragraph.strip()
        while remaining:
            if face.getlength(remaining) <= width:
                rows.append(remaining)
                break
            end = 1
            while end < len(remaining) and face.getlength(remaining[:end+1]) <= width:
                end += 1
            candidates = [i for i in range(1, end+1)
                          if remaining[i] not in "，。？！、：；）】”’》,.?!"
                          and remaining[i-1] not in "（【“‘《"]
            best = [i for i in candidates if remaining[i-1] in "，。？！、：；,!? "
                    and face.getlength(remaining[:i]) >= width * .48]
            boundary = [i for i in candidates if not (remaining[i-1:i+1].isascii()
                                                        and remaining[i-1:i+1].isalnum())]
            end = (best or boundary or candidates or [end])[-1]
            rows.append(remaining[:end].strip())
            remaining = remaining[end:].lstrip()
            if len(rows) > 3:
                return rows
    return rows


def draw_cover(headline, details, *, art=None, font=None):
    """Return PNG bytes. No network access or modification of source assets."""
    headline = headline.strip()
    if not headline or len(headline) > 160:
        raise ValueError("请用 --cover-title 提供简短的封面标题")
    path = choose_font(font)
    canvas = Image.new("RGB", SIZE, "white")
    pen = ImageDraw.Draw(canvas)
    width = 966 if art else 1650
    if art:
        with Image.open(art) as original:
            picture = ImageOps.contain(original.convert("RGBA"), (800, 800), Image.Resampling.LANCZOS)
            canvas.paste(picture, (1480 - picture.width//2, 400 - picture.height//2), picture)

    # Prefer two large lines over a long, small single line.
    for size in range(156, 67, -4):
        face = ImageFont.truetype(str(path), size)
        lines = wrap(headline, face, width)
        if lines and len(lines) <= 3 and len(lines) * size * 1.22 <= 438:
            break
    else:
        raise ValueError("标题放不下，请用 --cover-title 精简封面文案")

    small = ImageFont.truetype(str(path), 40)
    topics = []
    for item in details:
        item = re.sub(r"\s+", " ", item).strip()
        if not item or item in topics or item == headline:
            continue
        if small.getlength("    /    ".join(topics + [item])) <= width:
            topics.append(item)
        if len(topics) == 3:
            break
    y = (368 if topics else 416) - (len(lines)-1) * size * .61
    marker = int(y - size * .6 - 63)
    pen.rectangle((104, marker, 234, marker + 14), fill=ORANGE)
    for line in lines:
        pen.text((98, round(y)), line, font=face, anchor="lm", fill=INK, stroke_width=1)
        y += size * 1.22
    if topics:
        pen.text((104, 666), "    /    ".join(topics), anchor="lm", font=small, fill="#52525B")
    output = BytesIO()
    canvas.save(output, "PNG")
    return output.getvalue()
