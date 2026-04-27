import time
import unittest

from app.integrations.wb.analytics_cache import TTLCache


class TestTTLCache(unittest.TestCase):
    def test_missing_key_returns_none(self):
        cache = TTLCache()
        self.assertIsNone(cache.get("missing"))

    def test_set_and_get(self):
        cache = TTLCache()
        cache.set("k", "v", ttl_seconds=60)
        self.assertEqual(cache.get("k"), "v")

    def test_expired_returns_none(self):
        cache = TTLCache()
        cache.set("k", "v", ttl_seconds=0.001)
        time.sleep(0.01)
        self.assertIsNone(cache.get("k"))

    def test_invalidate(self):
        cache = TTLCache()
        cache.set("k", "v", ttl_seconds=60)
        cache.invalidate("k")
        self.assertIsNone(cache.get("k"))

    def test_invalidate_missing_no_error(self):
        cache = TTLCache()
        cache.invalidate("nonexistent")  # должно не упасть

    def test_clear(self):
        cache = TTLCache()
        cache.set("a", 1, 60)
        cache.set("b", 2, 60)
        cache.clear()
        self.assertIsNone(cache.get("a"))
        self.assertIsNone(cache.get("b"))
