import argparse
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import clip  # noqa: E402


class Times(unittest.TestCase):
    def test_reads_times(self):
        self.assertEqual(clip.seconds("18:25.75"), 1105.75)
        self.assertEqual(clip.seconds("1:02:03"), 3723)
        self.assertEqual(clip.seconds("1105.75"), 1105.75)

    def test_rejects_bad_times(self):
        for bad in ("", "abc", "-5", "1:2:3:4"):
            with self.assertRaises(argparse.ArgumentTypeError):
                clip.seconds(bad)

    def test_writes_times(self):
        self.assertEqual(clip.clock(1105.75), "18:25.75")
        self.assertEqual(clip.clock(3723), "1:02:03.00")
        self.assertEqual(clip.clock(59.999), "1:00.00")


class Videos(unittest.TestCase):
    def test_finds_the_id(self):
        for link in ("BO31YoJyZS0", "https://www.youtube.com/watch?v=BO31YoJyZS0&t=1117s", "https://youtu.be/BO31YoJyZS0?t=5",
                     "https://www.youtube.com/live/BO31YoJyZS0"):
            self.assertEqual(clip.video_id(link), "BO31YoJyZS0")
        self.assertEqual(clip.video_id("https://youtu.be/-LFmRl4JaIg"), "-LFmRl4JaIg")

    def test_rejects_other_links(self):
        with self.assertRaises(argparse.ArgumentTypeError):
            clip.video_id("https://example.com/video")

    def test_name_cannot_leave_the_folder(self):
        with self.assertRaises(argparse.ArgumentTypeError):
            clip.file_name("../clip")


class Cuts(unittest.TestCase):
    pauses = [(10.0, 10.5), (20.0, 21.0)]

    def test_stays_inside_a_pause(self):
        self.assertEqual(clip.snap(10.2, self.pauses, True), (10.2, True))

    def test_moves_into_a_near_pause(self):
        start, moved = clip.snap(10.8, self.pauses, True)
        self.assertTrue(moved)
        self.assertAlmostEqual(start, 10.38)
        end, moved = clip.snap(19.7, self.pauses, False)
        self.assertTrue(moved)
        self.assertAlmostEqual(end, 20.12)

    def test_leaves_a_cut_with_no_pause_near(self):
        self.assertEqual(clip.snap(15.0, self.pauses, True), (15.0, False))


class Quotes(unittest.TestCase):
    heard = "By 2030, we'll probably have thousands to millions of, um, humanoids"

    def test_whole_quote(self):
        self.assertEqual(clip.missing("we’ll probably have thousands to millions of humanoids", self.heard), [])

    def test_cut_off_quote(self):
        self.assertEqual(clip.missing("millions of humanoids by next year", self.heard), ["by", "next", "year"])


if __name__ == "__main__":
    unittest.main()
