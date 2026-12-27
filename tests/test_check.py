"""Synthetic data only. No access to the user's Codex home or network."""

import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.check import classify, read_setting, summarize


class TestSummary(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute(
            "CREATE TABLE logs (id INTEGER PRIMARY KEY, ts, target, feedback_log_body, process_uuid)"
        )

    def add(self, body, target="feedback_tags", turn=1, pid=42, ts=100):
        self.db.execute(
            "INSERT INTO logs(ts, target, feedback_log_body, process_uuid) VALUES(?,?,?,?)",
            (ts, target, f"turn.id={turn:032x} {body}", f"pid:{pid}:local"),
        )

    def summary(self):
        return summarize(self.db, 42, 90)

    def test_runtime_different_from_file(self):
        self.add('"feature.respect_system_proxy":"false"')
        self.assertEqual(classify(True, self.summary()), "stale")

    def test_three_turns_one_connection(self):
        self.add('"feature.respect_system_proxy":"true"')
        self.add("status=101", "codex_api::endpoint::responses_websocket")
        for n in range(3):
            self.add('transport="responses_websocket"', turn=n)
        r = self.summary()
        self.assertEqual((r.handshakes, len(r.turns)), (1, 3))
        self.assertEqual(classify(True, r), "observed")

    def test_five_retries_then_fallback(self):
        self.add('transport="responses_websocket"')
        for n in range(1, 6):
            self.add(f"retrying response stream retries={n} max_retries=5",
                     "codex_core::responses_retry")
        self.add("falling back to HTTP", "codex_core::client")
        self.add('transport="responses_http"')
        r = self.summary()
        self.assertEqual((r.retries, r.exhausted, r.fallbacks), (5, 1, 1))
        self.assertEqual((r.turns[0].transport, r.turns[0].retries), ("HTTP", 5))
        self.assertEqual(classify(None, r), "retry")

    def test_pid_and_time_filter(self):
        self.add('"feature.respect_system_proxy":true', pid=420)
        self.add('"feature.respect_system_proxy":true', ts=80)
        self.assertIsNone(self.summary().enabled)
        self.assertEqual(classify(True, self.summary()), "unknown")

    def test_latest_flag_and_five_latest_turns(self):
        self.add('"feature.respect_system_proxy":"false"')
        self.add('"feature.respect_system_proxy":true')
        for n in range(8):
            self.add('transport="responses_http"', turn=n, ts=100+n)
        r = self.summary()
        self.assertTrue(r.enabled)
        self.assertEqual([t.time for t in r.turns], [107, 106, 105, 104, 103])
        self.assertEqual(classify(True, r), "unknown")

    def test_local_values_not_exposed(self):
        self.add('transport="responses_http" sample_private_value')
        self.assertNotIn("sample_private_value", repr(self.summary()))

    def test_configuration_is_read_only(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.toml"
            self.assertIsNone(read_setting(path))
            data = b"\xef\xbb\xbf[features]\r\nrespect_system_proxy = true\r\n"
            path.write_bytes(data)
            self.assertTrue(read_setting(path))
            self.assertEqual(path.read_bytes(), data)
            path.write_text('features.respect_system_proxy = "false"')
            with self.assertRaises(ValueError):
                read_setting(path)


if __name__ == "__main__":
    unittest.main()
