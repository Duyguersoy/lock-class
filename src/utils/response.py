"""Build the output model consumed by the NovaVision SDK."""

from sdks.novavision.src.helper.package import PackageHelper

from ..models.PackageModel import (
    ConfigExecutor, LockClassExecutor, LockClassOutputs, LockClassResponse,
    OutputDetections, PackageConfigs, PackageModel,
)


def build_response(context, detections=None):
    if detections is None:
        detections = context.output_detections
    outputs = LockClassOutputs(outputDetections=OutputDetections(value=detections))
    option = LockClassExecutor(value=LockClassResponse(outputs=outputs))
    configs = PackageConfigs(executor=ConfigExecutor(value=option))
    return PackageHelper(packageModel=PackageModel, packageConfigs=configs).build_model(context)
