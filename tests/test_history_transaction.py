"""Regression tests for transactional history and bounded IoU matching."""

import random
import unittest
from copy import deepcopy

from src.utils.class_lock import history_matches, iou
from src.utils.node_state import process_node


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.states = {}
        self.detection = dict(trackerID=7, classId=1, classLabel="car", confidence=0.9)

    def frame(self, frame, loop=0, parameters=None, detections=None, respond=list, **metadata):
        return process_node(
            self.states, "node", parameters or {}, dict(frame_index=frame, loop=loop, **metadata),
            [self.detection] if detections is None else detections, frame, 128, 900, respond,
        )

    def test_bad_frame_on_loop_change_preserves_history(self):
        self.frame(1)
        prior = self.states["node"]
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.frame(2, loop=1, detections=[self.detection, self.detection])
        self.assertIs(self.states["node"], prior)
        self.frame(2)
        votes = self.states["node"]["engine"].streams["node"]["tracks"][7]["votes"]
        self.assertEqual(votes, {1: 2})

    def test_rejected_configuration_change_does_not_consume_node_or_votes(self):
        with self.assertRaises(ValueError):
            self.frame(1, detections=[{}])
        self.assertEqual(self.states, {})
        self.frame(1)
        prior = self.states["node"]
        with self.assertRaises(ValueError):
            self.frame(2, parameters={"min_votes": 4}, detections=[{}])
        self.assertIs(self.states["node"], prior)

    def test_response_failure_allows_same_frame_to_be_retried(self):
        def fail(_):
            raise ValueError("invalid output")

        self.frame(1)
        prior = deepcopy(self.states["node"]["engine"].streams)
        with self.assertRaisesRegex(ValueError, "invalid output"):
            self.frame(2, respond=fail, video_end=True)
        self.assertEqual(self.states["node"]["engine"].streams, prior)
        self.frame(2, video_end="TRUE")
        self.assertEqual(self.states, {})

    def test_invalid_end_flag_preserves_history(self):
        self.frame(1)
        with self.assertRaisesRegex(ValueError, "video_end"):
            self.frame(2, video_end="maybe")
        self.frame(2)

    def test_video_end_without_active_history(self):
        for previous_frame in (None, 1):
            with self.subTest(previous_frame=previous_frame):
                self.states.clear()
                if previous_frame is not None:
                    self.frame(previous_frame)
                result = self.frame(901, video_end=True)
                self.assertEqual(result[0]["trackerID"], 7)
                self.assertEqual(self.states, {})

    def test_matching_matches_sorted_edges_including_ties(self):
        rng = random.Random(918)
        for _ in range(200):
            def boxes():
                return {key: (rng.randrange(5), rng.randrange(5), 3, 4)
                        for key in rng.sample(range(9), rng.randrange(1, 8))}

            old, new = boxes(), boxes()
            threshold = rng.choice([0, 0.2, 0.5, 1])
            edges = sorted((-iou(a, b), i, j) for i, a in old.items() for j, b in new.items())
            expected, occupied_old, occupied_new = set(), set(), set()
            for negative_score, i, j in edges:
                if negative_score >= 0 or -negative_score < threshold:
                    continue
                if i not in occupied_old and j not in occupied_new:
                    occupied_old.add(i)
                    occupied_new.add(j)
                    expected.add((i, j))
            self.assertEqual(set(history_matches(old, new, threshold)), expected)
