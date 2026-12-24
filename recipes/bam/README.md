# BAM actuator models on ROCm

BAM (Better Actuator Models) describes motor control and friction. It is an
actuator library used with a physics simulator. This recipe checks BAM separately
from a robot policy and from Microduck training. It is not a new physics engine.

Status: independent GPU control/torque checks passed on AMD Instinct with the
[reviewed configuration](../../configs/bam-verification.json). With the declared
compatibility patches, the M6 friction comparison and
provided GPU pendulum also passed their bounded checks. BAM remains an actuator
component, separate from the physics engine catalog.

## Sources and terms

[Rhoban/BAM](https://github.com/Rhoban/bam) supplies the actuator equations,
bundled motor parameters and pendulum testbench. This recipe pins the
`xl330m288t-mg-rl` branch used by Microduck. Branches can expose different APIs;
see [sources.json](sources.json) for exact commits. BAM, mjlab, Warp and MuJoCo
Warp retain their Apache-2.0 licenses. Only declared compatibility diffs are included; runtime implementations remain
in their external source checkouts.

## Version tracks

| Track | Source | Verified scope |
|---|---|---|
| Upstream BAM 1.2.0 | Pinned `main` | Provided actuator suite: 82 passed, including 14 GPU parity cases |
| Microduck dependency BAM 1.0.1 | Pinned `xl330m288t-mg-rl` | Bounded control, friction and GPU pendulum checks with declared patches |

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
export CXX_RUNTIME_LIB_DIR="$(dirname "$(g++ -print-file-name=libstdc++.so)")"
export ATOMIC_RUNTIME_LIB_DIR="$(dirname "$(g++ -print-file-name=libatomic.so.1)")"
export LD_LIBRARY_PATH="$CXX_RUNTIME_LIB_DIR:$ATOMIC_RUNTIME_LIB_DIR:$ROCM_PATH/lib:$ROCM_PATH/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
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

## Pinned compatibility changes

The [patch manifest](compatibility.json) records the changes required by the
Microduck dependency stack. `setup/build.sh` applies them before installation:

- The legacy BAM M6 GPU friction budget now uses the same opposing-torque and
  equality conditions as its NumPy reference. These conditions are already
  present in current upstream BAM.
- mjlab uses Warp's public driver-version API. Persistent AMD solver workspace
  is allocated outside graph capture so it survives model-field recapture.
- MuJoCo Warp recognizes an outer capture and records the original step body
  into it. This prevents nested adaptive step graphs and host synchronization
  during capture. Solver iterations and convergence masks are retained.

Set `WP_HIP_GRAPH_ENABLE=1` for the supplied AMD graph-compatible stream path.
The build selects the C++ runtime from the active `g++` installation. This
avoids linking newer compiler objects against an older system libstdc++.
`uv --no-sources` keeps the explicitly selected AMD ports from being replaced
by upstream CUDA-oriented source declarations.

```bash
export WP_HIP_GRAPH_ENABLE=1
python3 recipes/bam/setup/apply_compat.py --root "$BAM_WORK_ROOT"
```

Fetch pristine pinned sources before the first patch application. The patch
helper accepts an already applied declared patch and never resets a checkout.
These changes are specific to the pinned integration. The separate BAM 1.2.0
actuator-suite result uses the upstream implementation unchanged.

## Reviewed bounded results

Both XL330 M6 variants passed the GPU friction-budget comparison with the native
NumPy equations at the original tolerances. The largest absolute difference was
4.47e-8. The legacy branch required the explicit M6 parity patch above.

The supplied pendulum completed two GPU worlds and 64 steps at dt 0.005 s with
finite state, nonzero motor response and agreement between replicated worlds.
Its maximum position difference from the native CPU MuJoCo sanity reference was
4.07e-5 rad. A ROCm kernel trace confirmed GPU dispatch. The reviewed mass,
geometry, firmware gain, voltage and command are in the
[verification record](../../configs/bam-verification.json).

These checks do not identify physical motors or validate other trajectories,
long rollouts, robot behavior or performance. The separate Microduck integration
uses the same declared compatibility stack for its native PPO smoke.
