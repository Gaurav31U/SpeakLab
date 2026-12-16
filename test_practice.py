import unittest
import numpy as np
from practice import compare, practice


class WordPracticeTests(unittest.TestCase):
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
