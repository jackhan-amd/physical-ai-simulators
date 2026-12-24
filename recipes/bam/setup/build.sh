#!/usr/bin/env bash
set -euo pipefail
: "${BAM_WORK_ROOT:?Set a dedicated runtime directory}"
: "${ROCM_PATH:?Set the ROCm SDK root}"
: "${GPU_ARCH:?Set the target HIP architecture}"
TORCH_WHEEL_URL=${TORCH_WHEEL_URL:-https://repo.radeon.com/rocm/manylinux/rocm-rel-7.2.1/torch-2.9.1%2Brocm7.2.1.lw.gitff65f5bc-cp312-cp312-linux_x86_64.whl}
TORCH_FIND_LINKS=${TORCH_FIND_LINKS:-https://repo.radeon.com/rocm/manylinux/rocm-rel-7.2.1/}
export UV_LINK_MODE=${UV_LINK_MODE:-copy} UV_CONCURRENT_INSTALLS=${UV_CONCURRENT_INSTALLS:-1}
PYTHON=${PYTHON:-python3}
recipe_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
"$PYTHON" "$recipe_dir/setup/apply_compat.py" --root "$BAM_WORK_ROOT"
CXX_RUNTIME_LIB_DIR=${CXX_RUNTIME_LIB_DIR:-$(dirname "$(g++ -print-file-name=libstdc++.so)")}
ATOMIC_RUNTIME_LIB_DIR=${ATOMIC_RUNTIME_LIB_DIR:-$(dirname "$(g++ -print-file-name=libatomic.so.1)")}
export HIPCC_LINK_FLAGS_APPEND="-L$CXX_RUNTIME_LIB_DIR -Wl,-rpath,$CXX_RUNTIME_LIB_DIR ${HIPCC_LINK_FLAGS_APPEND:-}"
export LD_LIBRARY_PATH="$CXX_RUNTIME_LIB_DIR:$ATOMIC_RUNTIME_LIB_DIR:$ROCM_PATH/lib:$ROCM_PATH/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
mkdir -p "$BAM_WORK_ROOT"; cd "$BAM_WORK_ROOT"
"$PYTHON" -m venv env
py="$BAM_WORK_ROOT/env/bin/python"
"$py" -m pip install uv==0.14.0
uv="$BAM_WORK_ROOT/env/bin/uv"
export UV_CACHE_DIR="$BAM_WORK_ROOT/cache/uv"
"$py" -m pip install --no-cache-dir "$TORCH_WHEEL_URL" --find-links "$TORCH_FIND_LINKS"
cd sources/warp
"$uv" pip install --python "$py" setuptools wheel packaging ninja cmake numpy==2.2.6
"$py" build_lib.py --hip-arch="$GPU_ARCH" --jobs=8 --no-use-libmathdx
"$uv" pip install --python "$py" -e .
cd "$BAM_WORK_ROOT"
printf '%s\n' 'warp-lang==1.13.0+amd0' 'mujoco==3.10.0' > overrides.txt
"$uv" pip install --python "$py" --no-sources --overrides overrides.txt -e sources/warp -e sources/mujoco_warp -e sources/bam -e sources/mjlab pytest onnx onnxscript
"$uv" pip freeze --python "$py" > installed.txt
"$py" -c 'import torch,warp,mujoco,mujoco_warp,bam.mjlab; print(torch.__version__,torch.version.hip,warp.__version__,mujoco.__version__)'
