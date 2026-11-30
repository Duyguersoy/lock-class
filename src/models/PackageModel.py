"""Public schema for the TrackClassLock component."""

from typing import Annotated, List, Literal, Optional, Union

from pydantic import BeforeValidator, Field, model_validator
from sdks.novavision.src.base.model import (
    Package, Config, Configs, Input, Inputs,
    Output, Outputs, Request, Response,
    Detection, Image,
)

def reject_boolean(value):
    """Allow numeric form text while rejecting booleans as measurements and IDs."""
    if isinstance(value, bool):
        raise ValueError("A numeric value is required.")
    return value


NumberInput = Annotated[float, BeforeValidator(reject_boolean)]
IntegerInput = Annotated[int, BeforeValidator(reject_boolean)]


class MinVotes(Config):
    """Minimum qualifying votes required before a class can lock."""

    name: Literal["minVotes"] = "minVotes"
    value: IntegerInput = Field(10, ge=1)
    type: Literal["number"] = "number"
    field: Literal["textInput"] = "textInput"

    class Config:
        title = "Minimum Votess"
        json_schema_extra = {
            "shortDescription": "Minimum qualifying votes required before a class can lock."
        }


class VoteConfidence(Config):
    """Minimum detection confidence required to contribute a vote."""

    name: Literal["voteConfidence"] = "voteConfidence"
    value: NumberInput = Field(0.6, ge=0.0, le=1.0)
    type: Literal["number"] = "number"
    field: Literal["textInput"] = "textInput"

    class Config:
        title = "Vote Confidence"
        json_schema_extra = {
            "shortDescription": "Minimum detection confidence required to contribute a vote."
        }


class LeadMargin(Config):
    """Minimum vote lead over the second-ranked class before locking."""

    name: Literal["leadMargin"] = "leadMargin"
    value: IntegerInput = Field(3, ge=1)
    type: Literal["number"] = "number"
    field: Literal["textInput"] = "textInput"

    class Config:
        title = "Lead Margin"
        json_schema_extra = {
            "shortDescription": "Minimum vote lead over the second-ranked class before locking."
        }


class SwitchAfter(Config):
    """Consecutive qualifying observations required to switch the locked class."""

    name: Literal["switchAfter"] = "switchAfter"
    value: IntegerInput = Field(15, ge=1)
    type: Literal["number"] = "number"
    field: Literal["textInput"] = "textInput"

    class Config:
        title = "Switch After"
        json_schema_extra = {
            "shortDescription": "Consecutive qualifying observations required to switch the locked class."
        }


class StateTtl(Config):
    """Maximum frame gap before an unseen track history expires."""

    name: Literal["stateTtl"] = "stateTtl"
    value: IntegerInput = Field(300, ge=1)
    type: Literal["number"] = "number"
    field: Literal["textInput"] = "textInput"

    class Config:
        title = "State TTL"
        json_schema_extra = {
            "shortDescription": "Maximum frame gap before an unseen track history expires."
        }


class ReattachWindow(Config):
    """Maximum frame gap for transferring locked history to a new tracker ID."""

    name: Literal["reattachWindow"] = "reattachWindow"
    value: IntegerInput = Field(30, ge=0)
    type: Literal["number"] = "number"
    field: Literal["textInput"] = "textInput"

    class Config:
        title = "Reattach Window"
        json_schema_extra = {
            "shortDescription": "Maximum frame gap for transferring locked history to a new tracker ID."
        }


class ReattachIou(Config):
    """Minimum bounding-box IoU required for history transfer."""

    name: Literal["reattachIou"] = "reattachIou"
    value: NumberInput = Field(0.3, ge=0.0, le=1.0)
    type: Literal["number"] = "number"
    field: Literal["textInput"] = "textInput"

    class Config:
        title = "Reattach IoU"
        json_schema_extra = {
            "shortDescription": "Minimum bounding-box IoU required for history transfer."
        }


class TrackedDetection(Detection):
    """An SDK detection with a required tracker ID and class-lock status."""

    trackerID: IntegerInput
    classId: IntegerInput
    confidence: NumberInput = Field(ge=0.0, le=1.0)
    imgUID: Optional[str] = None
    classLocked: bool = False

    class Config:
        title = "Tracked Detection"
        json_schema_extra = {
            "shortDescription": "An SDK detection with a required tracker ID and class-lock status.",
        }


class InputDetections(Input):
    """Tracked detections belonging to the current input image."""

    name: Literal["inputDetections"] = "inputDetections"
    value: List[TrackedDetection]
    type: Literal["list"] = "list"

    class Config:
        title = "Tracked Detections"
        json_schema_extra = {
            "shortDescription": "Tracked detections belonging to the current input image."
        }


class InputImage(Input):
    """A single SDK image carrying frame_index and optional loop and video_end metadata."""

    name: Literal["inputImage"] = "inputImage"
    value: Image
    type: Literal["object"] = "object"

    class Config:
        title = "Image"
        json_schema_extra = {
            "shortDescription": "A single SDK image carrying frame_index and optional loop and video_end metadata."
        }


class OutputDetections(Output):
    """Tracked detections with stabilized class labels and class-lock status."""

    name: Literal["outputDetections"] = "outputDetections"
    value: List[TrackedDetection]
    type: Literal["list"] = "list"

    class Config:
        title = "Detections"
        json_schema_extra = {
            "shortDescription": "Tracked detections with stabilized class labels and class-lock status.",
            "outputStructure": [
                {
                    "boundingBox": {
                        "left": "float",
                        "top": "float",
                        "width": "float",
                        "height": "float"
                    },
                    "confidence": "float",
                    "classLabel": "string",
                    "classId": "int",
                    "trackerID": "int",
                    "imgUID": "string | null",
                    "classLocked": "bool"
                }
            ],
            "outputNotes": [
                "One flat list per input frame; an empty detection list produces an empty list.",
                "trackerID is required; boundingBox and imgUID may be absent or null.",
                "Input detection fields are preserved except classId, classLabel, confidence and classLocked.",
                "Before locking, the original class and confidence are preserved.",
                "After locking, confidence is the mean of qualifying votes supporting the locked class.",
                "classLocked indicates whether a class is currently locked.",
                "Output order follows input order.",
                "History is isolated by flowUID, node uID and optional matchedID.",
                "IoU reattachment is a spatial heuristic and does not guarantee object identity."
            ]
        }


class LockClassInputs(Inputs):
    """Image metadata and tracked detections for one frame."""

    inputDetections: InputDetections
    inputImage: InputImage

    class Config:
        title = "Frame Inputs"
        json_schema_extra = {
            "shortDescription": "Image metadata and tracked detections for one frame.",
        }


class LockClassConfigs(Configs):
    """Temporal voting and history-transfer settings."""

    minVotes: MinVotes = Field(default_factory=MinVotes)
    voteConfidence: VoteConfidence = Field(default_factory=VoteConfidence)
    leadMargin: LeadMargin = Field(default_factory=LeadMargin)
    switchAfter: SwitchAfter = Field(default_factory=SwitchAfter)
    stateTtl: StateTtl = Field(default_factory=StateTtl)
    reattachWindow: ReattachWindow = Field(default_factory=ReattachWindow)
    reattachIou: ReattachIou = Field(default_factory=ReattachIou)

    class Config:
        title = "Class Lock Settings"
        json_schema_extra = {
            "shortDescription": "Temporal voting and history-transfer settings.",
        }


class LockClassOutputs(Outputs):
    """Stabilized tracked detections for the current frame."""

    outputDetections: OutputDetections

    class Config:
        title = "Frame Outputs"
        json_schema_extra = {
            "shortDescription": "Stabilized tracked detections for the current frame.",
        }


class LockClassRequest(Request):
    """Inputs and configuration for the LockClass executor."""

    inputs: Optional[LockClassInputs] = None
    configs: LockClassConfigs = Field(default_factory=LockClassConfigs)

    @model_validator(mode="before")
    @classmethod
    def unwrap_executor_name(cls, value):
        # Suite includes the executor name inside the request during Run Flow.
        if isinstance(value, dict) and value.get("name") == "LockClass":
            return {key: item for key, item in value.items() if key != "name"}
        return value

    class Config:
        title = "Lock Class Request"
        extra = "forbid"
        json_schema_extra = {
            "target": "configs",
            "shortDescription": "Inputs and configuration for the LockClass executor.",
        }


class LockClassResponse(Response):
    """Outputs produced by the LockClass executor."""

    outputs: LockClassOutputs

    class Config:
        title = "Lock Class Response"
        json_schema_extra = {
            "shortDescription": "Outputs produced by the LockClass executor.",
        }


class LockClassExecutor(Config):
    """Stabilize tracked object classes across consecutive video frames."""

    name: Literal["LockClass"] = "LockClass"
    value: Union[LockClassRequest, LockClassResponse]
    type: Literal["object"] = "object"
    field: Literal["option"] = "option"


    class Config:
        title = "Lock Class"
        json_schema_extra = {
            "target": {
                "value": 0
            },
            "shortDescription": "Stabilize tracked object classes across consecutive video frames."
        }


class ConfigExecutor(Config):
    """Select the package executor."""

    name: Literal["ConfigExecutor"] = "ConfigExecutor"
    value: LockClassExecutor
    type: Literal["executor"] = "executor"
    field: Literal["dependentDropdownlist"] = "dependentDropdownlist"


    class Config:
        title = "Task"
        json_schema_extra = {
            "target": "value",
            "shortDescription": "Select the package executor."
        }


class PackageConfigs(Configs):
    """Executor configuration for TrackClassLock."""

    executor: ConfigExecutor

    class Config:
        title = "Package Settings"
        json_schema_extra = {
            "shortDescription": "Executor configuration for TrackClassLock.",
        }


class PackageModel(Package):
    """NovaVision component for stabilizing tracked object classes."""

    configs: PackageConfigs
    type: Literal["component"] = "component"
    name: Literal["TrackClassLock"] = "TrackClassLock"

    class Config:
        title = "Track Class Lock"
        json_schema_extra = {
            "shortDescription": "NovaVision component for stabilizing tracked object classes.",
        }
