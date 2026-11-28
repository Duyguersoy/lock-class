"""Capacity limits must reject frames before changing history."""

import unittest
from copy import deepcopy

from src.utils.class_lock import ClassLock


def detection(track=1, class_id=0):
    return {
        "trackerID": track,
        "classId": class_id,
        "classLabel": "object",
        "confidence": 0.9,
    }


class CapacityTests(unittest.TestCase):
    def test_track_limit_preserves_history_and_allows_expiry(self):
        engine = ClassLock(state_ttl=2, reattach_window=0)
        engine.MAX_TRACKS = 2
        engine.process([detection(1), detection(2)], "s", 1)
        before = deepcopy(engine.streams)
        with self.assertRaisesRegex(ValueError, "Track history"):
            engine.process([detection(3)], "s", 2)
        self.assertEqual(engine.streams, before)
        result = engine.process([detection(3)], "s", 4)
        self.assertEqual(result[0]["trackerID"], 3)
        self.assertEqual(set(engine.streams["s"]["tracks"]), {3})

    def test_class_limit_preserves_history(self):
        engine = ClassLock(min_votes=10)
        engine.MAX_CLASSES = 2
        engine.process([detection(class_id=0)], "s", 1)
        engine.process([detection(class_id=1)], "s", 2)
        before = deepcopy(engine.streams)
        with self.assertRaisesRegex(ValueError, "Class history"):
            engine.process([detection(class_id=2)], "s", 3)
        self.assertEqual(engine.streams, before)

    def test_stream_limit_requires_explicit_reset(self):
        engine = ClassLock()
        engine.MAX_STREAMS = 1
        engine.process([], "first", 1)
        with self.assertRaisesRegex(ValueError, "Stream capacity"):
            engine.process([], "second", 1)
        self.assertNotIn("second", engine.streams)
        engine.reset("first")
        engine.process([], "second", 1)

    def test_oversized_label_preserves_history(self):
        engine = ClassLock()
        item = detection()
        item["classLabel"] = "x" * (engine.MAX_LABEL_LENGTH + 1)
        with self.assertRaisesRegex(ValueError, "classLabel"):
            engine.process([item], "s", 1)
        self.assertEqual(engine.streams, {})


if __name__ == "__main__":
    unittest.main()
