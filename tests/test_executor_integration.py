import unittest
from unittest.mock import patch

from sdks.novavision.src.base.request import Request
from src.executors.lock_class import LockClass
from src.models.PackageModel import PackageModel


class CapturedResponse:
    def __init__(self, context, model):
        self.model = model

    def response(self):
        # Validate the outgoing model again, including its response branch.
        data = self.model.model_dump(mode="json")
        validated = PackageModel.model_validate(data)
        return validated.model_dump(mode="json")


def request_data(frame, node="lock-node-1", class_id=0):
    image_uid = f"frame-{frame}"
    return {
        "name": "TrackClassLock",
        "type": "component",
        "uID": node,
        "configs": {
            "executor": {
                "value": {
                    "value": {
                        "configs": {
                            "minVotes": {"value": 3},
                            "leadMargin": {"value": 2},
                            "switchAfter": {"value": 2},
                        },
                        "inputs": {
                            "inputDetections": {
                                "value": [
                                    {
                                        "trackerID": 7,
                                        "classId": class_id,
                                        "classLabel": (
                                            "person" if class_id == 0 else "car"
                                        ),
                                        "confidence": 0.9,
                                        "imgUID": image_uid,
                                        "boundingBox": {
                                            "left": 10,
                                            "top": 20,
                                            "width": 30,
                                            "height": 40,
                                        },
                                    }
                                ],
                            },
                            "inputImage": {
                                "value": {
                                    "name": image_uid,
                                    "type": "Image",
                                    "uID": image_uid,
                                    "mimeType": "image/jpg",
                                    "encoding": "base64",
                                    "value": "",
                                    "metadata": {
                                        "frame_index": frame,
                                        "loop": 0,
                                        "video_end": "false",
                                    },
                                },
                            },
                        },
                    },
                },
            },
        },
    }


class ExecutorIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.bootstrap = LockClass.bootstrap()

    def run_frame(self, frame, node="lock-node-1", class_id=0):
        request = Request(request_data(frame, node, class_id))
        executor = LockClass(request, self.bootstrap)

        with patch(
            "src.executors.lock_class.SDKResponse",
            CapturedResponse,
        ):
            result = executor.run()

        payload = result["configs"]["executor"]["value"]["value"]
        self.assertIn("outputs", payload)
        self.assertNotIn("inputs", payload)
        return payload["outputs"]["outputDetections"]["value"][0]

    def test_state_survives_new_executor_instances(self):
        self.assertFalse(self.run_frame(1)["classLocked"])
        self.assertFalse(self.run_frame(2)["classLocked"])
        output = self.run_frame(3)

        self.assertTrue(output["classLocked"])
        self.assertEqual(output["trackerID"], 7)
        self.assertEqual(output["imgUID"], "frame-3")
        self.assertEqual(output["boundingBox"]["left"], 10)

        self.assertEqual(self.run_frame(4, class_id=2)["classId"], 0)
        self.assertEqual(self.run_frame(5, class_id=2)["classId"], 2)

    def test_flows_do_not_share_votes(self):
        for flow, frames in (("flow-a", (1, 2, 3)), ("flow-b", (1,))):
            for frame in frames:
                data = request_data(frame)
                data["flowUID"] = flow
                executor = LockClass(Request(data), self.bootstrap)
                with patch("src.executors.lock_class.SDKResponse", CapturedResponse):
                    output = executor.run()
        result = output["configs"]["executor"]["value"]["value"]["outputs"]
        self.assertFalse(result["outputDetections"]["value"][0]["classLocked"])

    def test_nodes_do_not_share_votes(self):
        for frame in range(1, 4):
            self.run_frame(frame)

        other = self.run_frame(1, node="lock-node-2", class_id=2)
        self.assertFalse(other["classLocked"])
        self.assertEqual(other["classId"], 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
