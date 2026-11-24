import unittest

from src.utils.class_lock import ClassLock


def detection(class_id=0, label="person", confidence=0.9):
    return {
        "trackerID": 1,
        "classId": class_id,
        "classLabel": label,
        "confidence": confidence,
        "imgUID": "test-frame",
        "boundingBox": {
            "left": 10, "top": 20, "width": 30, "height": 40
        },
    }


class ClassLockTests(unittest.TestCase):
    def setUp(self):
        self.engine = ClassLock(
            min_votes=3,
            lead_margin=2,
            switch_after=2,
            state_ttl=3,
        )

    def process(self, frame, class_id=0, label="person", confidence=0.9):
        return self.engine.process(
            [detection(class_id, label, confidence)], "camera-1", frame
        )[0]

    def lock_person(self):
        for frame in range(1, 4):
            output = self.process(frame)
        self.assertTrue(output["classLocked"])
        return output

    def test_lock_and_preserve_input(self):
        original = detection()
        self.engine.process([original], "camera-1", 1)
        self.assertNotIn("classLocked", original)
        output = self.process(2)
        self.assertFalse(output["classLocked"])
        output = self.process(3)
        self.assertTrue(output["classLocked"])
        self.assertEqual(output["trackerID"], 1)
        self.assertEqual(output["boundingBox"], original["boundingBox"])

    def test_switch_requires_consecutive_votes(self):
        self.lock_person()
        self.assertEqual(self.process(4, 2, "car")["classId"], 0)
        self.assertEqual(self.process(5, 2, "car")["classId"], 2)

    def test_low_confidence_breaks_switch_streak(self):
        self.lock_person()
        self.process(4, 2, "car")
        self.process(5, 2, "car", confidence=0.2)
        self.assertEqual(self.process(6, 2, "car")["classId"], 0)

    def test_missing_frame_breaks_switch_streak(self):
        self.lock_person()
        self.process(4, 2, "car")
        self.engine.process([], "camera-1", 5)
        self.assertEqual(self.process(6, 2, "car")["classId"], 0)

    def test_expired_track_starts_again(self):
        self.lock_person()
        output = self.process(7, 2, "car")
        self.assertFalse(output["classLocked"])

    def test_streams_are_separate(self):
        self.lock_person()
        output = self.engine.process(
            [detection(2, "car")], "camera-2", 1
        )[0]
        self.assertFalse(output["classLocked"])
        self.assertEqual(output["classId"], 2)

    def test_repeated_frame_is_rejected(self):
        self.process(1)
        with self.assertRaises(ValueError):
            self.process(1)


if __name__ == "__main__":
    unittest.main()
