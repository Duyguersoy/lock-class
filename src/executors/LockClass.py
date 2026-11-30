"""NovaVision executor for TrackClassLock."""

import sys
from pathlib import Path
from threading import RLock
from time import monotonic

# The SDK launches this file by path on a deployed device.
if not __package__:
    root = Path(__file__).resolve().parents[2]
    if root.name == "TrackClassLock" and root.parent.name == "components":
        sys.path.insert(0, str(root.parent.parent))
        __package__ = "components.TrackClassLock.src.executors"
    elif root.name == "package" and root.parent.name == "novavision":
        sys.path.insert(0, str(root.parent.parent))
        __package__ = "novavision.package.executors"
    else:
        # Source checkout used for direct-file development checks.
        sys.path.insert(0, str(root))
        __package__ = "src.executors"

from sdks.novavision.src.base.component import Component

from ..models.PackageModel import LockClassRequest, PackageModel
from ..utils.node_state import process_node
from ..utils.response import build_response


class LockClass(Component):
    MAX_NODE_STATES = 128
    IDLE_STATE_TTL_SECONDS = 900

    @staticmethod
    def bootstrap(config: dict = None) -> dict:
        return {"class_lock_states": {}, "class_lock_guard": RLock()}

    def __init__(self, request, bootstrap):
        super().__init__(request, bootstrap)
        self.model = PackageModel.model_validate(request.data)
        request.model = self.model
        self.payload = self.model.configs.executor.value.value
        if not isinstance(self.payload, LockClassRequest) or self.payload.inputs is None:
            raise ValueError("LockClass requires image and detection inputs.")
        if not self.model.uID:
            raise ValueError("Node uID must be provided.")
        if "class_lock_states" not in bootstrap or "class_lock_guard" not in bootstrap:
            raise RuntimeError("LockClass.bootstrap() was not initialized.")

    def run(self):
        inputs = self.payload.inputs
        settings = self.payload.configs
        image = inputs.inputImage.value
        detections = []
        for item in inputs.inputDetections.value:
            if item.imgUID is not None and item.imgUID != image.uID:
                raise ValueError("Detection imgUID does not match the input image.")
            detections.append(item.model_dump(mode="python"))

        parameters = dict(
            min_votes=settings.minVotes.value, vote_confidence=settings.voteConfidence.value,
            lead_margin=settings.leadMargin.value, switch_after=settings.switchAfter.value,
            state_ttl=settings.stateTtl.value, reattach_window=settings.reattachWindow.value,
            reattach_iou=settings.reattachIou.value,
        )
        flow_uid = self.model.flowUID
        if self.application is not None and self.debug != "True" and self.api != "True":
            # Request IDs used to route frames can change within one live flow.
            flow_uid = self.application.get_flow_uid(package_uID=self.model.uID) or flow_uid
        node = (flow_uid, self.model.uID, self.model.matchedID)
        with self.bootstrap["class_lock_guard"]:
            return process_node(
                self.bootstrap["class_lock_states"], node, parameters,
                getattr(image, "metadata", None), detections, monotonic(),
                self.MAX_NODE_STATES, self.IDLE_STATE_TTL_SECONDS,
                lambda values: build_response(context=self, detections=values),
            )


if __name__ == "__main__":
    from sdks.novavision.src.helper.executor import Executor

    if len(sys.argv) != 2:
        raise SystemExit("Usage: LockClass.py <topic>")
    Executor(sys.argv[1]).run()
