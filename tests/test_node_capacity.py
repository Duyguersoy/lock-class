"""Verify bounded node history and idle cleanup."""

import importlib
import unittest
from unittest.mock import patch

from sdks.novavision.src.base.request import Request
from src.executors.LockClass import LockClass
from test_executor_integration import request_data

executor_module = importlib.import_module("src.executors.LockClass")


class NodeCapacityTests(unittest.TestCase):
    def setUp(self):
        self.bootstrap = LockClass.bootstrap(config={})
        self.limit = patch.object(LockClass, "MAX_NODE_STATES", 1)
        self.timeout = patch.object(LockClass, "IDLE_STATE_TTL_SECONDS", 10)
        self.limit.start()
        self.timeout.start()
        self.addCleanup(self.limit.stop)
        self.addCleanup(self.timeout.stop)

    def run_frame(self, node, frame, now):
        with patch.object(executor_module, "monotonic", return_value=now):
            return LockClass(
                Request(request_data(frame, node=node)), self.bootstrap
            ).run()

    def test_active_node_is_not_evicted_at_capacity(self):
        self.run_frame("first", 1, 0)
        states = self.bootstrap["class_lock_states"]
        original_key = next(iter(states))
        original_state = states[original_key]
        with self.assertRaisesRegex(ValueError, "Node history capacity"):
            self.run_frame("second", 1, 1)
        self.assertEqual(list(states), [original_key])
        self.assertIs(states[original_key], original_state)

    def test_idle_node_is_removed_at_timeout_boundary(self):
        self.run_frame("first", 1, 0)
        self.run_frame("second", 1, 10)
        states = self.bootstrap["class_lock_states"]
        self.assertEqual(len(states), 1)
        self.assertEqual(next(iter(states))[1], "second")

    def test_successful_frame_refreshes_idle_timeout(self):
        self.run_frame("first", 1, 0)
        self.run_frame("first", 2, 9)
        with self.assertRaisesRegex(ValueError, "Node history capacity"):
            self.run_frame("second", 1, 11)
        states = self.bootstrap["class_lock_states"]
        self.assertEqual(next(iter(states))[1], "first")


if __name__ == "__main__":
    unittest.main()
