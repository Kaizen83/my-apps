import base64
import io
import json
import math
from html import escape

from PIL import Image, ImageDraw, ImageFont, ImageOps

import records
from records import new_id

APP = "rahnama"
KEYS = ('guides',)
FILES = True


def initial():
    return {"app": APP, "guides": []}


def parse_backup(text):
    data = records.check(text, APP, KEYS)
    for guide in data["guides"]:
        for step in guide.get("steps", []):
            if not records.FILE_NAME.fullmatch(str(step.get("file", ""))):
                raise ValueError("invalid backup")
    return data


def prepare_image(raw):
    """Fix rotation and limit the size. Returns PNG bytes."""
    image = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")
    image.thumbnail((1400, 1400))
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue()


def render(raw, marks):
    """Draw numbered circles and arrows. Mark positions are fractions of the image."""
    image = Image.open(io.BytesIO(raw)).convert("RGB")
    draw = ImageDraw.Draw(image)
    w, h = image.size
    r = max(12, max(w, h) // 45)
    font = ImageFont.load_default(size=int(r * 1.3))
    number = 0
    for m in marks:
        x, y = m["x"] * w, m["y"] * h
        if m["type"] == "num":
            number += 1
            draw.ellipse((x - r, y - r, x + r, y + r), fill="#e5383b", outline="white", width=3)
            draw.text((x, y), str(number), fill="white", font=font, anchor="mm")
        else:
            x2, y2 = m["x2"] * w, m["y2"] * h
            angle = math.atan2(y2 - y, x2 - x)
            base = (x2 - 1.6 * r * math.cos(angle), y2 - 1.6 * r * math.sin(angle))
            draw.line((x, y, *base), fill="#e5383b", width=max(4, r // 3))
            side = (0.8 * r * math.sin(angle), -0.8 * r * math.cos(angle))
            draw.polygon([(x2, y2), (base[0] + side[0], base[1] + side[1]), (base[0] - side[0], base[1] - side[1])], fill="#e5383b")
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue(), image.size


def html(guide, load):
    parts = [f'<!doctype html><html dir="rtl" lang="fa"><meta charset="utf-8"><title>{escape(guide["title"])}</title>'
             '<body style="font-family:Tahoma;max-width:800px;margin:auto;padding:16px">'
             f'<h1>{escape(guide["title"])}</h1>']
    for i, step in enumerate(guide["steps"], 1):
        picture, _ = render(load(step["file"]), step["marks"])
        parts.append(f'<h3>مرحله {i}</h3><p style="white-space:pre-wrap">{escape(step.get("caption", ""))}</p>'
                     f'<img style="max-width:100%;border:1px solid #ccc" src="data:image/png;base64,{base64.b64encode(picture).decode()}">')
    return "".join(parts + ["</body></html>"]).encode("utf-8")
