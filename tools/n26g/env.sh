# N26-G environment: tools/n26f/jobenv.sh copied, with EVERY cache variable on /hdd_10tb (the shell profile's
# HF_HOME / HF_HUB_CACHE / TRANSFORMERS_CACHE point at /ssd_4TB: overridden here). OPENPI_DATA_HOME stays where it is
# (read only; checked before/after the CPU checks that nothing new is written there).
source /ssd_4TB/devashri/mpb/env.sh
H=/hdd_10tb/devashri/mpb_n26g/cache
export HF_HOME=$H/hf HF_HUB_CACHE=$H/hf/hub TRANSFORMERS_CACHE=$H/hf/transformers XDG_CACHE_HOME=$H/xdg TMPDIR=$H/tmp
export CUDA_CACHE_PATH=$H/cuda TRITON_CACHE_DIR=$H/triton TORCHINDUCTOR_CACHE_DIR=$H/torchinductor WARP_CACHE_PATH=$H/warp
export PYTORCH_KERNEL_CACHE_PATH=$H/torch_kernels PIP_CACHE_DIR=$H/pip UV_CACHE_DIR=$H/uv CONDA_PKGS_DIRS=$H/conda_pkgs
export MPB_RUNTIME_ROOT=/hdd_10tb/devashri/mpb_n26g/runtime
unset HF_TOKEN HF_TOKEN_PATH
export HF_HUB_OFFLINE=1
