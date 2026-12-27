import io
import json
import os
import random
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent
STATE_PATH = ROOT / "state" / "scheduler.json"
POSTS_PATH = ROOT / "posts.json"
ASSETS = ROOT / "assets"
LOGO_PATH = ASSETS / "mb_logo.png"
TIMEZONE = ZoneInfo("Asia/Tehran")

# MB brand palette. Every layout stays inside this identity, while the
# composition and accent balance change from topic to topic.
NAVY = (5,  24,  45)
NAVY_2 = (10, 39, 65)
TEAL = (42, 158, 163)
TEAL_LIGHT = (177, 225, 218)
GOLD = (232, 171, 65)
PAPER = (244, 249, 249)
WHITE = (250, 252, 252)
INK = (9, 28, 47)
MUTED = (119, 145, 158)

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

# A topic gets a stable visual family. The batch number then varies the
# composition slightly, without turning every post into the same template.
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
STYLE_CYCLE = ["layers", "interface", "geometry", "orbit",
               "frame", "network", "canvas", "spotlight"]

LOCAL_POST_HOURS = (0, 1, 3, 4, 6, 8, 9, 11, 12, 14, 16, 17, 19, 20, 22)


def ensure_fonts():
    """Download Vazirmatn fonts when they are not already in assets/."""
    ASSETS.mkdir(parents=True, exist_ok=True)
    fonts = {
        "Vazirmatn-Regular.ttf":
            "https://github.com/rastikerdar/vazirmatn/raw/master/fonts/ttf/Vazirmatn-Regular.ttf",
        "Vazirmatn-Bold.ttf":
            "https://github.com/rastikerdar/vazirmatn/raw/master/fonts/ttf/Vazirmatn-Bold.ttf",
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


def text_width(draw, text, font, language):
    kwargs = {"direction": "rtl", "language": "fa"} if language == "FA" else {}
    try:
        box = draw.textbbox((0, 0), text, font=font, **kwargs)
    except (TypeError, ValueError):
        box = draw.textbbox((0, 0), text, font=font)
    return box[2] - box[0]


def draw_text(draw, xy, text, font, fill, language, anchor=None):
    kwargs = {"direction": "rtl", "language": "fa"} if language == "FA" else {}
    if anchor:
        kwargs["anchor"] = anchor
    try:
        draw.text(xy, text, font=font, fill=fill, **kwargs)
    except (TypeError, ValueError):
        draw.text(xy, text, font=font, fill=fill, anchor=anchor)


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
    draw.rounded_rectangle(box, radius=radius, fill=fill,
                           outline=outline, width=width)


def add_logo(img):
    """Place the original supplied logo unchanged on a clean light tile."""
    if not LOGO_PATH.exists():
        print("Logo not found. Add the original logo at assets/mb_logo.png")
        return img

    logo = Image.open(LOGO_PATH).convert("RGBA")
    # Keep the original artwork intact; only scale it proportionally.
    logo.thumbnail((190, 190), Image.Resampling.LANCZOS)
    tile = Image.new("RGBA", (218, 218), (244, 249, 249, 255))
    x = (tile.width - logo.width) // 2
    y = (tile.height - logo.height) // 2
    tile.alpha_composite(logo, (x, y))
    img = img.convert("RGBA")
    img.alpha_composite(tile, (width_minus(img.width, 250), 32))
    return img.convert("RGB")


def width_minus(width, margin):
    return max(0, width - margin)


def draw_background(style, batch_number):
    """Build a different branded composition for each visual family."""
    w = h = 1080
    img = Image.new("RGB", (w, h), PAPER if batch_number % 2 == 0 else NAVY)
    draw = ImageDraw.Draw(img)

    if style in ("layers", "canvas", "interface"):
        # Soft editorial background with oversized brand geometry.
        draw.ellipse((-260, -310, 460, 410), fill=TEAL_LIGHT)
        draw.ellipse((-205, -260, 410, 355), outline=TEAL, width=5)
        draw.ellipse((760, 760, 1290, 1290), fill=NAVY)
        draw.arc((700, 700, 1250, 1250), 180, 300, fill=TEAL, width=5)
        for x in range(90, 1000, 72):
            draw.line((x, 890, x + 170, 890), fill=(222, 235, 234), width=1)
    else:
        # Dark premium background with a teal/gold light structure.
        draw.rectangle((0, 0, 1080, 14), fill=TEAL)
        draw.ellipse((650, -270, 1270, 350), outline=TEAL, width=5)
        draw.ellipse((735, -190, 1190, 265), outline=(24, 91, 112), width=3)
        draw.polygon([(0, 850), (420, 1080), (0, 1080)], fill=NAVY_2)
        draw.line((0, 850, 420, 1080), fill=TEAL, width=4)
        draw.ellipse((-220, 770, 250, 1240), outline=GOLD, width=3)

    return img


def draw_topic_motif(draw, style, accent, dark):
    """Abstract topic-specific motif; no external stock assets are required."""
    fg = (226, 242, 242) if dark else (27, 105, 111)
    faint = (26, 72, 96) if dark else (210, 231, 228)

    if style == "layers":
        for i in range(4):
            x, y = 710 + i * 22, 440 + i * 22
            draw.rounded_rectangle((x, y, x + 230, y + 145), 24,
                                   outline=fg, width=4)
    elif style == "interface":
        rounded_panel(draw, (720, 425, 985, 660), 24, faint, outline=fg, width=4)
        draw.rectangle((720, 425, 985, 478), fill=accent)
        for i in range(3):
            draw.ellipse((745 + i * 27, 444, 758 + i * 27, 457), fill=NAVY)
        draw.rounded_rectangle((750, 510, 950, 535), 10, fill=fg)
        draw.rounded_rectangle((750, 555, 900, 575), 10, fill=accent)
        draw.rounded_rectangle((750, 600, 930, 620), 10, fill=fg)
    elif style == "geometry":
        draw.polygon([(850, 410), (1010, 565), (850, 720), (690, 565)],
                     outline=fg, fill=None)
        draw.polygon([(850, 465), (955, 565), (850, 665), (745, 565)],
                     outline=accent, fill=None)
        draw.line((690, 565, 1010, 565), fill=fg, width=3)
    elif style == "orbit":
        for box in ((700, 430, 990, 720), (755, 485, 935, 665), (815, 545, 875, 605)):
            draw.ellipse(box, outline=fg, width=4)
        draw.ellipse((830, 420, 865, 455), fill=accent)
        draw.ellipse((970, 560, 1005, 595), fill=GOLD)
    elif style == "frame":
        for inset in (0, 38, 76):
            draw.rectangle((710 + inset, 430 + inset, 990 - inset, 700 - inset),
                           outline=fg if inset != 38 else accent, width=4)
    elif style == "network":
        nodes = [(740, 475), (920, 445), (990, 590), (835, 700), (700, 640)]
        for a, b in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 0), (0, 3), (1, 3)):
            draw.line((*nodes[a], *nodes[b]), fill=fg, width=4)
        for i, (x, y) in enumerate(nodes):
            r = 17 if i == 2 else 13
            draw.ellipse((x-r, y-r, x+r, y+r), fill=accent if i % 2 == 0 else GOLD)
    elif style == "canvas":
        draw.rounded_rectangle((710, 440, 995, 700), 28, outline=fg, width=4)
        draw.ellipse((755, 485, 875, 605), fill=accent)
        draw.polygon([(850, 665), (940, 510), (985, 665)], fill=GOLD)
    elif style == "spotlight":
        draw.ellipse((700, 425, 1010, 735), outline=fg, width=5)
        draw.ellipse((755, 480, 955, 680), outline=accent, width=5)
        draw.line((855, 425, 855, 735), fill=fg, width=3)
        draw.line((700, 580, 1010, 580), fill=fg, width=3)


def create_poster(topic: str, batch_number: int, language: str, post=None) -> bytes:
    """Create a unique 1080x1080 branded poster and return PNG bytes."""
    ensure_fonts()
    post = post or {}
    style = TOPIC_STYLES.get(topic, STYLE_CYCLE[batch_number % len(STYLE_CYCLE)])
    dark = style not in ("layers", "canvas", "interface")
    accent = GOLD if batch_number % 4 == 3 else TEAL

    img = draw_background(style, batch_number)
    draw = ImageDraw.Draw(img)
    draw_topic_motif(draw, style, accent, dark)

    # Stable topic-specific micro-details make the visual feel intentional.
    rng = random.Random(f"{topic}-{batch_number}")
    for _ in range(14):
        x = rng.randint(55, 1025)
        y = rng.randint(180, 900)
        r = rng.choice((3, 4, 6))
        color = (72, 125, 139) if dark else (188, 218, 213)
        draw.ellipse((x-r, y-r, x+r, y+r), fill=color)

    # Logo tile uses the supplied original image, not a recreated mark.
    img = add_logo(img)
    draw = ImageDraw.Draw(img)

    text_color = WHITE if dark else INK
    muted = (174, 197, 207) if dark else MUTED

    badge_font = load_font("Vazirmatn-Bold.ttf", 25)
    title_font = load_font("Vazirmatn-Bold.ttf", 58 if language == "FA" else 54)
    body_font = load_font("Vazirmatn-Regular.ttf", 29 if language == "FA" else 27)
    small_font = load_font("Vazirmatn-Regular.ttf", 22)

    icon = TOPIC_ICONS.get(topic, "●")
    badge_text = f"{icon}  {topic}"
    badge_w = text_width(draw, badge_text, badge_font, "EN") + 54
    badge_x = 64
    badge_y = 72
    rounded_panel(draw, (badge_x, badge_y, badge_x + badge_w, badge_y + 62),
                  28, accent)
    draw_text(draw, (badge_x + 27, badge_y + 12), badge_text,
              badge_font, NAVY, "EN")

    language_label = "فارسی" if language == "FA" else "ENGLISH"
    draw_text(draw, (64, 164), language_label, small_font, muted, language)

    title = post.get("fa_title" if language == "FA" else "en_title", topic)
    body = post.get("fa_body" if language == "FA" else "en_body", "")
    title_lines = wrap_text(title, title_font, 610, draw, language)[:3]

    # Text occupies a dedicated left/central column; motif stays on the right.
    title_y = 290
    for line in title_lines:
        draw_text(draw, (64, title_y), line, title_font, text_color, language)
        title_y += 82

    draw.rounded_rectangle((64, title_y + 12, 250, title_y + 19),
                           radius=3, fill=accent)

    body_lines = wrap_text(body, body_font, 590, draw, language)[:6]
    body_y = title_y + 65
    for line in body_lines:
        draw_text(draw, (64, body_y), line, body_font, muted, language)
        body_y += 48

    # Footer strip and brand signature.
    footer_y = 940
    if dark:
        draw.rounded_rectangle((42, footer_y, 1038, 1040), 28, fill=NAVY_2,
                               outline=(24, 83, 106), width=2)
    else:
        draw.rounded_rectangle((42, footer_y, 1038, 1040), 28, fill=(232, 243, 241),
                               outline=(196, 221, 216), width=2)

    footer_color = WHITE if dark else INK
    brand_font = load_font("Vazirmatn-Bold.ttf", 27)
    brand = "MB WEB DESIGN  •  @MbWebDes"
    draw_text(draw, (540, 974), brand, brand_font, footer_color, "EN", anchor="mm")
    draw.line((90, 1010, 310, 1010), fill=accent, width=3)
    draw.line((770, 1010, 990, 1010), fill=accent, width=3)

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
        caption = (
            f"<b>{post[title_key]}</b>\n\n"
            f"{post[body_key]}\n\n{tags}"
        )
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
