# Lock Class

Stabilizes tracked detection classes with confidence-filtered votes. A class locks
when its vote count reaches minVotes and its lead reaches leadMargin. Switching
requires switchAfter consecutive qualifying observations of the same challenger.

## Inputs and state

- inputDetections: list with trackerID (integer), classId, classLabel, confidence,
  optional boundingBox (left, top, width, height) and imgUID.
- inputImage: SDK Image with metadata.frame_index (nonnegative integer), optional
  metadata.loop (default 0) and metadata.video_end.
- Frames must strictly increase within a flow/node and loop. A loop change resets
  history. video_end resets history after processing the final frame.
- State belongs to (flowUID, node uID). Supply flowUID when sharing node IDs across
  flows. Use separate nodes for independent cameras; arbitrary multi-camera input
  on one node is not supported.
- State is process-local. Multiple worker processes do not share votes; restarting
  the service loses history. The bootstrap guard serializes access but does not
  reorder frames.
- stateTtl and reattachWindow are frame counts, not seconds. TTL is applied when
  a frame is processed, not by a background timer.
- IoU reattachment is a spatial heuristic, not identity recognition. A new ID near
  another object's old box can inherit its history. Set reattachWindow=0 to disable.
- After locking, confidence is the mean of qualifying observations supporting the
  locked class; it is not the current detector confidence or a calibrated probability.

## Verification

Core tests require only Python. Run from this directory:

```powershell
python -m unittest discover -s tests -p test_class_lock.py -v
python -m unittest discover -s tests -p test_confidence.py -v
python -m unittest discover -s tests -p test_reattach.py -v
python -m unittest discover -s tests -p test_validation.py -v
```

Full suite requires the actual NovaVision SDK on PYTHONPATH:

```powershell
python -m unittest discover -s tests -v
```

Integration tests replace SDKResponse transport, so passing them does not verify
MQTT/Redis delivery or a live NovaVision workflow.

## Review status

20 core tests passed in Python 3.12. The actual SDK is unavailable in the review
environment, so integration/schema validation must be rerun in the development
SDK environment. No replacement SDK was fabricated.

This review fixes validation before state changes and scopes history by flow/node.
Existing parameter defaults are preserved (including reattachIou=0.3).
apps/client.py, apps/export.py and package installation metadata are not yet present.
Complete these against the current working NovaVision package template before
creating the package. The supplied PDF guide includes older SDK examples and is
not sufficient to certify current deployment compatibility.
