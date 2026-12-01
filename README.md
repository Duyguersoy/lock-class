# Track Class Lock

## Overview

TrackClassLock is a NovaVision component that stabilizes tracked object classes
using confidence-filtered temporal voting.

A class locks after reaching both the minimum vote count and the required lead.
A locked class changes only after consecutive qualifying observations support
the same challenger class.

Package identity: `TrackClassLock`. Executor: `LockClass`.

## Inputs

| Name | Value | Requirements |
| --- | --- | --- |
| inputDetections | Flat list of tracked detections | Integer trackerID and classId, string classLabel, confidence in [0, 1] |
| inputImage | One SDK Image | metadata.frame_index must be a nonnegative integer |

Detections may contain boundingBox and imgUID. When supplied, imgUID must match
the input image uID. IoU reattachment requires bounding boxes.

Image metadata may include loop (nonnegative integer, default 0) and video_end
(boolean or case-insensitive "true"/"false" string).

Image bytes are not decoded, modified or copied into the output.

## Configuration Parameters

| Name | Default | Meaning |
| --- | --- | --- |
| minVotes | 10 | Qualifying votes required before locking |
| voteConfidence | 0.6 | Minimum confidence for a vote |
| leadMargin | 3 | Required vote lead over the runner-up |
| switchAfter | 15 | Consecutive qualifying challenger observations |
| stateTtl | 300 | Maximum unseen-track gap, in frame-index units |
| reattachWindow | 30 | Maximum frame-index gap for history transfer; 0 disables it |
| reattachIou | 0.3 | Minimum IoU for history transfer |

## Outputs

`outputDetections` is a flat list of tracked detections.

- trackerID and detection order are preserved.
- Before locking, the input class and confidence are preserved.
- After locking, classId and classLabel identify the locked class.
- Locked confidence is the mean of qualifying votes supporting that class.
- classLocked indicates whether a class is locked.
- Other detection fields are preserved.
- An empty detection list produces an empty output list.

The model schema documents outputStructure and outputNotes.

## Use Case Examples

Connect Video Feed File to YOLO Inference and Object Tracking.
Connect Object Tracking detections and the corresponding Video Feed image
to Track Class Lock.

Use independent nodes for independent cameras. With the defaults, locking
requires at least 10 qualifying votes and a lead of at least 3 votes.

Set reattachWindow to 0 when history must never transfer between tracker IDs.

## Limitations and Notes

- Input is one image and a flat detection list per frame; batch image lists
  are not supported.
- The image source must provide metadata.frame_index. Camera executors that
  omit it require a compatible upstream metadata source.
- Frame indices must strictly increase. Missing indices break a challenger
  streak; repeated or decreasing indices are rejected.
- A successful frame with a new loop or changed settings starts fresh history. video_end clears node history after processing.
- State is process-local and isolated by flow, node uID and optional matchedID.
  During continuous execution, the executor uses the deployed flow UID when
  available so that changes in request IDs between frames preserve vote history.
  Run Flow and API requests use their request flow UID.
- Independent worker processes do not share history. Restarting loses history.
- A node history expires after 900 seconds without successful processing.
  Idle cleanup runs when a subsequent valid input reaches the shared registry.
- Capacity limits: 128 node histories per bootstrap registry, 128 streams per
  engine, 4096 retained/current track IDs per stream, and 256 distinct class IDs
  across retained histories and the current frame.
- Class labels are limited to 1024 characters. Limits are implementation
  constants, not node configuration parameters.
- Capacity violations raise errors rather than silently evicting active history.
  Track capacity is checked before reattachment and may reject a frame even
  when a possible transfer would reduce the retained track count.
- Track expiry is evaluated when processing a frame; stateTtl is not seconds.
- IoU reattachment is a spatial heuristic, not identity recognition.
- Averaged supporting confidence is not a calibrated probability.
- The component adds no direct external service connection, server or GPU
  requirement. Messaging is handled by the NovaVision SDK.

### Verification

- All 44 automated tests passed in the OpenCV image with the NovaVision SDK,
  including a regression test for vote accumulation across changing request IDs.
- In a local continuous run after applying the executor fix to the OpenCV
  container, Track Class Lock returned responses for 99 distinct frames in 12
  seconds. Across those frames, 29 distinct tracker IDs returned
  `classLocked: true` at least once.
- A local NovaVision deployment from `develop` at commit `1b47bff` was
  verified. The deployed executor matched the commit, and the NovaVision Player
  displayed annotated video frames.
- The same commit was built into a wheel and installed in a fresh OpenCV
  container using pip build isolation. The installed model imported successfully,
  and all 44 SDK tests passed from a clean copy of the source. Production
  deployment verification is pending.

## Development

Use the actual NovaVision SDK from the selected image; do not fabricate an SDK.

Run the full suite in the configured SDK environment:

```sh
PYTHONPATH=/opt/project python -m unittest discover -s tests -v
```

Export the schema:

```sh
PYTHONPATH=/opt/project python apps/export.py
```

Build the wheel:

```sh
python setup.py bdist_wheel
```

The executor implements bootstrap(config=...) and returns a PackageModel through
src/utils/response.py. The SDK publishes the returned model.

Use the develop branch for this repository.
Use Conventional Commits, for example:
`fix(executor): return a model for SDK response routing`.

Local pre-commit and GitHub Actions run the independent core tests with
`python apps/test_core.py`. Run the full suite inside the selected SDK image
for executor and transport coverage. The official nv-spec-check, nv-lint and
nv-commit-msg hooks still need the team's configurations.

After PackageModel changes, refresh the Suite schema. New code reaches the
device only after deployment from the configured repository branch.
