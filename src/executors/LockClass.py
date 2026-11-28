import sys
from pathlib import Path

# Source layout: <image>/components/<package>/src/executors.
if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[4]))

from threading import RLock

from sdks.novavision.src.base.component import Component
from sdks.novavision.src.base.response import Response as SDKResponse

if __package__:
    from ..models.PackageModel import (
        PackageModel, LockClassRequest, LockClassResponse,
        LockClassOutputs, OutputDetections,
    )
    from ..utils.class_lock import ClassLock
else:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from src.models.PackageModel import (
        PackageModel, LockClassRequest, LockClassResponse,
        LockClassOutputs, OutputDetections,
    )
    from src.utils.class_lock import ClassLock


class LockClass(Component):
    def __init__(self, request, bootstrap):
        super().__init__(request, bootstrap)
        self.request = request
        self.model = PackageModel.model_validate(request.data)
        self.request.model = self.model
        self.payload = self.model.configs.executor.value.value

        if not isinstance(self.payload, LockClassRequest):
            raise ValueError("Executor requires a request payload.")

        if self.payload.inputs is None:
            raise ValueError("Detections and image inputs are required.")

        if not self.model.uID:
            raise ValueError("Node uID must be provided.")

        if "class_lock_states" not in bootstrap:
            raise RuntimeError("LockClass.bootstrap() was not initialized.")

    @staticmethod
    def bootstrap():
        return {
            "class_lock_states": {},
            "class_lock_guard": RLock(),
        }

    def run(self):
        inputs = self.payload.inputs
        settings = self.payload.configs

        parameters = {
            "min_votes": settings.minVotes.value,
            "vote_confidence": settings.voteConfidence.value,
            "lead_margin": settings.leadMargin.value,
            "switch_after": settings.switchAfter.value,
            "state_ttl": settings.stateTtl.value,
            "reattach_window": settings.reattachWindow.value,
            "reattach_iou": settings.reattachIou.value,
        }

        image = inputs.inputImage.value
        metadata = getattr(image, "metadata", None)

        if not isinstance(metadata, dict):
            raise ValueError("Image metadata must be a dictionary.")

        frame_index = metadata.get("frame_index")
        loop = metadata.get("loop", 0)

        if (
            isinstance(frame_index, bool)
            or not isinstance(frame_index, int)
            or frame_index < 0
        ):
            raise ValueError("metadata.frame_index must be a nonnegative integer.")

        if isinstance(loop, bool) or not isinstance(loop, int) or loop < 0:
            raise ValueError("metadata.loop must be a nonnegative integer.")

        detections = [
            item.model_dump(mode="python")
            for item in inputs.inputDetections.value
        ]

        for detection in detections:
            image_uid = detection.get("imgUID")
            if image_uid is not None and image_uid != image.uID:
                raise ValueError("Detection imgUID does not match the input image.")

        # flowUID scopes history across applications/flows sharing a node identifier.
        node_id = (self.model.flowUID, self.model.uID)
        states = self.bootstrap["class_lock_states"]

        with self.bootstrap["class_lock_guard"]:
            state = states.get(node_id)

            if state is None or state["parameters"] != parameters:
                state = {
                    "engine": ClassLock(**parameters),
                    "parameters": parameters,
                    "loop": loop,
                }
                states[node_id] = state

            engine = state["engine"]

            if loop != state["loop"]:
                engine.reset(node_id)
                state["loop"] = loop

            result = engine.process(
                detections=detections,
                stream_id=node_id,
                frame_index=frame_index,
            )

            video_end = metadata.get("video_end", False)
            ended = (
                video_end is True
                or (
                    isinstance(video_end, str)
                    and video_end.lower() == "true"
                )
            )
            if ended:
                engine.reset(node_id)
                del states[node_id]

        response_model = self.model.model_copy(deep=True)
        response_model.configs.executor.value.value = LockClassResponse(
            outputs=LockClassOutputs(
                outputDetections=OutputDetections(value=result)
            )
        )

        return SDKResponse(
            context=self,
            model=response_model,
        ).response()

if __name__ == "__main__":
    from sdks.novavision.src.helper.executor import Executor

    if len(sys.argv) != 2:
        raise SystemExit("Usage: LockClass.py <topic>")
    Executor(sys.argv[1]).run()
