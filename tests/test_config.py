"""Tests du round-trip qBittorrent.ini. Lancer : python -m unittest"""

import os
import tempfile
import unittest

from qbt_optimizer import config as cfg
from qbt_optimizer.settings import build_settings
from qbt_optimizer.trackers import _parse_tracker_list, format_for_qbittorrent

SAMPLE = """[BitTorrent]
Session\\Port=21867
Session\\QueueingSystemEnabled=true

[Network]
Cookies=@Invalid()

[Preferences]
General\\Locale=fr
WebUI\\Address=*
Weird:Key=a:b
Dup=1
Dup=2

[Meta]
MigrationVersion=8
"""

TRACKERS = ["udp://a.example:1337/announce", "https://b.example/announce"]


class ConfigRoundTrip(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".ini")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(SAMPLE)

    def tearDown(self):
        for name in os.listdir(os.path.dirname(self.path)):
            full = os.path.join(os.path.dirname(self.path), name)
            if name.startswith(os.path.basename(self.path)):
                os.remove(full)

    def _apply_and_write(self):
        conf = cfg.read(self.path)
        settings = build_settings(1000, 50000, format_for_qbittorrent(TRACKERS), 8)
        changes = cfg.apply(conf, settings)
        cfg.write(conf, self.path)
        with open(self.path, encoding="utf-8") as f:
            return f.read(), changes

    def test_trackers_on_one_line_with_escaped_newlines(self):
        text, _ = self._apply_and_write()
        lines = [ln for ln in text.splitlines() if ln.startswith("Session\\AdditionalTrackers=")]
        self.assertEqual(len(lines), 1)
        self.assertEqual(
            lines[0],
            "Session\\AdditionalTrackers=udp://a.example:1337/announce\\nhttps://b.example/announce",
        )

    def test_native_format_preserved(self):
        text, _ = self._apply_and_write()
        self.assertIn("Session\\Port=50000\n", text)
        self.assertIn("Weird:Key=a:b\n", text)  # ":" n'est pas un séparateur
        self.assertIn("Cookies=@Invalid()\n", text)
        self.assertIn("MigrationVersion=8\n", text)
        self.assertNotIn(" = ", text)
        self.assertIn("[Network]\n", text)
        self.assertIn("PortForwardingEnabled=true\n", text)

    def test_legacy_keys_only_updated_if_present(self):
        text, _ = self._apply_and_write()
        self.assertNotIn("Connection\\PortRangeMin", text)

        conf = cfg.read(self.path)
        conf.set("Preferences", "Connection\\PortRangeMin", "6881")
        cfg.write(conf, self.path)
        text, changes = self._apply_and_write()
        self.assertIn("Connection\\PortRangeMin=50000\n", text)

    def test_summary_counts_trackers(self):
        _, changes = self._apply_and_write()
        tracker_rows = [c for c in changes if c[1].endswith("AdditionalTrackers")]
        self.assertEqual(tracker_rows[0][3], "2 trackers")

    def test_backup_never_overwrites(self):
        first = cfg.backup(self.path)
        second = cfg.backup(self.path)
        self.assertNotEqual(first, second)
        self.assertTrue(os.path.exists(first) and os.path.exists(second))

    def test_multiline_value_rejected(self):
        conf = cfg.read(self.path)
        with self.assertRaises(ValueError):
            cfg.apply(conf, {"BitTorrent": {"Session\\AdditionalTrackers": "a\nb"}})


class TrackerParsing(unittest.TestCase):
    def test_dedupe_and_filter(self):
        text = "udp://a/announce\n\nudp://a/announce\nfoo\nhttp://b/announce\n"
        self.assertEqual(_parse_tracker_list(text), ["udp://a/announce", "http://b/announce"])


if __name__ == "__main__":
    unittest.main()
