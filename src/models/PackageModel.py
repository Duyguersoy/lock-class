from typing import List, Literal, Optional, Union

from pydantic import ConfigDict, Field
from sdks.novavision.src.base.model import (
    Package, Config, Configs, Input, Inputs,
    Output, Outputs, Request, Response,
    Detection, Image,
)

class MinVotes(Config):
    """Minimum qualifying votes required before a class can lock."""

    name: Literal["minVotes"] = "minVotes"
    value: int = Field(10, ge=1)
    type: Literal["number"] = "number"
    field: Literal["textInput"] = "textInput"
    class Config:
        title = 'Minimum Votes'
        json_schema_extra = {'shortDescription': 'Minimum qualifying votes required before a class can lock.'}

class VoteConfidence(Config):
    """Minimum detection confidence required to contribute a vote."""

    name: Literal["voteConfidence"] = "voteConfidence"
    value: float = Field(0.6, ge=0, le=1)
    type: Literal["number"] = "number"
    field: Literal["textInput"] = "textInput"
    class Config:
        title = 'Vote Confidence'
        json_schema_extra = {'shortDescription': 'Minimum detection confidence required to contribute a vote.'}

class LeadMargin(Config):
    """Minimum vote lead over the second-ranked class before locking."""

    name: Literal["leadMargin"] = "leadMargin"
    value: int = Field(3, ge=1)
    type: Literal["number"] = "number"
    field: Literal["textInput"] = "textInput"
    class Config:
        title = 'Lead Margin'
        json_schema_extra = {'shortDescription': 'Minimum vote lead over the second-ranked class before locking.'}

class SwitchAfter(Config):
    """Consecutive qualifying observations required to switch the locked class."""

    name: Literal["switchAfter"] = "switchAfter"
    value: int = Field(15, ge=1)
    type: Literal["number"] = "number"
    field: Literal["textInput"] = "textInput"
    class Config:
        title = 'Switch After'
        json_schema_extra = {'shortDescription': 'Consecutive qualifying observations required to switch the locked class.'}

class StateTtl(Config):
    """Maximum frame gap before an unseen track history expires."""

    name: Literal["stateTtl"] = "stateTtl"
    value: int = Field(300, ge=1)
    type: Literal["number"] = "number"
    field: Literal["textInput"] = "textInput"
    class Config:
        title = 'State TTL'
        json_schema_extra = {'shortDescription': 'Maximum frame gap before an unseen track history expires.'}

class ReattachWindow(Config):
    """Maximum frame gap for transferring locked history to a new tracker ID."""

    name: Literal["reattachWindow"] = "reattachWindow"
    value: int = Field(30, ge=0)
    type: Literal["number"] = "number"
    field: Literal["textInput"] = "textInput"
    class Config:
        title = 'Reattach Window'
        json_schema_extra = {'shortDescription': 'Maximum frame gap for transferring locked history to a new tracker ID.'}

class ReattachIou(Config):
    """Minimum bounding-box IoU required for history transfer."""

    name: Literal["reattachIou"] = "reattachIou"
    value: float = Field(0.3, ge=0, le=1)
    type: Literal["number"] = "number"
    field: Literal["textInput"] = "textInput"
    class Config:
        title = 'Reattach IoU'
        json_schema_extra = {'shortDescription': 'Minimum bounding-box IoU required for history transfer.'}


class LockClassConfigs(Configs):
    """Temporal voting and history-transfer settings."""

    minVotes: MinVotes = Field(default_factory=MinVotes)
    voteConfidence: VoteConfidence = Field(default_factory=VoteConfidence)
    leadMargin: LeadMargin = Field(default_factory=LeadMargin)
    switchAfter: SwitchAfter = Field(default_factory=SwitchAfter)
    stateTtl: StateTtl = Field(default_factory=StateTtl)
    reattachWindow: ReattachWindow = Field(default_factory=ReattachWindow)
    reattachIou: ReattachIou = Field(default_factory=ReattachIou)


class TrackedDetection(Detection):
    """An SDK detection with a required tracker ID and class-lock status."""

    trackerID: int
    imgUID: Optional[str] = None
    classLocked: bool = False


class InputDetections(Input):
    """Tracked detections belonging to the current input image."""

    name: Literal["inputDetections"] = "inputDetections"
    value: List[TrackedDetection]
    type: Literal["list"] = "list"
    class Config:
        title = 'Tracked Detections'
        json_schema_extra = {'shortDescription': 'Tracked detections belonging to the current input image.'}


class InputImage(Input):
    """A single SDK image carrying frame_index and optional loop and video_end metadata."""

    name: Literal["inputImage"] = "inputImage"
    value: Image
    type: Literal["object"] = "object"
    class Config:
        title = 'Image'
        json_schema_extra = {'shortDescription': 'A single SDK image carrying frame_index and optional loop and video_end metadata.'}


class OutputDetections(Output):
    """Tracked detections with stabilized class labels and class-lock status."""

    name: Literal["outputDetections"] = "outputDetections"
    value: List[TrackedDetection]
    type: Literal["list"] = "list"
    class Config:
        title = 'Detections'
        json_schema_extra = {'shortDescription': 'Tracked detections with stabilized class labels and class-lock status.', 'outputStructure': [{'boundingBox': {'left': 'float', 'top': 'float', 'width': 'float', 'height': 'float'}, 'confidence': 'float', 'classLabel': 'string', 'classId': 'int', 'trackerID': 'int', 'imgUID': 'string | null', 'classLocked': 'bool'}], 'outputNotes': ['One flat list per input frame; an empty detection list produces an empty list.', 'trackerID is required; boundingBox and imgUID may be absent or null.', 'Input detection fields are preserved except classId, classLabel, confidence and classLocked.', 'Before locking, the original class and confidence are preserved.', 'After locking, confidence is the mean of qualifying votes supporting the locked class.', 'classLocked indicates whether a class is currently locked.', 'Output order follows input order.', 'History is isolated by flowUID and node uID.', 'IoU reattachment is a spatial heuristic and does not guarantee object identity.']}


class LockClassInputs(Inputs):
    """Image metadata and tracked detections for one frame."""

    inputDetections: InputDetections
    inputImage: InputImage


class LockClassOutputs(Outputs):
    """Stabilized tracked detections for the current frame."""

    outputDetections: OutputDetections


class LockClassRequest(Request):
    """Inputs and configuration for the LockClass executor."""

    inputs: Optional[LockClassInputs] = None
    configs: LockClassConfigs = Field(default_factory=LockClassConfigs)

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"target": "configs"},
    )


class LockClassResponse(Response):
    """Outputs produced by the LockClass executor."""

    outputs: LockClassOutputs


class LockClassExecutor(Config):
    """Stabilize tracked object classes across consecutive video frames."""

    name: Literal["LockClass"] = "LockClass"
    value: Union[LockClassRequest, LockClassResponse]
    type: Literal["object"] = "object"
    field: Literal["option"] = "option"

    class Config:
        title = 'Lock Class'
        json_schema_extra = {'target': {'value': 0}, 'shortDescription': 'Stabilize tracked object classes across consecutive video frames.'}


class ConfigExecutor(Config):
    """Select the package executor."""

    name: Literal["ConfigExecutor"] = "ConfigExecutor"
    value: LockClassExecutor
    type: Literal["executor"] = "executor"
    field: Literal["dependentDropdownlist"] = "dependentDropdownlist"

    class Config:
        title = 'Task'
        json_schema_extra = {'target': 'value', 'shortDescription': 'Select the package executor.'}


class PackageConfigs(Configs):
    """Executor configuration for TrackClassLock."""

    executor: ConfigExecutor


class PackageModel(Package):
    """NovaVision component for stabilizing tracked object classes."""

    configs: PackageConfigs
    type: Literal["component"] = "component"
    name: Literal["TrackClassLock"] = "TrackClassLock"