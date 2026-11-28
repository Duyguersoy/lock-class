"""Build the TrackClassLock response using the SDK package helper."""

from sdks.novavision.src.helper.package import PackageHelper

from ..models.PackageModel import (
    PackageModel,
    PackageConfigs,
    ConfigExecutor,
    LockClassExecutor,
    LockClassResponse,
    LockClassOutputs,
    OutputDetections,
)


def build_response(context):
    """Return a package model; the SDK handles transport."""
    outputs = LockClassOutputs(
        outputDetections=OutputDetections(value=context.output_detections)
    )
    response = LockClassResponse(outputs=outputs)
    executor = LockClassExecutor(value=response)
    configs = PackageConfigs(
        executor=ConfigExecutor(value=executor)
    )
    return PackageHelper(
        packageModel=PackageModel,
        packageConfigs=configs,
    ).build_model(context)
