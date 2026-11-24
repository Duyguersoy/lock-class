import unittest

from src.utils.class_lock import ClassLock


def item(class_id, confidence):
    return {
        "trackerID": 1,
        "classId": class_id,
        "classLabel": "person" if class_id == 0 else "car",
        "confidence": confidence,
    }


class ConfidenceTests(unittest.TestCase):
    def test_locked_mean_ignores_low_confidence_and_challenger(self):
        engine = ClassLock(
            min_votes=2, lead_margin=1, switch_after=2
        )
        engine.process([item(0, 0.8)], "camera", 1)
        output = engine.process([item(0, 1.0)], "camera", 2)[0]
        self.assertAlmostEqual(output["confidence"], 0.9)

        output = engine.process([item(0, 0.2)], "camera", 3)[0]
        self.assertAlmostEqual(output["confidence"], 0.9)

        output = engine.process([item(2, 0.7)], "camera", 4)[0]
        self.assertEqual(output["classId"], 0)
        self.assertAlmostEqual(output["confidence"], 0.9)

        output = engine.process([item(0, 0.6)], "camera", 5)[0]
        self.assertAlmostEqual(output["confidence"], 0.8)

    def test_switch_uses_only_successful_streak(self):
        engine = ClassLock(
            min_votes=2, lead_margin=1, switch_after=2
        )
        engine.process([item(0, 0.9)], "camera", 1)
        engine.process([item(0, 0.9)], "camera", 2)

        engine.process([item(2, 1.0)], "camera", 3)
        engine.process([item(0, 0.9)], "camera", 4)

        engine.process([item(2, 0.7)], "camera", 5)
        output = engine.process([item(2, 0.9)], "camera", 6)[0]

        self.assertEqual(output["classId"], 2)
        self.assertAlmostEqual(output["confidence"], 0.8)
