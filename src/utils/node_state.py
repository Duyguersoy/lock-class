"""Commit one node's history only after a frame and its output validate."""

from copy import copy

from .class_lock import ClassLock, nonnegative_integer


def frame_metadata(metadata):
    if not isinstance(metadata, dict):
        raise ValueError("Image metadata must be a dictionary.")
    frame = nonnegative_integer(metadata.get("frame_index"), "metadata.frame_index")
    loop = nonnegative_integer(metadata.get("loop", 0), "metadata.loop")
    end = metadata.get("video_end", False)
    if isinstance(end, str) and end.lower() in ("true", "false"):
        end = end.lower() == "true"
    if not isinstance(end, bool):
        raise ValueError("metadata.video_end must be a boolean or a true/false string.")
    return frame, loop, end


def process_node(states, node, parameters, metadata, detections, now, limit, ttl, respond):
    """The caller holds the registry lock for this transaction."""
    frame, loop, end = frame_metadata(metadata)
    expired = {key for key, state in states.items() if now - state["last_access"] >= ttl}
    previous = None if node in expired else states.get(node)
    if previous is None and len(states) - len(expired) >= limit:
        raise ValueError("Node history capacity exceeded.")

    if previous is None or loop != previous["loop"] or parameters != previous["parameters"]:
        engine = ClassLock(**parameters)
    else:
        # ClassLock stages touched tracks and replaces a stream after successful processing.
        engine = copy(previous["engine"])
        engine.streams = engine.streams.copy()

    model = respond(engine.process(detections, node, frame))
    for key in expired:
        del states[key]
    if not end:
        states[node] = dict(engine=engine, parameters=parameters, loop=loop, last_access=now)
    elif node in states:
        del states[node]
    return model
