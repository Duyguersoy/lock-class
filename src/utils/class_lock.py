from copy import deepcopy
from math import isfinite
from numbers import Real


class ClassLock:
    MAX_TRACKS = 4096
    MAX_CLASSES = 256
    MAX_STREAMS = 128
    MAX_LABEL_LENGTH = 1024

    def __init__(
        self,
        min_votes=10,
        vote_confidence=0.6,
        lead_margin=3,
        switch_after=15,
        state_ttl=300,
        reattach_window=30,
        reattach_iou=0.3,
    ):
        for name, value, minimum in (
            ("min_votes", min_votes, 1), ("lead_margin", lead_margin, 1),
            ("switch_after", switch_after, 1), ("state_ttl", state_ttl, 1),
            ("reattach_window", reattach_window, 0),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
                raise ValueError(f"{name} must be an integer >= {minimum}.")
        for name, value in (("vote_confidence", vote_confidence), ("reattach_iou", reattach_iou)):
            if not self._finite(value) or not 0 <= value <= 1:
                raise ValueError(f"{name} must be finite and between 0 and 1.")
        self.min_votes = min_votes
        self.vote_confidence = vote_confidence
        self.lead_margin = lead_margin
        self.switch_after = switch_after
        self.state_ttl = state_ttl
        self.reattach_window = reattach_window
        self.reattach_iou = reattach_iou
        self.streams = {}

    def _check_capacity(self, detections, stream_id, frame_index):
        if len(detections) > self.MAX_TRACKS:
            raise ValueError("Frame exceeds the supported detection capacity.")

        if stream_id not in self.streams and len(self.streams) >= self.MAX_STREAMS:
            raise ValueError("Stream capacity exceeded; reset an unused stream.")

        stream = self.streams.get(stream_id, {})
        active = {
            track_id: state
            for track_id, state in stream.get("tracks", {}).items()
            if frame_index - state["last_seen"] <= self.state_ttl
        }

        incoming_ids = {item["trackerID"] for item in detections}
        if len(set(active) | incoming_ids) > self.MAX_TRACKS:
            raise ValueError("Track history capacity exceeded.")

        classes = {item["classId"] for item in detections}
        for state in active.values():
            classes.update(state["labels"])
        if len(classes) > self.MAX_CLASSES:
            raise ValueError("Class history capacity exceeded.")

    def reset(self, stream_id):
        self.streams.pop(stream_id, None)

    def process(self, detections, stream_id, frame_index):
        if not stream_id:
            raise ValueError("stream_id must be provided.")

        # Validate the entire frame before expiring, transferring or updating history.
        self._validate_frame(detections, frame_index)
        self._check_capacity(detections, stream_id, frame_index)
        stream = self.streams.setdefault(
            stream_id, {"last_frame": None, "tracks": {}}
        )
        previous = stream["last_frame"]

        if previous is not None and frame_index <= previous:
            raise ValueError(
                "Frames must increase. Reset the stream before replay."
            )

        tracks = stream["tracks"]
        expired = [
            track_id
            for track_id, state in tracks.items()
            if frame_index - state["last_seen"] > self.state_ttl
        ]
        for track_id in expired:
            del tracks[track_id]

        self._reattach(tracks, detections, frame_index)
        result = deepcopy(detections)
        seen = set()

        for detection in result:
            track_id = detection["trackerID"]
            if track_id in seen:
                raise ValueError("Duplicate trackerID in the same frame.")
            seen.add(track_id)

            state = tracks.setdefault(track_id, {
                "votes": {},
                "confidence_sums": {},
                "labels": {},
                "locked": None,
                "challenger": None,
                "streak": 0,
                "streak_confidence_sum": 0.0,
                "last_seen": frame_index,
            })

            consecutive = state["last_seen"] == frame_index - 1
            state["last_seen"] = frame_index
            state["last_box"] = deepcopy(detection.get("boundingBox"))

            class_id = detection["classId"]
            label = detection["classLabel"]
            confidence = detection["confidence"]
            qualifies = confidence >= self.vote_confidence

            if qualifies:
                state["labels"][class_id] = label

            if state["locked"] is None:
                if qualifies:
                    self._add_vote(state, class_id, confidence)
                    ranked = sorted(
                        state["votes"].items(),
                        key=lambda item: (-item[1], item[0]),
                    )
                    winner, count = ranked[0]
                    second = ranked[1][1] if len(ranked) > 1 else 0

                    if (
                        count >= self.min_votes
                        and count - second >= self.lead_margin
                    ):
                        state["locked"] = winner
            else:
                if qualifies and class_id != state["locked"]:
                    if consecutive and state["challenger"] == class_id:
                        state["streak"] += 1
                        state["streak_confidence_sum"] += confidence
                    else:
                        state["challenger"] = class_id
                        state["streak"] = 1
                        state["streak_confidence_sum"] = confidence

                    if state["streak"] >= self.switch_after:
                        state["locked"] = class_id
                        state["votes"] = {class_id: state["streak"]}
                        state["confidence_sums"] = {
                            class_id: state["streak_confidence_sum"]
                        }
                        self._clear_challenger(state)
                else:
                    self._clear_challenger(state)
                    if qualifies:
                        self._add_vote(state, class_id, confidence)

            locked = state["locked"]
            detection["classLocked"] = locked is not None

            if locked is not None:
                detection["classId"] = locked
                detection["classLabel"] = state["labels"][locked]
                mean = (
                    state["confidence_sums"][locked]
                    / state["votes"][locked]
                )
                detection["confidence"] = min(1.0, max(0.0, mean))

        stream["last_frame"] = frame_index
        return result

    @staticmethod
    def _finite(value):
        return isinstance(value, Real) and not isinstance(value, bool) and isfinite(value)

    @classmethod
    def _validate_frame(cls, detections, frame_index):
        if isinstance(frame_index, bool) or not isinstance(frame_index, int) or frame_index < 0:
            raise ValueError("frame_index must be a nonnegative integer.")
        if not isinstance(detections, list):
            raise ValueError("detections must be a list.")
        seen = set()
        for item in detections:
            if not isinstance(item, dict):
                raise ValueError("Each detection must be a dictionary.")
            for key in ("trackerID", "classId"):
                value = item.get(key)
                if isinstance(value, bool) or not isinstance(value, int):
                    raise ValueError(f"{key} must be an integer.")
            if item["trackerID"] in seen:
                raise ValueError("Duplicate trackerID in the same frame.")
            seen.add(item["trackerID"])
            if not isinstance(item.get("classLabel"), str):
                raise ValueError("classLabel must be a string.")
            if len(item["classLabel"]) > cls.MAX_LABEL_LENGTH:
                raise ValueError("classLabel exceeds the supported length.")
            confidence = item.get("confidence")
            if not cls._finite(confidence) or not 0 <= confidence <= 1:
                raise ValueError("confidence must be finite and between 0 and 1.")
            box = item.get("boundingBox")
            if box is not None:
                if not isinstance(box, dict) or any(
                    not cls._finite(box.get(key)) for key in ("left", "top", "width", "height")
                ):
                    raise ValueError("boundingBox must contain finite coordinates.")
                if box["width"] < 0 or box["height"] < 0:
                    raise ValueError("boundingBox dimensions must be nonnegative.")

    @staticmethod
    def _add_vote(state, class_id, confidence):
        state["votes"][class_id] = (
            state["votes"].get(class_id, 0) + 1
        )
        state["confidence_sums"][class_id] = (
            state["confidence_sums"].get(class_id, 0.0) + confidence
        )

    @staticmethod
    def _clear_challenger(state):
        state["challenger"] = None
        state["streak"] = 0
        state["streak_confidence_sum"] = 0.0


    def _reattach(self, tracks, detections, frame_index):
        current_ids = [item["trackerID"] for item in detections]
        if len(current_ids) != len(set(current_ids)):
            raise ValueError("Duplicate trackerID in the same frame.")

        if self.reattach_window <= 0:
            return

        current_ids = set(current_ids)
        candidates = []

        for detection in detections:
            new_id = detection["trackerID"]
            if new_id in tracks:
                continue

            for old_id, state in tracks.items():
                gap = frame_index - state["last_seen"]
                if (
                    old_id in current_ids
                    or state["locked"] is None
                    or not 0 < gap <= self.reattach_window
                ):
                    continue

                overlap = self._iou(
                    state.get("last_box"),
                    detection.get("boundingBox"),
                )
                if overlap > 0 and overlap >= self.reattach_iou:
                    candidates.append((overlap, old_id, new_id))

        # Highest overlap wins; each history and new ID is used once.
        candidates.sort(key=lambda item: (-item[0], item[1], item[2]))
        used_old = set()
        used_new = set()

        for _, old_id, new_id in candidates:
            if old_id in used_old or new_id in used_new:
                continue

            state = tracks.pop(old_id)
            self._clear_challenger(state)
            tracks[new_id] = state
            used_old.add(old_id)
            used_new.add(new_id)

    @staticmethod
    def _iou(first, second):
        if first is None or second is None:
            return 0.0

        left = max(first["left"], second["left"])
        top = max(first["top"], second["top"])
        right = min(
            first["left"] + first["width"],
            second["left"] + second["width"],
        )
        bottom = min(
            first["top"] + first["height"],
            second["top"] + second["height"],
        )

        intersection = max(0.0, right - left) * max(0.0, bottom - top)
        first_area = max(0.0, first["width"]) * max(0.0, first["height"])
        second_area = max(0.0, second["width"]) * max(0.0, second["height"])
        union = first_area + second_area - intersection
        return intersection / union if union > 0 else 0.0
