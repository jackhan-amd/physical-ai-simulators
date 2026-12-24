# BAM actuator models on ROCm

BAM (Better Actuator Models) describes motor control and friction. It is an
actuator library used with a physics simulator. This recipe checks BAM separately
from a robot policy and from Microduck training. It is not a new physics engine.

Status: source audit complete; standalone GPU execution pending. No BAM result is
included in the validated engine catalog yet.

## Sources and terms

[Rhoban/BAM](https://github.com/Rhoban/bam) supplies the actuator equations,
bundled motor parameters and pendulum testbench. This recipe pins the
`xl330m288t-mg-rl` branch used by Microduck. Branches can expose different APIs;
see [sources.json](sources.json) for exact commits. BAM, mjlab, Warp and MuJoCo
Warp retain their Apache-2.0 licenses. No upstream implementation is vendored.

## Build

Provide Linux, Python 3.12, a ROCm SDK with HIP and a compatible C++ compiler.
Choose a dedicated writable runtime root and the architecture of your GPU.

```bash
export BAM_WORK_ROOT="$RUNTIME_ROOT/bam"
export ROCM_PATH="$ROCM_SDK_ROOT"
export GPU_ARCH=gfx942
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
actuator control law, torque and friction budget for both XL330 M6 variants. A bounded pendulum rollout then checks finite
state, motor response and same-scene CPU reference differences. CPU results are
sanity checks, labeled CPU_ONLY; they do not establish GPU execution.

```bash
"$BAM_WORK_ROOT/env/bin/python" recipes/bam/validation/check.py --device cuda:0 --stage math
"$BAM_WORK_ROOT/env/bin/python" recipes/bam/validation/check.py --device cuda:0 --stage pendulum
```

The check requires a HIP-enabled Torch runtime and a visible AMD device. Raw
logs, environment freezes and source snapshots belong in runtime storage.
A rollout that fails to reach GPU stepping remains pending. Hardware motor
identification and robot task success require separate evidence.
