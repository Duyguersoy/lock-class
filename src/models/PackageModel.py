from typing import List, Literal, Optional, Union

from pydantic import ConfigDict, Field
from sdks.novavision.src.base.model import (
    Package, Config, Configs, Input, Inputs,
    Output, Outputs, Request, Response,
    Detection, Image,
)

class MinVotes(Config):
    name: Literal["minVotes"] = "minVotes"
    value: int = Field(10, ge=1)
    type: Literal["number"] = "number"
    field: Literal["textInput"] = "textInput"
    model_config = ConfigDict(title="Minimum Votes")

class VoteConfidence(Config):
    name: Literal["voteConfidence"] = "voteConfidence"
    value: float = Field(0.6, ge=0, le=1)
    type: Literal["number"] = "number"
    field: Literal["textInput"] = "textInput"
    model_config = ConfigDict(title="Vote Confidence")

class LeadMargin(Config):
    name: Literal["leadMargin"] = "leadMargin"
    value: int = Field(3, ge=1)
    type: Literal["number"] = "number"
    field: Literal["textInput"] = "textInput"
    model_config = ConfigDict(title="Lead Margin")

class SwitchAfter(Config):
    name: Literal["switchAfter"] = "switchAfter"
    value: int = Field(15, ge=1)
    type: Literal["number"] = "number"
    field: Literal["textInput"] = "textInput"
    model_config = ConfigDict(title="Switch After")

class StateTtl(Config):
    name: Literal["stateTtl"] = "stateTtl"
    value: int = Field(300, ge=1)
    type: Literal["number"] = "number"
    field: Literal["textInput"] = "textInput"
    model_config = ConfigDict(title="State TTL")

class ReattachWindow(Config):
    name: Literal["reattachWindow"] = "reattachWindow"
    value: int = Field(30, ge=0)
    type: Literal["number"] = "number"
    field: Literal["textInput"] = "textInput"
    model_config = ConfigDict(title="Reattach Window")

class ReattachIou(Config):
    name: Literal["reattachIou"] = "reattachIou"
    value: float = Field(0.3, ge=0, le=1)
    type: Literal["number"] = "number"
    field: Literal["textInput"] = "textInput"
    model_config = ConfigDict(title="Reattach IoU")


class LockClassConfigs(Configs):
    minVotes: MinVotes = Field(default_factory=MinVotes)
    voteConfidence: VoteConfidence = Field(default_factory=VoteConfidence)
    leadMargin: LeadMargin = Field(default_factory=LeadMargin)
    switchAfter: SwitchAfter = Field(default_factory=SwitchAfter)
    stateTtl: StateTtl = Field(default_factory=StateTtl)
    reattachWindow: ReattachWindow = Field(default_factory=ReattachWindow)
    reattachIou: ReattachIou = Field(default_factory=ReattachIou)


class TrackedDetection(Detection):
    trackerID: int
    imgUID: Optional[str] = None
    classLocked: bool = False


class InputDetections(Input):
    name: Literal["inputDetections"] = "inputDetections"
    value: List[TrackedDetection]
    type: Literal["list"] = "list"
    model_config = ConfigDict(title="Tracked Detections")


class InputImage(Input):
    name: Literal["inputImage"] = "inputImage"
    value: Image
    type: Literal["object"] = "object"
    model_config = ConfigDict(title="Image")


class OutputDetections(Output):
    name: Literal["outputDetections"] = "outputDetections"
    value: List[TrackedDetection]
    type: Literal["list"] = "list"
    model_config = ConfigDict(title="Detections")


class LockClassInputs(Inputs):
    inputDetections: InputDetections
    inputImage: InputImage


class LockClassOutputs(Outputs):
    outputDetections: OutputDetections


class LockClassRequest(Request):
    inputs: Optional[LockClassInputs] = None
    configs: LockClassConfigs = Field(default_factory=LockClassConfigs)

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"target": "configs"},
    )


class LockClassResponse(Response):
    outputs: LockClassOutputs


class LockClassExecutor(Config):
    name: Literal["LockClass"] = "LockClass"
    value: Union[LockClassRequest, LockClassResponse]
    type: Literal["object"] = "object"
    field: Literal["option"] = "option"

    model_config = ConfigDict(
        title="Lock Class",
        json_schema_extra={"target": {"value": 0}},
    )


class ConfigExecutor(Config):
    name: Literal["ConfigExecutor"] = "ConfigExecutor"
    value: LockClassExecutor
    type: Literal["executor"] = "executor"
    field: Literal["dependentDropdownlist"] = "dependentDropdownlist"

    model_config = ConfigDict(
        title="Task",
        json_schema_extra={"target": "value"},
    )


class PackageConfigs(Configs):
    executor: ConfigExecutor


class PackageModel(Package):
    configs: PackageConfigs
    type: Literal["component"] = "component"
    name: Literal["TrackClassLock"] = "TrackClassLock"