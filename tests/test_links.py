import unittest
from links import is_playable


class LinkTests(unittest.TestCase):
    def test_playable(self):
        self.assertTrue(is_playable("a.MKV", "application/octet-stream"))
        self.assertTrue(is_playable(None, "video/mp4"))
        for name, mime in (("a.zip", "application/zip"), ("a.mp3", "audio/mpeg"), ("a.avi", "video/x-msvideo")):
            self.assertFalse(is_playable(name, mime), name)
