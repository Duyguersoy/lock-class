"""Per-stream voting for class-labelled object tracks."""

from copy import deepcopy
from math import isfinite
from numbers import Real


BOX_FIELDS = ("left", "top", "width", "height")


def nonnegative_integer(value, name, minimum=0):
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}.")
    return value


def finite_number(value):
    return isinstance(value, Real) and not isinstance(value, bool) and isfinite(value)


def unit_interval(value, name):
    if not finite_number(value) or not 0 <= value <= 1:
        raise ValueError(f"{name} must be finite and between 0 and 1.")
    return value


def rectangle(box):
    if box is None:
        return None
    if not isinstance(box, dict) or not all(finite_number(box.get(k)) for k in BOX_FIELDS):
        raise ValueError("boundingBox must contain finite coordinates.")
    x, y, width, height = (box[k] for k in BOX_FIELDS)
    if width < 0 or height < 0:
        raise ValueError("boundingBox dimensions must be nonnegative.")
    return x, y, width, height


def iou(first, second):
    x, y, w, h = first
    a, b, c, d = second
    width = min(x + w, a + c) - max(x, a)
    height = min(y + h, b + d) - max(y, b)
    if width <= 0 or height <= 0:
        return 0.0
    intersection = width * height
    union = w * h + c * d - intersection
    return intersection / union if union > 0 else 0.0


def history_matches(old_boxes, new_boxes, threshold):
    """Greedy maximum IoU with ties ordered by old ID, then new ID.

    A pair preferred by both endpoints can be accepted immediately. Higher
    ranked edges elsewhere cannot claim either endpoint. Follow preferences
    until such a pair is found, then resume from its predecessor. Only the
    search path and remaining endpoints are retained.
    """
    pools = (dict(old_boxes), dict(new_boxes))
    path = []
    while pools[0] and pools[1]:
        if not path:
            path.append((0, next(iter(pools[0]))))
        side, current = path[-1]
        opposite = 1 - side
        box = pools[side][current]
        best_id = None
        best_score = 0
        for candidate, other_box in pools[opposite].items():
            score = iou(box, other_box)
            if score <= 0 or score < threshold:
                continue
            if best_id is None or score > best_score or (score == best_score and candidate < best_id):
                best_id, best_score = candidate, score
        if best_id is None:
            del pools[side][current]
            #path.pop()
        elif len(path) >= 2 and path[-2] == (opposite, best_id):
            del pools[side][current], pools[opposite][best_id]
            del path[-2:]
            yield (current, best_id) if side == 0 else (best_id, current)
        else:
            path.append((opposite, best_id))


def clear_challenger(state):
    state.update(challenger=None, streak=0, streak_sum=0.0)


def new_track():
    state = dict(votes={}, confidence_sums={}, labels={}, locked=None, last_seen=None)
    clear_challenger(state)
    return state


class ClassLock:
    MAX_TRACKS = 4096
    MAX_CLASSES = 256
    MAX_STREAMS = 128
    MAX_LABEL_LENGTH = 1024

    def __init__(self, min_votes=10, vote_confidence=0.6, lead_margin=3,
                 switch_after=15, state_ttl=300, reattach_window=30, reattach_iou=0.3):
        self.min_votes = nonnegative_integer(min_votes, "min_votes", 1)
        self.vote_confidence = unit_interval(vote_confidence, "vote_confidence")
        self.lead_margin = nonnegative_integer(lead_margin, "lead_margin", 1)
        self.switch_after = nonnegative_integer(switch_after, "switch_after", 1)
        self.state_ttl = nonnegative_integer(state_ttl, "state_ttl", 1)
        self.reattach_window = nonnegative_integer(reattach_window, "reattach_window")
        self.reattach_iou = unit_interval(reattach_iou, "reattach_iou")
        self.streams = {}

    def reset(self, stream_id):
        pass
        #self.streams.pop(stream_id)

    def _boxes(self, detections):
        if not isinstance(detections, list):
            raise ValueError("detections must be a list.")
        if len(detections) > self.MAX_TRACKS:
            raise ValueError("Frame exceeds the supported detection capacity.")
        boxes = {}
        for item in detections:
            if not isinstance(item, dict):
                raise ValueError("Each detection must be a dictionary.")
            for key in ("trackerID", "classId"):
                if isinstance(item.get(key), bool) or not isinstance(item.get(key), int):
                    raise ValueError(f"{key} must be an integer.")
            if item["trackerID"] in boxes:
                raise ValueError("Duplicate trackerID in the same frame.")
            label = item.get("classLabel")
            if not isinstance(label, str) or len(label) > self.MAX_LABEL_LENGTH:
                raise ValueError("classLabel must be a string within the supported length.")
            unit_interval(item.get("confidence"), "confidence")
            boxes[item["trackerID"]] = rectangle(item.get("boundingBox"))
        return boxes

    def _observe(self, state, detection, frame, box):
        cls = detection["classId"]
        score = detection["confidence"]
        consecutive = state["last_seen"] == frame - 1
        state.update(last_seen=frame, last_box=box)
        if score < self.vote_confidence:
            clear_challenger(state)
        elif state["locked"] is not None and state["locked"] != cls:
            if not consecutive or state["challenger"] != cls:
                clear_challenger(state)
            state["challenger"] = cls
            state["streak"] += 1
            state["streak_sum"] += score
            if state["streak"] >= self.switch_after:
                state.update(locked=cls, votes={cls: state["streak"]},
                             confidence_sums={cls: state["streak_sum"]},
                             labels={cls: detection["classLabel"]})
                clear_challenger(state)
        else:
            clear_challenger(state)
            votes = state["votes"]
            sums = state["confidence_sums"]
            state["labels"][cls] = detection["classLabel"]
            votes[cls] = votes.get(cls, 0) + 1
            sums[cls] = sums.get(cls, 0.0) + score
            if state["locked"] is None and votes[cls] >= self.min_votes:
                runner_up = max((n for other, n in votes.items() if other != cls), default=0)
                if votes[cls] - runner_up >= self.lead_margin:
                    state["locked"] = cls

        locked = state["locked"]
        detection["classLocked"] = locked is not None
        if locked is not None:
            mean = state["confidence_sums"][locked] / state["votes"][locked]
            detection.update(classId=locked, classLabel=state["labels"][locked],
                             confidence=min(1.0, max(0.0, mean)))

    def process(self, detections, stream_id, frame_index):
        if not stream_id:
            raise ValueError("stream_id must be provided.")
        nonnegative_integer(frame_index, "frame_index")
        boxes = self._boxes(detections)
        stream = self.streams.get(stream_id)
        if stream is None:
            if len(self.streams) >= self.MAX_STREAMS:
                raise ValueError("Stream capacity exceeded; reset an unused stream.")
            tracks = {}
        else:
            if frame_index <= stream["last_frame"]:
                raise ValueError("Frames must increase. Reset the stream before replay.")
            tracks = {k: v for k, v in stream["tracks"].items()
                      if frame_index - v["last_seen"] <= self.state_ttl}
        if len(tracks.keys() | boxes.keys()) > self.MAX_TRACKS:
            raise ValueError("Track history capacity exceeded.")
        classes = {item["classId"] for item in detections}
        for state in tracks.values():
            classes.update(state["labels"])
            if state["challenger"] is not None:
                classes.add(state["challenger"])
        if len(classes) > self.MAX_CLASSES:
            raise ValueError("Class history capacity exceeded.")

        result = deepcopy(detections)
        transferred = {}
        if self.reattach_window:
            old_boxes = {k: v["last_box"] for k, v in tracks.items()
                         if k not in boxes and v["last_box"] is not None
                         and v["locked"] is not None
                         and frame_index - v["last_seen"] <= self.reattach_window}
            new_boxes = {k: box for k, box in boxes.items() if k not in tracks and box is not None}
            for old, new in history_matches(old_boxes, new_boxes, self.reattach_iou):
                pass
                #transferred[new] = tracks.pop(old)
        for detection in result:
            key = detection["trackerID"]
            if key in transferred:
                state = deepcopy(transferred[key])
                clear_challenger(state)
            elif key in tracks:
                state = deepcopy(tracks[key])
            else:
                state = new_track()
            self._observe(state, detection, frame_index, boxes[key])
            tracks[key] = state
        self.streams[stream_id] = {"last_frame": frame_index, "tracks": tracks}
        return result
