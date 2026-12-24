# BAM actuator models on ROCm

BAM (Better Actuator Models) describes motor control and friction. It is an
actuator library used with a physics simulator. This recipe checks BAM separately
from a robot policy and from Microduck training. It is not a new physics engine.

Status: independent GPU control/torque checks passed on AMD Instinct with the
[reviewed configuration](../../configs/bam-verification.json). The mjlab friction
path and GPU pendulum remain pending. This arithmetic result is separate from
the validated physics engine catalog.

## Sources and terms

[Rhoban/BAM](https://github.com/Rhoban/bam) supplies the actuator equations,
bundled motor parameters and pendulum testbench. This recipe pins the
`xl330m288t-mg-rl` branch used by Microduck. Branches can expose different APIs;
see [sources.json](sources.json) for exact commits. BAM, mjlab, Warp and MuJoCo
Warp retain their Apache-2.0 licenses. No upstream implementation is vendored.

## Version tracks

| Track | Source | Verified scope |
|---|---|---|
| Upstream BAM 1.2.0 | Pinned `main` | Provided actuator suite: 82 passed, including 14 GPU parity cases |
| Microduck dependency BAM 1.0.1 | Pinned `xl330m288t-mg-rl` | XL330 M6 control/torque check on GPU |

The current upstream mjlab extra targets mjlab 1.6.1 and a newer MuJoCo stack.
The full build below targets Microduck's mjlab 1.3.0 dependency instead. The
upstream actuator result does not establish compatibility of its newer physics
integration with the AMD MuJoCo Warp fork.

## Build

Provide Linux, Python 3.12, a ROCm SDK with HIP and a compatible C++ compiler.
Choose a dedicated writable runtime root and the architecture of your GPU.

```bash
export BAM_WORK_ROOT="$RUNTIME_ROOT/bam"
export ROCM_PATH="$ROCM_SDK_ROOT"
export GPU_ARCH=gfx942
export PATH="$ROCM_PATH/bin:$PATH"
export LD_LIBRARY_PATH="$ROCM_PATH/lib:$ROCM_PATH/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
python3 recipes/bam/setup/fetch.py --root "$BAM_WORK_ROOT"
bash recipes/bam/setup/build.sh
```

The default wheel is AMD Torch 2.9.1+rocm7.2.1.lw.gitff65f5bc for Linux x86-64
and Python 3.12. Use a matching ROCm 7.2.1 SDK. This preserves Microduck's Torch
package version. Override `TORCH_WHEEL_URL` and `TORCH_FIND_LINKS` only when
validating a different runtime. The build uses package copy mode for shared
filesystems; the source and environment remain separate.
Warp 1.13.0+amd0 and MuJoCo Warp 3.8.1+amd0 come from AMD's public HIP ports.
This backend selection differs from Microduck's upstream Warp 1.12.0 pin.
The solver, motor models and friction equations stay in their upstream sources.

## Independent validation

Use the bundled XL330 M6 model and BAM's supplied pendulum implementation.
A numerical input sweep compares the NumPy reference with the Torch GPU
actuator control law and torque for both XL330 M6 variants. The `math` stage
also checks the mjlab friction-budget implementation. A bounded pendulum
rollout then checks finite state, motor response and same-scene CPU reference differences. CPU results are
sanity checks, labeled CPU_ONLY; they do not establish GPU execution.

```bash
"$BAM_WORK_ROOT/env/bin/python" recipes/bam/validation/check.py --device cuda:0 --stage actuator
"$BAM_WORK_ROOT/env/bin/python" recipes/bam/validation/check.py --device cuda:0 --stage math
"$BAM_WORK_ROOT/env/bin/python" recipes/bam/validation/check.py --device cuda:0 --stage pendulum
```

The `actuator` stage imports BAM's core model and actuator code; it does not
import mjlab or MuJoCo Warp. It can run with BAM, NumPy, colorama and a
HIP-enabled Torch environment while the full physics stack is being built.

For that independent check, first fetch the pinned sources as above, then set
`BAM_PYTHON` to an isolated Python 3.12 interpreter with ROCm Torch installed:

```bash
"$BAM_PYTHON" -m pip install -e "$BAM_WORK_ROOT/sources/bam"
"$BAM_PYTHON" recipes/bam/validation/check.py --stage actuator --device cuda:0
```

The check requires a HIP-enabled Torch runtime and a visible AMD device. Raw
logs, environment freezes and source snapshots belong in runtime storage.
A rollout that fails to reach GPU stepping remains pending. Hardware motor
identification and robot task success require separate evidence.

## Upstream actuator suite on GPU

The [test patch](validation/torch-devices.patch) adds CPU/GPU selection to BAM's
existing Torch/NumPy parity test. GPU cases skip when a Torch GPU backend is
unavailable. Results are copied to CPU only for NumPy assertions. The actuator
implementation and the supplied input fixtures are unchanged.

Fetch the pinned sources first. Use an isolated Python 3.12 environment with
ROCm Torch, NumPy, colorama and pytest. `PYTHONPATH` selects the upstream checkout
for this command without replacing the Microduck compatibility package:

```bash
export BAM_UPSTREAM_SOURCE="$BAM_WORK_ROOT/sources/bam_upstream"
export BAM_TEST_PATCH="$PWD/recipes/bam/validation/torch-devices.patch"
git -C "$BAM_UPSTREAM_SOURCE" apply --check "$BAM_TEST_PATCH"
git -C "$BAM_UPSTREAM_SOURCE" apply "$BAM_TEST_PATCH"
PYTHONPATH="$BAM_UPSTREAM_SOURCE" "$BAM_PYTHON" -c 'import torch; assert torch.version.hip and torch.cuda.is_available()'
PYTHONPATH="$BAM_UPSTREAM_SOURCE" "$BAM_PYTHON" -m pytest "$BAM_UPSTREAM_SOURCE/tests/test_actuators.py" -q
```

This suite passed on AMD Instinct with ROCm 7.2.1 and Torch 2.9.1. It includes
14 CPU and 14 GPU Torch-parity cases among the 82 checks. The patch contains
upstream test context under the [original Apache-2.0 license](validation/BAM-LICENSE.txt).

The test change is submitted as [Rhoban/BAM PR #37](https://github.com/Rhoban/bam/pull/37).
