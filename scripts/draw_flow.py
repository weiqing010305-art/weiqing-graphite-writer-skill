#!/usr/bin/env python3
"""Draw a short graphite flowchart from a JSON title and ordered steps."""
import argparse
import json
import os
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("绘制流程图需要 Pillow，请运行 python -m pip install 'Pillow>=10'")

FONTS = [
    Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts/msyh.ttc",
    Path("/System/Library/Fonts/PingFang.ttc"),
    Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
]


def draw(data, font):
    title = data["title"]
    steps = data["steps"]
    if not isinstance(steps, list) or not 2 <= len(steps) <= 6:
        raise ValueError("steps 需要 2–6 个步骤，复杂流程请拆图")
    width = 1200
    canvas = Image.new("RGB", (width, 230 + 217 * len(steps)), "#FAFAFA")
    pen = ImageDraw.Draw(canvas)
    dark, grey, light = "#27272A", "#52525B", "#D4D4D8"

    def line(text, x, y, size, color, limit, stroke=0):
        if not isinstance(text, str) or not text.strip() or len(text.splitlines()) != 1:
            raise ValueError("标题、步骤名和说明需要非空单行文本")
        face = ImageFont.truetype(str(font), size)
        box = pen.textbbox((x, y), text, font=face, anchor="lm", stroke_width=stroke)
        if box[2] > limit:
            raise ValueError(f"文字超宽，请缩短或拆图：{text}")
        pen.text((x, y), text, font=face, anchor="lm", fill=color, stroke_width=stroke)

    line(title, 64, 90, 60, dark, 1140, 1)
    for index, item in enumerate(steps):
        y = 180 + 217 * index
        pen.rectangle((64, y, 1136, y + 178), fill="white", outline=light, width=3)
        pen.rectangle((64, y, 190, y + 178), fill=dark)
        line(f"{index+1:02d}", 93, y + 89, 52, "white", 189)
        line(item["name"], 228, y + 52, 48, dark, 1110, 1)
        line(item["detail"], 228, y + 122, 41, grey, 1110)
        if index < len(steps) - 1:
            pen.line((127, y + 178, 127, y + 206), fill=grey, width=5)
            pen.polygon([(113, y + 198), (141, y + 198), (127, y + 215)], fill=grey)
    return canvas


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--font", type=Path, help="指定中文字体文件")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    font = args.font or next((f for f in FONTS if f.is_file()), None)
    if not font or not font.is_file():
        ap.error("未找到中文字体，请通过 --font 指定")
    out = args.output
    if out.suffix.lower() != ".png" or out.is_symlink() or (out.exists() and out.samefile(args.source)):
        ap.error("请指定独立的 PNG 输出文件")
    try:
        data = json.loads(args.source.read_text(encoding="utf-8-sig"))
        image = draw(data, font)
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("wb" if args.force else "xb") as handle:
            image.save(handle, "PNG")
    except (OSError, ValueError, TypeError, KeyError) as exc:
        ap.error(f"绘图失败，检查输入和输出路径：{exc}")
    print(f"PNG {image.width} × {image.height} · {out}")


if __name__ == "__main__":
    main()
