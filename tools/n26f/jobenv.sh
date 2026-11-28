# N26-F: the rollout job environment of results/census_mpb/pi05/run/Egg/launch.json (CPU use; no GPU unless set)
source /ssd_4TB/devashri/mpb/env.sh
unset HF_TOKEN HF_TOKEN_PATH
export HF_HUB_OFFLINE=1 MANIPHYS_CONTINUOUS_GRIPPER=1 MANIPHYS_DISTRACTORS=0 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=2
export TOKENIZERS_PARALLELISM=false PYTHONDONTWRITEBYTECODE=1 MPB_EXTERNAL_ROOT=/ssd_4TB/devashri/mpb/external
export MUJOCO_GL=egl PYOPENGL_PLATFORM=egl VK_ICD_FILENAMES=/etc/vulkan/icd.d/nvidia_icd.json
export PYTHONPATH=/ssd_4TB/devashri/mpb/ManiPhysicsBench/src:/ssd_4TB/devashri/mpb/external/repos/LIBERO:/ssd_4TB/devashri/mpb/external/repos/openpi/packages/openpi-client/src:/ssd_4TB/devashri/mpb/external/repos/_openpi_client_deps
