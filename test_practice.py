import unittest
import numpy as np
from practice import compare, practice, word_activity
from unittest.mock import patch


class WordPracticeTests(unittest.TestCase):
    def test_noise_burst_does_not_stop_recording(self):
        audio = np.zeros(24000, dtype=np.float32)
        audio[3200:5500] = np.random.default_rng(1).normal(0, .09, 2300)
        self.assertFalse(word_activity(audio)["finished"])
        with self.assertRaisesRegex(ValueError, "hear a word"):
            practice("a", audio, lambda: (None, None, {"a": [["AH0"]]}), None)

    @patch("practice.get_speech_timestamps")
    def test_pause_after_speech_only(self, detect):
        detect.return_value = [{"start": 512, "end": 4096}]
        self.assertFalse(word_activity(np.zeros(6000))["finished"])
        self.assertTrue(word_activity(np.zeros(8000))["finished"])
        detect.return_value.append({"start": 7900, "end": 9500})
        self.assertFalse(word_activity(np.zeros(9600))["finished"])

    def test_alternative_pronunciations(self):
        result = compare([["R", "IY1", "D"], ["R", "EH1", "D"]], ["R", "EH", "D"])
        self.assertEqual(result["score"], 100)
        self.assertEqual(result["phones"][1], "EH1")
        self.assertIsNone(result["focus"])

    def test_sound_cue(self):
        result = compare([["TH", "IH1", "NG", "K"]], ["S", "IH", "NG", "K"])
        self.assertEqual(result["focus"], 0)
        self.assertEqual(result["score"], 75)
        self.assertIn("think", result["tip"])

    def test_extra_sound(self):
        result = compare([["K", "AE1", "T"]], ["K", "AE", "T", "AH"])
        self.assertIn("extra", result["tip"])

    def test_no_numeric_score_without_reference(self):
        result = practice("nondictionaryword", np.empty(0), lambda: (None, None, {}), None)
        self.assertNotIn("score", result)

    def test_invalid_input(self):
        for word, audio in [("two words", []), ("read", [np.nan]), ("read", np.zeros(128000))]:
            with self.assertRaises(ValueError):
                practice(word, np.array(audio), None, None)
