# TrackClassLock architecture review

Reviewed baseline: Duyguersoy/lock-class, develop at 3a8037f. Reference:
NovaVision Suite Mimari Başucu Rehberi, 2026-11-28, sections 4–6 and 10.
The scope covers all tracked source, tests, schema, packaging and project
documentation. The PHP module rules apply to a different project type.

| Rule | Evidence and disposition |
| --- | --- |
| P-01, P-02 | One component model named TrackClassLock. LockClass.py recognizes the deployed components/TrackClassLock layout. Catalog-wide name uniqueness requires Suite access. |
| P-03, P-04 | LockClassExecutor is an option with request and response branches. ConfigExecutor points to the single option and targets value. The installed executor class and script are named LockClass. |
| P-05 | Reordered PackageModel.py so all port and setting definitions precede their containers. |
| P-06, P-07 | The three ports and seven settings keep distinct literal names. Numeric fields reject boolean IDs, thresholds and confidence values, with numeric form text still accepted. |
| P-08, P-09 | Scalar settings use number/textInput and the executor uses object/option. The guide's P-08 list omits the selector-specific executor type. The model specification section 2 explicitly uses executor/dependentDropdownlist for ConfigExecutor. A single-member Python Union resolves to its member. |
| P-10, P-11 | Explicit titles and descriptions on the package-owned schema classes. Inputs are optional in the editable request and validated before frame processing. The required output field and its literal name are both outputDetections. |
| P-12, P-13, P-14 | No custom widget. Named ports, executor and defaults preserved. OutputDetections.Config documents the detection fields and output semantics. |
| P-15, P-16 | Bootstrap initializes the registry and lock. Each accepted frame commits state under flowUID, uID and optional matchedID. A malformed replacement frame or output validation failure preserves prior history. |
| P-17, P-19 | Processing uses image metadata and detections only. The component neither reads pixels nor emits image bytes. It has no per-frame logging. The schema exporter is an offline CLI. |
| P-18, S-13 | ClassLock bounds streams, retained IDs, classes and label length. Node histories expire on a subsequent successful frame. Reattachment previously stored every overlapping pair. The new search retains endpoint sets and a preference path. History stores only four box coordinates. No worker pool. |
| P-20, P-21 | Invalid frames and video_end flags raise errors. An empty detection list is a valid frame with zero objects. Voting, metadata and node transactions live in SDK-independent utils. |
| P-22, P-23 | Develop-only workflow is the owner's explicit exception to the guide's branch/PR workflow. The published baseline commit uses Conventional Commits. No version bump. |
| P-24 | Partial. Local pre-commit and Actions run the core regression suite. The official nv-spec-check, nv-lint/ruff and nv-commit-msg configuration and a passing official CI run could not be verified. |
| P-25, P-26 | English README contains the seven required sections. setup.py declares Pydantic. The target image supplies the SDK. Added the missing CHANGELOG.md from section 5.1. |
| S-01 to S-05 | The Suite screenshot maps LockClass to PyTorch. The baseline was exercised in this image. All 42 tests passed in the selected PyTorch container. No image installation, new dependency service or new image is introduced. |
| S-06 to S-12, S-14 | No runtime filesystem writes, model weights, external network clients, credentials, ports or hardware assumptions. Startup resolves paths relative to the executor in its own process. The offline schema export writes to the checkout. |
| S-15 | The catalog specifies the personal GitHub repository and develop. The organization ownership and repository prefix convention in section 5.1 remain open. A code rewrite cannot transfer repository ownership. |
| S-16 to S-18 | Release authorization is external. After publication, refresh the registered schema and deploy the intended revision. Neither an updated Suite schema nor a successful device deployment has been verified for this revision. |

## Verification

29 SDK-independent tests and four model/schema tests passed locally using
the supplied SDK model.py and Pydantic 2.13.4. Package identity, request and
response selection and the regenerated data.json were checked. Across 4,000
deterministically generated frames, output detections matched the baseline
engine exactly. A wheel was built and its contents inspected.

The developer subsequently ran full unittest discovery in the target PyTorch
container with PYTHONPATH=/opt/project. All 42 tests passed in 0.043 seconds,
including the nine executor/SDK tests and the exported-schema comparison.
Live deployment remains unverified.

## Deployment evidence

Deployment 14632 reports a flow-processing pop error. Removing the node made
the comparison flow deploy. Re-adding it reproduced the error. The supplied
device app.json contains no TrackClassLock repo entry and the UI provides no
traceback. The emitting file, the failing data field and whether this revised
package deploys remain unverified.
