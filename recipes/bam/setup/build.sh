#!/usr/bin/env bash
set -euo pipefail
: "${BAM_WORK_ROOT:?Set a dedicated runtime directory}"
: "${ROCM_PATH:?Set the ROCm SDK root}"
: "${GPU_ARCH:?Set the target HIP architecture}"
: "${TORCH_INDEX_URL:?Set the matching PyTorch ROCm wheel index}"
PYTHON=${PYTHON:-python3}
mkdir -p "$BAM_WORK_ROOT"; cd "$BAM_WORK_ROOT"
"$PYTHON" -m venv env
py="$BAM_WORK_ROOT/env/bin/python"
"$py" -m pip install uv
uv="$BAM_WORK_ROOT/env/bin/uv"
export UV_CACHE_DIR="$BAM_WORK_ROOT/cache/uv"
"$uv" pip install --python "$py" torch==2.9.1 --index-url "$TORCH_INDEX_URL"
cd sources/warp
"$uv" pip install --python "$py" setuptools wheel packaging ninja cmake
"$py" build_lib.py --hip-arch="$GPU_ARCH" --jobs=8 --no-use-libmathdx
"$uv" pip install --python "$py" -e .
cd "$BAM_WORK_ROOT"
printf '%s\n' 'warp-lang==1.13.0+amd0' 'mujoco==3.10.0' > overrides.txt
"$uv" pip install --python "$py" --overrides overrides.txt -e sources/mujoco_warp -e sources/bam -e sources/mjlab pytest onnx onnxscript
"$uv" pip freeze --python "$py" > installed.txt
"$py" -c 'import torch,warp,mujoco,mujoco_warp,bam.mjlab; print(torch.__version__,torch.version.hip,warp.__version__,mujoco.__version__)'
