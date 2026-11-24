import unittest

from src.utils.class_lock import ClassLock


def item(track_id, class_id=0, left=10):
    return {
        "trackerID": track_id,
        "classId": class_id,
        "classLabel": "person" if class_id == 0 else "car",
        "confidence": 0.9,
        "boundingBox": {
            "left": left, "top": 10, "width": 20, "height": 40
        },
    }


class ReattachTests(unittest.TestCase):
    def engine(self, window=3):
        engine = ClassLock(
            min_votes=2,
            lead_margin=1,
            switch_after=3,
            state_ttl=20,
            reattach_window=window,
            reattach_iou=0.5,
        )
        engine.process([item(1)], "camera", 1)
        engine.process([item(1)], "camera", 2)
        return engine

    def test_transfer_at_window_boundary(self):
        engine = self.engine()
        output = engine.process([item(42, 2)], "camera", 5)[0]
        self.assertEqual(output["trackerID"], 42)
        self.assertEqual(output["classId"], 0)
        self.assertTrue(output["classLocked"])
        self.assertNotIn(1, engine.streams["camera"]["tracks"])

    def test_window_expired(self):
        engine = self.engine()
        output = engine.process([item(42, 2)], "camera", 6)[0]
        self.assertFalse(output["classLocked"])

    def test_insufficient_overlap(self):
        engine = self.engine()
        output = engine.process([item(42, 2, left=200)], "camera", 3)[0]
        self.assertFalse(output["classLocked"])

    def test_visible_old_track_cannot_transfer(self):
        engine = self.engine()
        output = engine.process(
            [item(1), item(42, 2)], "camera", 3
        )
        self.assertFalse(output[1]["classLocked"])

    def test_history_cannot_be_used_twice(self):
        engine = self.engine()
        output = engine.process(
            [item(42, 2), item(43, 2)], "camera", 3
        )
        self.assertEqual(
            sum(value["classLocked"] for value in output), 1
        )

    def test_zero_window_disables_transfer(self):
        engine = self.engine(window=0)
        output = engine.process([item(42, 2)], "camera", 3)[0]
        self.assertFalse(output["classLocked"])

    def test_unlocked_history_cannot_transfer(self):
        engine = ClassLock(min_votes=3, lead_margin=1)
        engine.process([item(1)], "camera", 1)
        engine.process([item(42)], "camera", 2)
        self.assertIn(1, engine.streams["camera"]["tracks"])
        self.assertEqual(
            engine.streams["camera"]["tracks"][42]["votes"][0], 1
        )
