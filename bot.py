import json
import os
import urllib.error
import urllib.request
import io
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent
STATE_PATH = ROOT / "state" / "scheduler.json"
POSTS_PATH = ROOT / "posts.json"
ASSETS = ROOT / "assets"
TIMEZONE = ZoneInfo("Asia/Tehran")
LOCAL_POST_HOURS = (0, 1, 3, 4, 6, 8, 9, 11, 12, 14, 16, 17, 19, 20, 22)

# Modern color palettes
PALETTES = [
    {"bg": [(15, 23, 42), (30, 41, 59)], "accent": (56, 189, 248), "text": (248, 250, 252), "muted": (148, 163, 184)},
    {"bg": [(17, 24, 39), (31, 41, 55)], "accent": (139, 92, 246), "text": (243, 244, 246), "muted": (156, 163, 175)},
    {"bg": [(7, 15, 28), (15, 23, 42)], "accent": (34, 211, 238), "text": (241, 245, 249), "muted": (148, 163, 184)},
    {"bg": [(20, 20, 35), (35, 30, 50)], "accent": (244, 114, 182), "text": (250, 250, 250), "muted": (180, 180, 200)},
    {"bg": [(10, 25, 47), (20, 40, 70)], "accent": (52, 211, 153), "text": (240, 253, 244), "muted": (134, 239, 172)},
    {"bg": [(28, 25, 23), (41, 37, 36)], "accent": (251, 146, 60), "text": (255, 247, 237), "muted": (253, 186, 116)},
]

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


def ensure_fonts():
    """Download Vazirmatn fonts if missing."""
    ASSETS.mkdir(exist_ok=True)
    fonts = {
        "Vazirmatn-Regular.ttf": "https://github.com/rastikerdar/vazirmatn/raw/master/fonts/ttf/Vazirmatn-Regular.ttf",
        "Vazirmatn-Bold.ttf": "https://github.com/rastikerdar/vazirmatn/raw/master/fonts/ttf/Vazirmatn-Bold.ttf",
    }
    for name, url in fonts.items():
        path = ASSETS / name
        if not path.exists():
            print(f"Downloading font: {name}")
            try:
                urllib.request.urlretrieve(url, path)
            except Exception as e:
                print(f"Warning: could not download {name}: {e}")


def load_font(name: str, size: int):
    path = ASSETS / name
    if path.exists():
        return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def create_gradient(size, colors):
    width, height = size
    base = Image.new("RGB", size, colors[0])
    top = Image.new("RGB", size, colors[1])
    mask = Image.new("L", size)
    data = []
    for y in range(height):
        data.extend([int(255 * (y / height))] * width)
    mask.putdata(data)
    base.paste(top, (0, 0), mask)
    return base


def wrap_text(text, font, max_width, draw):
    words = text.split()
    lines = []
    current = ""
    for w in words:
        test = (current + " " + w).strip()
        bbox = draw.textbbox((0, 0), test, font=font)
        if bbox[2] - bbox[0] <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = w
    if current:
        lines.append(current)
    return lines


def create_poster(topic: str, batch_number: int, language: str) -> bytes:
    """Create a beautiful 1080x1080 poster and return PNG bytes."""
    ensure_fonts()

    width = height = 1080
    palette = PALETTES[batch_number % len(PALETTES)]
    accent = palette["accent"]

    # Background gradient
    img = create_gradient((width, height), palette["bg"])
    draw = ImageDraw.Draw(img)

    # Soft decorative circles
    import random
    random.seed(batch_number * 17 + (0 if language == "FA" else 1))
    for _ in range(7):
        r = random.randint(60, 200)
        x = random.randint(-80, width + 80)
        y = random.randint(-80, height + 80)
        overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        od.ellipse([x - r, y - r, x + r, y + r], fill=(*accent, 14))
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
        draw = ImageDraw.Draw(img)

    # Top accent bar
    draw.rectangle([0, 0, width, 14], fill=accent)

    # Topic badge
    badge_font = load_font("Vazirmatn-Bold.ttf", 28)
    icon = TOPIC_ICONS.get(topic, "●")
    badge_text = f"{icon}  {topic}"
    bbox = draw.textbbox((0, 0), badge_text, font=badge_font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    bx, by = 60, 70
    pad_x, pad_y = 28, 14
    draw.rounded_rectangle(
        [bx, by, bx + tw + pad_x * 2, by + th + pad_y * 2],
        radius=32,
        fill=accent,
    )
    draw.text((bx + pad_x, by + pad_y - 2), badge_text, font=badge_font, fill=(15, 23, 42))

    # Language badge (small)
    lang_font = load_font("Vazirmatn-Bold.ttf", 22)
    lang_text = "فارسی" if language == "FA" else "ENGLISH"
    lbbox = draw.textbbox((0, 0), lang_text, font=lang_font)
    ltw = lbbox[2] - lbbox[0]
    draw.rounded_rectangle(
        [width - 60 - ltw - 36, 70, width - 60, 70 + 44],
        radius=22,
        fill=(30, 41, 59),
    )
    draw.text((width - 60 - ltw - 18, 78), lang_text, font=lang_font, fill=accent)

    # Main title area
    title_font = load_font("Vazirmatn-Bold.ttf", 52)
    # For English we use the topic, for FA we also use topic (posts have separate titles in caption)
    display_title = topic

    lines = wrap_text(display_title, title_font, width - 140, draw)
    y = 280
    for line in lines[:3]:
        bbox = draw.textbbox((0, 0), line, font=title_font)
        tw = bbox[2] - bbox[0]
        # Center for modern look
        x = (width - tw) // 2
        draw.text((x, y), line, font=title_font, fill=palette["text"])
        y += 70

    # Accent line under title
    y += 20
    line_w = 180
    draw.rectangle([(width - line_w) // 2, y, (width + line_w) // 2, y + 5], fill=accent)

    # Daily insight number
    num_font = load_font("Vazirmatn-Regular.ttf", 26)
    num_text = f"Daily Insight  ·  {batch_number + 1:02d} / 15"
    nbbox = draw.textbbox((0, 0), num_text, font=num_font)
    ntw = nbbox[2] - nbbox[0]
    draw.text(((width - ntw) // 2, y + 40), num_text, font=num_font, fill=palette["muted"])

    # Bottom brand bar
    draw.rectangle([0, height - 110, width, height], fill=(10, 15, 30))
    brand_font = load_font("Vazirmatn-Bold.ttf", 28)
    brand = "MB Web Design  •  @MbWebDes"
    bbbox = draw.textbbox((0, 0), brand, font=brand_font)
    btw = bbbox[2] - bbbox[0]
    draw.text(((width - btw) // 2, height - 75), brand, font=brand_font, fill=palette["muted"])

    # Small accent dots
    draw.ellipse([width - 90, height - 80, width - 70, height - 60], fill=accent)
    draw.ellipse([70, height - 80, 90, height - 60], fill=accent)

    # Convert to PNG bytes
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
        body.extend(value.encode("utf-8"))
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

    for language, title_key, body_key, tags in (
        ("FA", "fa_title", "fa_body", "#طراحی_وب #رابط_کاربری #UIUX"),
        ("EN", "en_title", "en_body", "#WebDesign #UIUX #DesignTips"),
    ):
        caption = f"<b>{post[title_key]}</b>\n\n{post[body_key]}\n\n{tags}"
        poster = create_poster(post["topic"], batch_number, language)
        send_photo(token, chat_id, caption, poster)
        print(f"Published {language} post for {post['topic']}.")

    state["next_batch"] = batch_number + 1
    STATE_PATH.write_text(
        json.dumps(state, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Saved progress for batch {state['next_batch']}/15 on {today}.")


if __name__ == "__main__":
    main()
