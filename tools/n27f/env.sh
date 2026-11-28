# N27-F environment = tools/n27a/env.sh copied; caches under /hdd_10tb/devashri/mpb_n27f/cache
source /ssd_4TB/devashri/mpb/env.sh
H=/hdd_10tb/devashri/mpb_n27f/cache
export HF_HOME=$H/hf HF_HUB_CACHE=$H/hf/hub TRANSFORMERS_CACHE=$H/hf/transformers XDG_CACHE_HOME=$H/xdg TMPDIR=$H/tmp
export CUDA_CACHE_PATH=$H/cuda TRITON_CACHE_DIR=$H/triton TORCHINDUCTOR_CACHE_DIR=$H/torchinductor WARP_CACHE_PATH=$H/warp
export PYTORCH_KERNEL_CACHE_PATH=$H/torch_kernels PIP_CACHE_DIR=$H/pip UV_CACHE_DIR=$H/uv CONDA_PKGS_DIRS=$H/conda_pkgs
export UV_PYTHON_INSTALL_DIR=$H/uv_python LIBERO_CONFIG_PATH=/ssd_4TB/devashri/mpb/cache/libero_cfg
export MPB_RUNTIME_ROOT=/hdd_10tb/devashri/mpb_n27f/runtime
unset HF_TOKEN HF_TOKEN_PATH
export HF_HUB_OFFLINE=1
