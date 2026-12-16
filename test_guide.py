"""Tests for reading cues, including repeated and skipped words."""
import unittest
import guide


class ReadingGuideTests(unittest.TestCase):
    def test_progress(self):
        words = "we can do this".split()
        self.assertEqual(guide.position(words, []), 0)
        self.assertEqual(guide.position(words, ["we", "can"]), 2)
        self.assertEqual(guide.position(words, ["we", "this"]), 4)
        self.assertEqual(guide.position(words, ["[unk]"]), 0)

    def test_repeated_words(self):
        words = "go go now go home".split()
        self.assertEqual(guide.position(words, ["go", "go"]), 2)
        self.assertEqual(guide.position(words, words), 5)

    def test_silence_and_release(self):
        from server import tokens
        key = "a" * 36
        for _ in range(5):
            self.assertEqual(guide.follow(key, "Wait for me.", bytes(6400), tokens), {"next": 0})
        guide.follow(key, "", b"", tokens)
        self.assertNotIn(key, guide.active)
