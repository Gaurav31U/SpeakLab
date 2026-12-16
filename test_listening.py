"""Run with python -m unittest after setup. No microphone or user audio needed."""
import unittest
from unittest.mock import patch
import numpy as np

import listening


class ListeningTests(unittest.TestCase):
    def test_too_short(self):
        with patch.object(listening, "session") as model:
            self.assertEqual(listening.estimate(np.zeros(32000), 2), {"status": "short"})
            model.assert_not_called()

    def test_window_shape_and_scale(self):
        with patch.object(listening, "session") as model:
            infer = model.return_value.run
            infer.return_value = [np.array([[3, 4, 3]])]
            short = listening.estimate(np.zeros(64000), 4)
            self.assertTrue(short["repeated"])
            self.assertEqual(infer.call_args.args[1]["input_1"].shape, (1, 144160))
            self.assertEqual(short["speech"], 2.91)
            self.assertEqual(short["background"], 3.93)
            self.assertEqual(short["overall"], 2.78)
            infer.reset_mock()
            self.assertFalse(listening.estimate(np.zeros(320000), 20)["repeated"])
            self.assertGreater(infer.call_count, 1)

    def test_model_loads(self):
        result = listening.estimate(np.random.default_rng(42).normal(0, .04, 160000), 10)
        self.assertEqual(result["status"], "ok")
        for key in ("speech", "background", "overall"):
            self.assertTrue(1 <= result[key] <= 5)
