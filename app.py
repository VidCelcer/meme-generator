"""Meme Generator - Flask + Pillow, zagnan v Docker kontejnerju."""
import base64
import io
import os
import socket
from datetime import datetime

from flask import Flask, render_template, request
from PIL import Image, ImageDraw, ImageFont, ImageOps

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # max 10 MB na sliko

ALLOWED_EXT = {"png", "jpg", "jpeg", "gif", "webp", "bmp"}
FONT_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",  # nameščen v Dockerfile
    "C:/Windows/Fonts/impact.ttf",
]


def in_docker() -> bool:
    """Preveri, ali aplikacija teče v Docker kontejnerju."""
    return os.path.exists("/.dockerenv") or os.environ.get("RUNNING_IN_DOCKER") == "1"


def load_font(size: int) -> ImageFont.FreeTypeFont:
    for path in FONT_PATHS:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default(size=size)


def wrap_text(draw, text, font, max_width):
    """Razbije tekst v vrstice, da ne presega širine slike."""
    words, lines, line = text.split(), [], ""
    for word in words:
        test = f"{line} {word}".strip()
        if draw.textlength(test, font=font) <= max_width:
            line = test
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def fit_text(draw, text, img_w, img_h):
    """Poišče največjo pisavo, pri kateri tekst zasede največ 3 vrstice in ~25 % višine."""
    size = max(20, img_w // 9)
    while size > 12:
        font = load_font(size)
        lines = wrap_text(draw, text, font, img_w * 0.94)
        line_h = font.getbbox("Ay")[3]
        if len(lines) <= 3 and line_h * len(lines) * 1.1 <= img_h * 0.25:
            return font, lines, line_h
        size -= 2
    font = load_font(size)
    return font, wrap_text(draw, text, font, img_w * 0.94), font.getbbox("Ay")[3]


def draw_block(draw, text, img_w, img_h, top: bool):
    if not text:
        return
    font, lines, line_h = fit_text(draw, text.upper(), img_w, img_h)
    spacing = int(line_h * 1.1)
    stroke = max(2, font.size // 15)
    margin = int(img_h * 0.03)
    y = margin if top else img_h - margin - spacing * len(lines)
    for line in lines:
        w = draw.textlength(line, font=font)
        draw.text(((img_w - w) / 2, y), line, font=font, fill="white",
                  stroke_width=stroke, stroke_fill="black")
        y += spacing


def make_meme(file_bytes: bytes, top: str, bottom: str) -> bytes:
    """Prejem slike -> obdelava s Pillow -> vrne PNG bajte."""
    img = Image.open(io.BytesIO(file_bytes))
    img = ImageOps.exif_transpose(img).convert("RGB")
    if img.width > 1200:  # pomanjšaj prevelike slike
        img.thumbnail((1200, 1200))
    if img.width < 500:   # povečaj premajhne, da je tekst berljiv
        ratio = 500 / img.width
        img = img.resize((500, int(img.height * ratio)))
    draw = ImageDraw.Draw(img)
    draw_block(draw, top, img.width, img.height, top=True)
    draw_block(draw, bottom, img.width, img.height, top=False)
    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


def context(**extra):
    return {
        "docker": in_docker(),
        "container_id": socket.gethostname(),
        "port": os.environ.get("PORT", "5000"),
        **extra,
    }


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html", **context())


@app.route("/generate", methods=["POST"])
def generate():
    file = request.files.get("image")
    top = request.form.get("top_text", "").strip()
    bottom = request.form.get("bottom_text", "").strip()

    if not file or file.filename == "":
        return render_template("index.html", error="Izberi sliko!", **context()), 400
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in ALLOWED_EXT:
        return render_template("index.html", error="Nepodprt format slike.", **context()), 400

    try:
        png = make_meme(file.read(), top, bottom)
    except Exception as exc:  # pokvarjena datoteka ipd.
        return render_template("index.html", error=f"Napaka pri obdelavi: {exc}", **context()), 400

    meme_b64 = base64.b64encode(png).decode()
    app.logger.info("Generiran meme: top=%r bottom=%r", top, bottom)
    return render_template("result.html", meme=meme_b64, top=top, bottom=bottom,
                           generated=datetime.now().strftime("%d.%m.%Y %H:%M:%S"), **context())


@app.route("/health")
def health():
    return {"status": "ok", "docker": in_docker(), "container": socket.gethostname()}


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
