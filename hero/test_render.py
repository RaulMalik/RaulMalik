import json
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

import render


def calendar(counts, start=date(2025, 12, 14)):
    days = [{"date": (start + timedelta(i)).isoformat(), "weekday": (start + timedelta(i)).isoweekday() % 7,
             "contributionCount": c, "contributionLevel": "NONE"} for i, c in enumerate(counts)]
    weeks = [{"contributionDays": days[i:i + 7]} for i in range(0, len(days), 7)]
    cal = {"totalContributions": sum(counts), "weeks": weeks}
    return {"data": {"user": {"contributionsCollection": {"contributionCalendar": cal}}}}


class Render(unittest.TestCase):
    def write(self, data):
        f = Path(tempfile.mkdtemp()) / "c.json"
        f.write_text(json.dumps(data))
        return f

    def test_levels(self):
        _, days = render.load(self.write(calendar([0, 1, 3, 10, 40, 40, 40] * 2)))
        lv = render.levels(days)
        self.assertEqual([lv[d["date"]] for d in days[:5]], [0, 1, 2, 3, 4])

    def test_total_must_add_up(self):
        data = calendar([1, 2, 3])
        data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"] = 7
        with self.assertRaises(SystemExit):
            render.load(self.write(data))

    def test_part_of_day(self):
        self.assertEqual(render.part_of_day(datetime(2026, 1, 1, 5, 59)), "night")
        self.assertEqual(render.part_of_day(datetime(2026, 1, 1, 6, 0)), "morning")
        self.assertEqual(render.part_of_day(datetime(2026, 1, 1, 23, 0)), "night")

    def test_night_has_no_motion(self):
        cal, days = render.load(self.write(calendar([2, 0, 5] * 120)))
        day, night = render.render(cal, days, "morning", "dark"), render.render(cal, days, "night", "dark")
        self.assertIn("animation", day)
        self.assertNotIn("animation", night)
        self.assertNotIn("animateTransform", night)


if __name__ == "__main__":
    unittest.main()
