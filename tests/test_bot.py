import json
import struct
import unittest
import zlib
from pathlib import Path

import bot


class PublisherTests(unittest.TestCase):
    def test_post_library_has_thirty_complete_bilingual_topics(self):
        posts = json.loads(bot.POSTS_PATH.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(posts), 30)
        for post in posts:
            for field in ("topic", "fa_title", "fa_body", "en_title", "en_body"):
                self.assertTrue(post[field].strip())

    def test_poster_is_a_valid_png_with_expected_dimensions(self):
        poster = bot.create_poster("CSS GRID", 3, "EN")
        self.assertTrue(poster.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertEqual(poster[12:16], b"IHDR")
        self.assertEqual(struct.unpack(">II", poster[16:24]), (540, 540))
        self.assertTrue(poster.endswith(b"\x00\x00\x00\x00IEND\xaeB`\x82"))

        offset = 8
        image_data = bytearray()
        while offset < len(poster):
            length = struct.unpack(">I", poster[offset:offset + 4])[0]
            kind = poster[offset + 4:offset + 8]
            data = poster[offset + 8:offset + 8 + length]
            if kind == b"IDAT":
                image_data.extend(data)
            offset += 12 + length
        self.assertEqual(len(zlib.decompress(image_data)), 540 * (540 * 3 + 1))

    def test_scheduler_does_not_exceed_fifteen_daily_batches(self):
        from datetime import datetime
        from zoneinfo import ZoneInfo

        late_day = datetime(2026, 12, 27, 23, 30, tzinfo=ZoneInfo("Asia/Tehran"))
        self.assertEqual(bot.due_batches(late_day, False, 0), 15)
        self.assertEqual(bot.due_batches(late_day, True, 14), 15)


if __name__ == "__main__":
    unittest.main()
