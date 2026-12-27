import json
import os
import struct
import urllib.error
import urllib.request
import zlib
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


ROOT = Path(__file__).resolve().parent
STATE_PATH = ROOT / "state" / "scheduler.json"
POSTS_PATH = ROOT / "posts.json"
TIMEZONE = ZoneInfo("Asia/Tehran")
LOCAL_POST_HOURS = (0, 1, 3, 4, 6, 8, 9, 11, 12, 14, 16, 17, 19, 20, 22)
WIDTH = 540
HEIGHT = 540
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01111", "10000", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "J": ("00111", "00010", "00010", "00010", "10010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "10000", "11110", "00001", "00001", "11110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    "@": ("01110", "10001", "10111", "10101", "10111", "10000", "01110"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    ":": ("00000", "00100", "00100", "00000", "00100", "00100", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "00110", "00110"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
}
PALETTES = (
    ((17, 24, 39), (80, 70, 229), (45, 212, 191)),
    ((18, 32, 50), (14, 116, 144), (125, 211, 252)),
    ((35, 22, 45), (147, 51, 234), (244, 114, 182)),
    ((22, 35, 30), (22, 163, 74), (163, 230, 53)),
    ((40, 29, 18), (217, 119, 6), (253, 224, 71)),
    ((24, 30, 48), (37, 99, 235), (196, 181, 253)),
)


def set_pixel(pixels, x, y, color):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        offset = (y * WIDTH + x) * 3
        pixels[offset:offset + 3] = bytes(color)


def rectangle(pixels, x0, y0, x1, y1, color):
    for y in range(max(0, y0), min(HEIGHT, y1)):
        start = (y * WIDTH + max(0, x0)) * 3
        end = (y * WIDTH + min(WIDTH, x1)) * 3
        pixels[start:end] = bytes(color) * ((end - start) // 3)


def circle(pixels, cx, cy, radius, color):
    radius_sq = radius * radius
    for y in range(max(0, cy - radius), min(HEIGHT, cy + radius + 1)):
        for x in range(max(0, cx - radius), min(WIDTH, cx + radius + 1)):
            if (x - cx) ** 2 + (y - cy) ** 2 <= radius_sq:
                set_pixel(pixels, x, y, color)


def draw_line(pixels, x0, y0, x1, y1, color, width=1):
    dx = abs(x1 - x0)
    sx = 1 if x0 < x1 else -1
    dy = -abs(y1 - y0)
    sy = 1 if y0 < y1 else -1
    error = dx + dy
    while True:
        for offset in range(-(width // 2), width // 2 + 1):
            set_pixel(pixels, x0, y0 + offset, color)
        if x0 == x1 and y0 == y1:
            break
        doubled_error = 2 * error
        if doubled_error >= dy:
            error += dy
            x0 += sx
        if doubled_error <= dx:
            error += dx
            y0 += sy


def draw_text(pixels, text, x, y, scale, color):
    cursor = x
    for character in text.upper():
        if character == " ":
            cursor += 4 * scale
            continue
        glyph = FONT.get(character)
        if glyph:
            for row, bits in enumerate(glyph):
                for column, bit in enumerate(bits):
                    if bit == "1":
                        rectangle(
                            pixels,
                            cursor + column * scale,
                            y + row * scale,
                            cursor + (column + 1) * scale,
                            y + (row + 1) * scale,
                            color,
                        )
        cursor += 6 * scale
    return cursor


def wrap_title(title, max_characters=24):
    words = title.upper().split()
    lines = []
    line = ""
    for word in words:
        candidate = f"{line} {word}".strip()
        if len(candidate) > max_characters and line:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    return lines[:3]


def png_chunk(kind, data):
    payload = kind + data
    return struct.pack(">I", len(data)) + payload + struct.pack(">I", zlib.crc32(payload) & 0xFFFFFFFF)


def create_poster(topic, batch_number, language):
    background, accent, highlight = PALETTES[batch_number % len(PALETTES)]
    brand_yellow = (245, 176, 65)
    pixels = bytearray(WIDTH * HEIGHT * 3)
    for y in range(HEIGHT):
        blend = y / HEIGHT
        row_color = tuple(
            int(background[channel] * (1 - blend * 0.28) + accent[channel] * blend * 0.28)
            for channel in range(3)
        )
        start = y * WIDTH * 3
        pixels[start:start + WIDTH * 3] = bytes(row_color) * WIDTH

    for x in range(24, WIDTH, 32):
        for y in range(24, HEIGHT, 32):
            set_pixel(pixels, x, y, (70, 82, 107))
    circle(pixels, 460, 95, 70, accent)
    circle(pixels, 460, 95, 45, background)
    circle(pixels, 460, 95, 20, highlight)
    draw_text(pixels, "MB", 64, 61, 7, (248, 250, 252))
    draw_line(pixels, 56, 148, 167, 81, highlight, width=11)
    for row in range(20):
        rectangle(pixels, 76 + row // 2, 126 + row, 97, 127 + row, brand_yellow)

    rectangle(pixels, 36, 173, 504, 480, (15, 23, 42))
    rectangle(pixels, 36, 173, 44, 480, highlight)
    draw_text(pixels, f"WEB DESIGN / {language}", 68, 209, 3, highlight)
    draw_text(pixels, f"DAILY INSIGHT {batch_number + 1:02d}", 68, 249, 2, (148, 163, 184))
    draw_text(pixels, "@MBWEBDES", 68, 276, 2, highlight)
    for index, line in enumerate(wrap_title(topic)):
        draw_text(pixels, line, 68, 306 + index * 47, 4, (248, 250, 252))
    draw_text(pixels, "DESIGN WITH PURPOSE", 68, 431, 2, (203, 213, 225))
    rectangle(pixels, 68, 459, 164, 465, accent)
    draw_text(pixels, "___________ MB ____________", 112, 504, 2, highlight)

    raw = bytearray()
    stride = WIDTH * 3
    for y in range(HEIGHT):
        raw.append(0)
        raw.extend(pixels[y * stride:(y + 1) * stride])
    return (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", struct.pack(">2I5B", WIDTH, HEIGHT, 8, 2, 0, 0, 0))
        + png_chunk(b"IDAT", zlib.compress(bytes(raw), level=8))
        + png_chunk(b"IEND", b"")
    )


def send_photo(token, chat_id, caption, photo):
    boundary = "----WebDesignBotBoundary"
    fields = {
        "chat_id": chat_id,
        "caption": caption,
    }
    body = bytearray()
    for name, value in fields.items():
        body.extend(f"--{boundary}\r\n".encode())
        body.extend(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode())
        body.extend(value.encode("utf-8"))
        body.extend(b"\r\n")
    body.extend(f"--{boundary}\r\n".encode())
    body.extend(b'Content-Disposition: form-data; name="photo"; filename="web-design-tip.png"\r\n')
    body.extend(b"Content-Type: image/png\r\n\r\n")
    body.extend(photo)
    body.extend(f"\r\n--{boundary}--\r\n".encode())

    request = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendPhoto",
        data=bytes(body),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.loads(response.read())
    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Telegram returned HTTP {error.code}: {details}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"Could not reach the Telegram Bot API: {error.reason}") from error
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
        raise RuntimeError("Set the TELEGRAM_BOT_TOKEN GitHub Actions secret before enabling the bot.")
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
        ("FA", "fa_title", "fa_body", "#طراحی_وب #رابط_کاربری"),
        ("EN", "en_title", "en_body", "#WebDesign #UIUX"),
    ):
        caption = f"{post[title_key]}\n\n{post[body_key]}\n\n{tags}"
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
