import io
import json
import os
import random
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
STATE_PATH = ROOT / "state" / "scheduler.json"
POSTS_PATH = ROOT / "posts.json"
ASSETS = ROOT / "assets"
LOGO_PATH = ASSETS / "mb_logo.png"
TIMEZONE = ZoneInfo("Asia/Tehran")

# MB brand palette.
NAVY = (5, 24, 45)
NAVY_2 = (11, 42, 71)
NAVY_CARD = (13, 49, 82)
TEAL = (42, 158, 163)
TEAL_DARK = (22, 108, 114)
TEAL_LIGHT = (177, 225, 218)
GOLD = (232, 171, 65)
GOLD_DEEP = (179, 122, 24)
PAPER = (244, 249, 249)
PAPER_CARD = (255, 255, 255)
WHITE = (250, 253, 253)
INK = (9, 28, 47)
MUTED_LIGHT = (176, 202, 212)
MUTED_DARK = (74, 98, 112)

TOPIC_ICONS = {
    "Visual hierarchy": "◆",
    "UI/UX": "✦",
    "CSS": "◈",
    "JavaScript": "⚡",
    "HTML": "⬡",
    "AI Tools": "◎",
    "Graphic Design": "◇",
    "Attract Clients": "★",
}

TOPIC_STYLES = {
    "Visual hierarchy": "layers",
    "UI/UX": "interface",
    "CSS": "geometry",
    "JavaScript": "orbit",
    "HTML": "frame",
    "AI Tools": "network",
    "Graphic Design": "canvas",
    "Attract Clients": "spotlight",
}
STYLE_CYCLE = [
    "layers",
    "interface",
    "geometry",
    "orbit",
    "frame",
    "network",
    "canvas",
    "spotlight",
]

LOCAL_POST_HOURS = (0, 1, 3, 4, 6, 8, 9, 11, 12, 14, 16, 17, 19, 20, 22)


def ensure_fonts():
    """Download Vazirmatn fonts when they are not already in assets/."""
    ASSETS.mkdir(parents=True, exist_ok=True)
    fonts = {
        "Vazirmatn-Regular.ttf": (
            "https://github.com/rastikerdar/vazirmatn/raw/master/fonts/ttf/Vazirmatn-Regular.ttf"
        ),
        "Vazirmatn-Bold.ttf": (
            "https://github.com/rastikerdar/vazirmatn/raw/master/fonts/ttf/Vazirmatn-Bold.ttf"
        ),
    }
    for name, url in fonts.items():
        path = ASSETS / name
        if not path.exists():
            print(f"Downloading font: {name}")
            try:
                urllib.request.urlretrieve(url, path)
            except Exception as exc:
                print(f"Warning: could not download {name}: {exc}")


def load_font(name: str, size: int):
    path = ASSETS / name
    if path.exists():
        return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def shape_text(text: str, language: str) -> str:
    """Optional Persian shaping when arabic_reshaper + python-bidi are installed."""
    s = str(text)
    if language != "FA":
        return s
    try:
        import arabic_reshaper  # type: ignore
        from bidi.algorithm import get_display  # type: ignore

        return get_display(arabic_reshaper.reshape(s))
    except Exception:
        return s


def text_width(draw, text, font, language):
    shaped = shape_text(text, language)
    kwargs = {"direction": "rtl", "language": "fa"} if language == "FA" else {}
    try:
        box = draw.textbbox((0, 0), shaped, font=font, **kwargs)
    except (TypeError, ValueError):
        box = draw.textbbox((0, 0), shaped, font=font)
    return box[2] - box[0]


def draw_text(draw, xy, text, font, fill, language, anchor=None):
    shaped = shape_text(text, language)
    kwargs = {"direction": "rtl", "language": "fa"} if language == "FA" else {}
    if anchor:
        kwargs["anchor"] = anchor
    try:
        draw.text(xy, shaped, font=font, fill=fill, **kwargs)
    except (TypeError, ValueError):
        draw.text(xy, shaped, font=font, fill=fill, anchor=anchor)


def wrap_text(text, font, max_width, draw, language):
    words = str(text).split()
    lines, current = [], ""
    for word in words:
        candidate = (current + " " + word).strip()
        if text_width(draw, candidate, font, language) <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def rounded_panel(draw, box, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def width_minus(width, margin):
    return max(0, width - margin)


def build_theme(is_dark: bool, batch_number: int) -> dict:
    """Single source of truth so text and surfaces always have high contrast."""
    accent = GOLD if batch_number % 4 == 3 else TEAL
    if is_dark:
        return {
            "is_dark": True,
            "bg": NAVY,
            "bg_2": NAVY_2,
            "card": NAVY_CARD,
            "card_border": (38, 96, 126),
            "text": WHITE,
            "muted": MUTED_LIGHT,
            "accent": accent,
            "badge_fg": NAVY,
            "motif_fg": (150, 212, 214),
            "motif_faint": (18, 58, 84),
            "glow": (26, 118, 128),
            "glow_gold": (145, 106, 36),
            "tile_bg": (244, 249, 249, 255),
            "tile_border": (198, 224, 222),
            "footer_bg": NAVY_2,
            "footer_border": (36, 94, 120),
            "footer_text": WHITE,
        }

    return {
        "is_dark": False,
        "bg": PAPER,
        "bg_2": (229, 241, 241),
        "card": PAPER_CARD,
        "card_border": (201, 225, 223),
        "text": INK,
        "muted": MUTED_DARK,
        "accent": GOLD_DEEP if batch_number % 4 == 3 else TEAL_DARK,
        "badge_fg": WHITE,
        "motif_fg": (32, 114, 120),
        "motif_faint": (214, 234, 232),
        "glow": (162, 221, 216),
        "glow_gold": (242, 214, 152),
        "tile_bg": (255, 255, 255, 255),
        "tile_border": (189, 216, 214),
        "footer_bg": (233, 244, 243),
        "footer_border": (193, 220, 218),
        "footer_text": INK,
    }


def add_logo(img: Image.Image, theme: dict, language: str) -> Image.Image:
    """Place the original supplied logo cleanly without altering its artwork."""
    if not LOGO_PATH.exists():
        print("Logo not found. Add the original logo at assets/mb_logo.png")
        return img

    logo = Image.open(LOGO_PATH).convert("RGBA")
    logo.thumbnail((156, 156), Image.Resampling.LANCZOS)

    tile_size = 186
    tile = Image.new("RGBA", (tile_size, tile_size), theme["tile_bg"])
    tile_draw = ImageDraw.Draw(tile)
    tile_draw.rounded_rectangle(
        (0, 0, tile_size - 1, tile_size - 1),
        radius=32,
        outline=theme["tile_border"],
        width=3,
    )
    x = (tile_size - logo.width) // 2
    y = (tile_size - logo.height) // 2
    tile.alpha_composite(logo, (x, y))

    # In RTL (FA), put the logo on the top-left so the Persian badge/title own the right.
    pos_x = 54 if language == "FA" else width_minus(img.width, tile_size + 54)
    pos_y = 54

    out = img.convert("RGBA")
    shadow = Image.new("RGBA", out.size, (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow)
    shadow_draw.rounded_rectangle(
        (pos_x + 4, pos_y + 8, pos_x + tile_size + 4, pos_y + tile_size + 8),
        radius=32,
        fill=(0, 0, 0, 48 if theme["is_dark"] else 24),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    out = Image.alpha_composite(out, shadow)
    out.alpha_composite(tile, (pos_x, pos_y))
    return out.convert("RGB")


def draw_background(style: str, theme: dict) -> Image.Image:
    """Build a soft, layered branded background with ambient glow."""
    w = h = 1080
    base = Image.new("RGB", (w, h), theme["bg"]).convert("RGBA")

    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    if theme["is_dark"]:
        gdraw.ellipse((540, -260, 1280, 480), fill=(*theme["glow"], 70))
        gdraw.ellipse((-260, 620, 460, 1340), fill=(*theme["glow_gold"], 48))
    else:
        gdraw.ellipse((-280, -320, 520, 480), fill=(*theme["glow"], 110))
        gdraw.ellipse((640, 620, 1340, 1320), fill=(*theme["glow_gold"], 75))
    glow = glow.filter(ImageFilter.GaussianBlur(95))
    base = Image.alpha_composite(base, glow)

    draw = ImageDraw.Draw(base)
    if theme["is_dark"]:
        draw.rectangle((0, 0, w, 12), fill=theme["accent"])
        draw.ellipse((650, -270, 1270, 350), outline=theme["accent"], width=4)
        draw.polygon([(0, 880), (360, 1080), (0, 1080)], fill=theme["bg_2"])
    else:
        draw.rectangle((0, 0, w, 12), fill=theme["accent"])
        draw.ellipse((-205, -260, 410, 355), outline=theme["accent"], width=4)
        draw.arc((700, 700, 1250, 1250), 180, 300, fill=theme["accent"], width=4)

    if style == "geometry":
        for i in range(0, w, 90):
            draw.line((i, 0, i, h), fill=(*theme["motif_faint"], 80), width=1)

    return base.convert("RGB")


def draw_topic_motif(draw, style: str, theme: dict, language: str):
    """Abstract topic motif positioned opposite the main text column."""
    fg = theme["motif_fg"]
    faint = theme["motif_faint"]
    accent = theme["accent"]
    offset_x = -650 if language == "FA" else 0

    def sx(x):
        return x + offset_x

    if style == "layers":
        for i in range(4):
            x, y = sx(710 + i * 22), 450 + i * 22
            draw.rounded_rectangle((x, y, x + 225, y + 140), 24, outline=fg, width=4)
    elif style == "interface":
        x0, y0, x1, y1 = sx(715), 435, sx(980), 665
        rounded_panel(draw, (x0, y0, x1, y1), 24, faint, outline=fg, width=4)
        draw.rectangle((x0, y0, x1, y0 + 52), fill=accent)
        draw.rounded_rectangle((x0 + 28, y0 + 82, x1 - 32, y0 + 106), 10, fill=fg)
        draw.rounded_rectangle((x0 + 28, y0 + 126, x1 - 80, y0 + 146), 10, fill=accent)
        draw.rounded_rectangle((x0 + 28, y0 + 168, x1 - 50, y0 + 188), 10, fill=fg)
    elif style == "geometry":
        cx, cy = sx(850), 565
        draw.polygon([(cx, cy - 155), (cx + 160, cy), (cx, cy + 155), (cx - 160, cy)], outline=fg)
        draw.polygon([(cx, cy - 100), (cx + 105, cy), (cx, cy + 100), (cx - 105, cy)], outline=accent)
        draw.line((cx - 160, cy, cx + 160, cy), fill=fg, width=3)
    elif style == "orbit":
        for box in (
            (sx(705), 430, sx(995), 720),
            (sx(760), 485, sx(940), 665),
            (sx(820), 545, sx(880), 605),
        ):
            draw.ellipse(box, outline=fg, width=4)
        draw.ellipse((sx(835), 418, sx(868), 451), fill=accent)
        draw.ellipse((sx(975), 558, sx(1008), 591), fill=GOLD)
    elif style == "frame":
        for inset in (0, 38, 76):
            draw.rectangle(
                (sx(710) + inset, 435 + inset, sx(990) - inset, 695 - inset),
                outline=accent if inset == 38 else fg,
                width=4,
            )
    elif style == "network":
        nodes = [
            (sx(740), 475),
            (sx(920), 445),
            (sx(990), 590),
            (sx(835), 700),
            (sx(700), 640),
        ]
        for a, b in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 0), (0, 3), (1, 3)):
            draw.line((*nodes[a], *nodes[b]), fill=fg, width=4)
        for i, (x, y) in enumerate(nodes):
            r = 17 if i == 2 else 13
            draw.ellipse((x - r, y - r, x + r, y + r), fill=accent if i % 2 == 0 else GOLD)
    elif style == "canvas":
        draw.rounded_rectangle((sx(710), 440, sx(995), 700), 28, outline=fg, width=4)
        draw.ellipse((sx(755), 485, sx(875), 605), fill=accent)
        draw.polygon([(sx(850), 665), (sx(940), 510), (sx(985), 665)], fill=GOLD)
    elif style == "spotlight":
        draw.ellipse((sx(700), 425, sx(1010), 735), outline=fg, width=5)
        draw.ellipse((sx(755), 480, sx(955), 680), outline=accent, width=5)
        draw.line((sx(855), 425, sx(855), 735), fill=fg, width=3)
        draw.line((sx(700), 580, sx(1010), 580), fill=fg, width=3)


def create_poster(topic: str, batch_number: int, language: str, post=None) -> bytes:
    """Create a 1080x1080 branded poster with guaranteed text contrast."""
    ensure_fonts()
    post = post or {}
    style = TOPIC_STYLES.get(topic, STYLE_CYCLE[batch_number % len(STYLE_CYCLE)])

    # Theme is derived directly from the chosen surface polarity (no mismatch).
    is_dark = batch_number % 2 == 1
    theme = build_theme(is_dark, batch_number)

    img = draw_background(style, theme)
    draw = ImageDraw.Draw(img)
    draw_topic_motif(draw, style, theme, language)

    rng = random.Random(f"{topic}-{batch_number}-{language}")
    for _ in range(10):
        x = rng.randint(60, 1020)
        y = rng.randint(250, 880)
        r = rng.choice((3, 4, 5))
        draw.ellipse((x - r, y - r, x + r, y + r), fill=theme["motif_faint"])

    img = add_logo(img, theme, language)
    draw = ImageDraw.Draw(img)

    badge_font = load_font("Vazirmatn-Bold.ttf", 24)
    title_font = load_font("Vazirmatn-Bold.ttf", 54 if language == "FA" else 50)
    body_font = load_font("Vazirmatn-Regular.ttf", 28 if language == "FA" else 26)
    small_font = load_font("Vazirmatn-Bold.ttf", 21)

    icon = TOPIC_ICONS.get(topic, "●")
    badge_text = f"{icon}  {topic}"
    badge_w = text_width(draw, badge_text, badge_font, "EN") + 52
    badge_h = 58
    badge_y = 74

    # Content card keeps text readable regardless of background motifs.
    card_x0, card_y0, card_x1, card_y1 = 54, 270, 1026, 902
    card_rgba = Image.new("RGBA", img.size, (0, 0, 0, 0))
    cdraw = ImageDraw.Draw(card_rgba)
    cdraw.rounded_rectangle(
        (card_x0, card_y0, card_x1, card_y1),
        radius=34,
        fill=(*theme["card"], 224 if is_dark else 238),
        outline=(*theme["card_border"], 255),
        width=2,
    )
    img = Image.alpha_composite(img.convert("RGBA"), card_rgba).convert("RGB")
    draw = ImageDraw.Draw(img)

    is_rtl = language == "FA"
    if is_rtl:
        badge_x = 1026 - badge_w
        text_x = 978
        align_anchor_prefix = "r"
        language_label = "فارسی"
    else:
        badge_x = 54
        text_x = 102
        align_anchor_prefix = "l"
        language_label = "ENGLISH"

    rounded_panel(draw, (badge_x, badge_y, badge_x + badge_w, badge_y + badge_h), 29, theme["accent"])
    draw_text(
        draw,
        (badge_x + badge_w // 2, badge_y + badge_h // 2),
        badge_text,
        badge_font,
        theme["badge_fg"],
        "EN",
        anchor="mm",
    )

    label_y = 166
    draw_text(
        draw,
        (1026 if is_rtl else 54, label_y),
        language_label,
        small_font,
        theme["muted"],
        language,
        anchor=f"{align_anchor_prefix}t",
    )

    title = post.get("fa_title" if is_rtl else "en_title", topic)
    body = post.get("fa_body" if is_rtl else "en_body", "")

    max_text_w = 876
    title_lines = wrap_text(title, title_font, max_text_w, draw, language)[:3]
    title_y = 312
    for line in title_lines:
        draw_text(draw, (text_x, title_y), line, title_font, theme["text"], language, anchor=f"{align_anchor_prefix}t")
        title_y += 74

    bar_w = 190
    bar_x0 = (978 - bar_w) if is_rtl else 102
    draw.rounded_rectangle(
        (bar_x0, title_y + 10, bar_x0 + bar_w, title_y + 18),
        radius=4,
        fill=theme["accent"],
    )

    body_lines = wrap_text(body, body_font, max_text_w, draw, language)[:6]
    body_y = title_y + 52
    for line in body_lines:
        draw_text(draw, (text_x, body_y), line, body_font, theme["muted"], language, anchor=f"{align_anchor_prefix}t")
        body_y += 48

    # Footer strip.
    footer_y0, footer_y1 = 936, 1034
    rounded_panel(
        draw,
        (54, footer_y0, 1026, footer_y1),
        28,
        theme["footer_bg"],
        outline=theme["footer_border"],
        width=2,
    )
    brand_font = load_font("Vazirmatn-Bold.ttf", 26)
    brand = "MB WEB DESIGN  •  @MbWebDes"
    draw_text(draw, (540, (footer_y0 + footer_y1) // 2), brand, brand_font, theme["footer_text"], "EN", anchor="mm")
    draw.line((104, 1006, 310, 1006), fill=theme["accent"], width=3)
    draw.line((770, 1006, 976, 1006), fill=theme["accent"], width=3)

    buffer = io.BytesIO()
    img.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()


def send_photo(token, chat_id, caption, photo_bytes):
    boundary = "----WebDesignBotBoundary"
    fields = {
        "chat_id": chat_id,
        "caption": caption,
        "parse_mode": "HTML",
    }
    body = bytearray()
    for name, value in fields.items():
        body.extend(f"--{boundary}\r\n".encode())
        body.extend(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode())
        body.extend(str(value).encode("utf-8"))
        body.extend(b"\r\n")

    body.extend(f"--{boundary}\r\n".encode())
    body.extend(b'Content-Disposition: form-data; name="photo"; filename="poster.png"\r\n')
    body.extend(b"Content-Type: image/png\r\n\r\n")
    body.extend(photo_bytes)
    body.extend(f"\r\n--{boundary}--\r\n".encode())

    request = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendPhoto",
        data=bytes(body),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            result = json.loads(response.read())
    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Telegram returned HTTP {error.code}: {details}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"Could not reach Telegram: {error.reason}") from error

    if not result.get("ok"):
        raise RuntimeError(f"Telegram rejected the post: {result}")


def due_batches(now, is_manual, next_batch):
    if is_manual:
        return min(15, next_batch + 1)
    return sum(now.hour >= hour for hour in LOCAL_POST_HOURS)


def main():
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token:
        raise RuntimeError("Set the TELEGRAM_BOT_TOKEN GitHub Actions secret.")
    if not chat_id:
        raise RuntimeError("TELEGRAM_CHAT_ID is missing.")

    if not LOGO_PATH.exists():
        raise RuntimeError(
            "Original MB logo is missing. Save it as assets/mb_logo.png "
            "before running the workflow."
        )

    posts = json.loads(POSTS_PATH.read_text(encoding="utf-8"))
    if len(posts) < 15:
        raise RuntimeError("The post library must contain at least 15 bilingual topics.")

    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    now = datetime.now(TIMEZONE)
    today = now.date().isoformat()
    if state.get("date") != today:
        state = {"date": today, "next_batch": 0}

    is_manual = os.environ.get("BOT_TRIGGER") == "workflow_dispatch"
    available = due_batches(now, is_manual, state["next_batch"])
    if state["next_batch"] >= min(15, available):
        print("No publishing batch is due.")
        return

    batch_number = state["next_batch"]
    topic_index = (now.timetuple().tm_yday * 15 + batch_number) % len(posts)
    post = posts[topic_index]
    topic = post.get("topic", "Graphic Design")

    for language, title_key, body_key, tags in (
        ("FA", "fa_title", "fa_body", "#طراحی_وب #رابط_کاربری #UIUX"),
        ("EN", "en_title", "en_body", "#WebDesign #UIUX #DesignTips"),
    ):
        caption = f"<b>{post[title_key]}</b>\n\n{post[body_key]}\n\n{tags}"
        poster = create_poster(topic, batch_number, language, post)
        send_photo(token, chat_id, caption, poster)
        print(f"Published {language} post for {topic}.")

    state["next_batch"] = batch_number + 1
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(
        json.dumps(state, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Saved progress for batch {state['next_batch']}/15 on {today}.")


if __name__ == "__main__":
    main()
