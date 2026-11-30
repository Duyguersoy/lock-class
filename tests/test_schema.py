"""Validate the exported Suite contract against the SDK model."""

import json
import unittest
from pathlib import Path

from pydantic import ValidationError

from src.models.PackageModel import (
    ConfigExecutor, InputDetections, LockClassRequest, LockClassResponse,
    PackageModel, TrackedDetection, VoteConfidence,
)


class SchemaTests(unittest.TestCase):
    def test_export_matches_source(self):
        saved = Path(__file__).resolve().parents[1] / "data.json"
        self.assertEqual(json.loads(saved.read_text(encoding="utf-8")), PackageModel.model_json_schema())

    def test_saved_names_and_single_executor_selector(self):
        schema = PackageModel.model_json_schema()
        definitions = schema["$defs"]
        self.assertEqual(schema["properties"]["name"]["const"], "TrackClassLock")
        self.assertEqual(definitions["ConfigExecutor"]["target"], "value")
        self.assertEqual(definitions["LockClassExecutor"]["properties"]["name"]["const"], "LockClass")
        self.assertEqual(set(definitions["LockClassInputs"]["properties"]), {"inputDetections", "inputImage"})
        self.assertEqual(set(definitions["LockClassOutputs"]["properties"]), {"outputDetections"})

    def test_selector_distinguishes_request_and_response(self):
        for raw, cls in (({"configs": {}}, LockClassRequest),
                         ({"name": "LockClass", "inputs": None, "configs": {}}, LockClassRequest),
                         ({"outputs": {"outputDetections": {"value": []}}}, LockClassResponse)):
            selector = ConfigExecutor.model_validate({"value": {"value": raw}})
            self.assertIsInstance(selector.value.value, cls)

    def test_numeric_form_text_is_valid_and_booleans_are_rejected(self):
        self.assertEqual(VoteConfidence(value="0.6").value, 0.6)
        base = dict(trackerID=4, classId=2, classLabel="car", confidence=0.9)
        for key in ("confidence", "trackerID", "classId"):
            with self.subTest(key=key), self.assertRaises(ValidationError):
                InputDetections(value=[{**base, key: True}])
        with self.assertRaises(ValidationError):
            VoteConfidence(value=True)
        self.assertEqual(TrackedDetection(**base, source="camera").model_dump()["source"], "camera")
