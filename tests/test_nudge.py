import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import nudge


class NudgeTests(unittest.TestCase):
    def snapshot(self, cutoff, updated="2026-12-01T06:46:32Z"):
        return {"cutoff": cutoff, "updated": updated}

    def now(self, value):
        return nudge.parse_instant(value)

    def test_current_snapshot_is_not_behind(self):
        result = nudge.status(self.snapshot("2026-12-01T16:00:00Z"), self.now("2026-12-02T05:10:00+08:00"))
        self.assertFalse(result["behind"])
        self.assertEqual(result["through"].isoformat(), "2026-12-01")

    def test_previous_day_is_behind(self):
        result = nudge.status(self.snapshot("2026-11-30T16:00:00Z"), self.now("2026-12-02T05:10:00+08:00"))
        self.assertTrue(result["behind"])
        self.assertAlmostEqual(result["hours"], 24.0)
        self.assertEqual(result["through"].isoformat(), "2026-11-30")

    def test_cutoff_uses_hong_kong_midnight(self):
        cutoff = nudge.current_cutoff(self.now("2026-12-02T00:30:00+08:00"))
        self.assertEqual(cutoff.astimezone(timezone.utc).isoformat(), "2026-12-01T16:00:00+00:00")

    def test_missing_updated_is_tolerated(self):
        result = nudge.status(self.snapshot("2026-12-01T16:00:00Z", updated=None), self.now("2026-12-02T05:10:00+08:00"))
        self.assertIsNone(result["updated"])
        self.assertFalse(result["behind"])

    def test_status_line_reports_lag(self):
        result = nudge.status(self.snapshot("2026-11-30T16:00:00Z"), self.now("2026-12-02T05:10:00+08:00"))
        self.assertIn("behind by 24.0 h", nudge.format_status(result))


if __name__ == "__main__":
    unittest.main()
