# Source before any mpb work: keeps every cache off the full /home disk.
export MPB=/ssd_4TB/devashri/mpb
export CONDA_PKGS_DIRS=$MPB/cache/conda_pkgs
export PIP_CACHE_DIR=$MPB/cache/pip
export UV_CACHE_DIR=$MPB/cache/uv
export UV_PYTHON_INSTALL_DIR=$MPB/cache/uv_python
export XDG_CACHE_HOME=$MPB/cache/xdg
export HF_HOME=$MPB/cache/hf
export OPENPI_DATA_HOME=$MPB/external/openpi_data
export MPB_EXTERNAL_ROOT=$MPB/external
export TMPDIR=$MPB/cache/tmp
export PATH=$MPB/tools/uv/bin:$PATH
export SSL_CERT_FILE=/etc/pki/tls/certs/ca-bundle.crt
export LIBERO_CONFIG_PATH=/ssd_4TB/devashri/mpb/cache/libero_cfg
# DECISIONS 48 C (2026-11-04): compiler/JIT caches off /home
export TRITON_CACHE_DIR=$MPB/cache/triton
export TORCHINDUCTOR_CACHE_DIR=$MPB/cache/torchinductor
export WARP_CACHE_PATH=$MPB/cache/warp
export CUDA_CACHE_PATH=$MPB/cache/nv_compute
export PYTORCH_KERNEL_CACHE_PATH=$MPB/cache/torch_kernels
