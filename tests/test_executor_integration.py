import unittest
from unittest.mock import Mock
from types import SimpleNamespace

from sdks.novavision.src.base.response import Response as SDKResponse

from sdks.novavision.src.base.request import Request
from src.executors.LockClass import LockClass
from src.models.PackageModel import PackageModel


def validate_response(model):
    if not isinstance(model, PackageModel):
        raise AssertionError("Executor must return a PackageModel.")
    data = model.model_dump(mode="json")
    return PackageModel.model_validate(data).model_dump(mode="json")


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
        self.bootstrap = LockClass.bootstrap(config={})

    def run_frame(self, frame, node="lock-node-1", class_id=0):
        request = Request(request_data(frame, node, class_id))
        executor = LockClass(request, self.bootstrap)

        result = validate_response(executor.run())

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
                output = validate_response(executor.run())
        result = output["configs"]["executor"]["value"]["value"]["outputs"]
        self.assertFalse(result["outputDetections"]["value"][0]["classLocked"])

    def test_live_frames_share_history_across_request_ids(self):
        self.bootstrap["application"] = SimpleNamespace(
            get_flow_uid=Mock(return_value="deployed-flow")
        )
        for frame in range(1, 4):
            data = request_data(frame)
            data["flowUID"] = f"request-{frame}"
            output = validate_response(LockClass(Request(data), self.bootstrap).run())
            detections = output["configs"]["executor"]["value"]["value"]["outputs"]
            self.assertEqual(detections["outputDetections"]["value"][0]["classLocked"], frame == 3)
        self.assertEqual(len(self.bootstrap["class_lock_states"]), 1)

    def test_matched_nodes_do_not_share_votes(self):
        for logical_node, frames in (("left", (1, 2, 3)), ("right", (1,))):
            for frame in frames:
                data = request_data(frame, node="shared-executor")
                data["matchedID"] = logical_node
                output = validate_response(LockClass(Request(data), self.bootstrap).run())
            detections = output["configs"]["executor"]["value"]["value"]["outputs"]
            self.assertEqual(detections["outputDetections"]["value"][0]["classLocked"],
                             logical_node == "left")

    def test_nodes_do_not_share_votes(self):
        for frame in range(1, 4):
            self.run_frame(frame)

        other = self.run_frame(1, node="lock-node-2", class_id=2)
        self.assertFalse(other["classLocked"])
        self.assertEqual(other["classId"], 2)


    def test_sdk_bootstrap_accepts_configuration(self):
        state = LockClass.bootstrap(config=request_data(1))
        self.assertIsInstance(state, dict)
        self.assertIn("class_lock_states", state)
        self.assertIn("class_lock_guard", state)

    def test_sdk_publishes_exactly_one_response(self):
        mqtt = SimpleNamespace(_publish=Mock())
        bootstrap = LockClass.bootstrap(config={})
        bootstrap.update({
            "application": SimpleNamespace(get_matching=lambda: {}),
            "redis_db": SimpleNamespace(),
            "mqtt_client": mqtt,
        })

        data = request_data(1)
        data["api"] = "True"
        data["flowUID"] = "contract-flow"
        executor = LockClass(Request(data), bootstrap)

        model = executor.run()
        validate_response(model)
        mqtt._publish.assert_not_called()

        SDKResponse(context=executor, model=model).response()
        mqtt._publish.assert_called_once()

        import json
        topic, message = mqtt._publish.call_args.args
        response = json.loads(message)
        self.assertEqual(topic, "response")
        self.assertEqual(response["status"], "success")
        self.assertEqual(response["name"], "TrackClassLock")
        self.assertEqual(response["flowUID"], "contract-flow")
        self.assertEqual(response["uID"], "lock-node-1")
        outputs = response["configs"]["executor"]["value"]["value"]["outputs"]
        self.assertIn("outputDetections", outputs)
        self.assertEqual(outputs["outputDetections"]["branch"], "forward")



if __name__ == "__main__":
    unittest.main(verbosity=2)

