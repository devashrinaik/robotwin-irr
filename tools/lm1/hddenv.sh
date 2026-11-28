# LM-1: environment for the lm1 venv. Every cache / temp folder on /hdd_10tb/devashri (nothing under /home, nothing new on /ssd_4TB).
H=/hdd_10tb/devashri/lm1_cache
export PIP_CACHE_DIR=$H/pip TMPDIR=$H/tmp HF_HOME=$H/hf XDG_CACHE_HOME=$H/xdg XDG_CONFIG_HOME=$H/xdgconfig XDG_DATA_HOME=$H/xdgdata
export TRITON_CACHE_DIR=$H/triton CUDA_CACHE_PATH=$H/cuda TORCH_HOME=$H/torch PYTHONUSERBASE=$H/pyuser
export PIP_CONFIG_FILE=/dev/null PIP_NO_INPUT=1 PIP_DISABLE_PIP_VERSION_CHECK=1 PYTHONNOUSERSITE=1 MPLCONFIGDIR=$H/mpl
unset HF_TOKEN HF_TOKEN_PATH
export HF_HUB_CACHE=$H/hf/hub TRANSFORMERS_CACHE=$H/hf/hub HF_HUB_OFFLINE=1   # FIX 19:36: the shell profile exports ssd paths for these
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 TOKENIZERS_PARALLELISM=false
mkdir -p $PIP_CACHE_DIR $TMPDIR $HF_HOME $XDG_CACHE_HOME $XDG_CONFIG_HOME $XDG_DATA_HOME $TRITON_CACHE_DIR $CUDA_CACHE_PATH $TORCH_HOME $PYTHONUSERBASE $MPLCONFIGDIR
