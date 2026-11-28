# M25-S: the environment the benchmark sets for this backend (maniphysics/assessment/core/radioss.py:16-17), for checks only.
R=/ssd_4TB/devashri/mpb/ManiPhysicsBench/runtime/OpenRadioss
export OPENRADIOSS_PATH=$R RAD_CFG_PATH=$R/hm_cfg_files RAD_H3D_PATH=$R/extlib/h3d/lib/linux64 OMP_STACKSIZE=400m
export LD_LIBRARY_PATH=$R/extlib/hm_reader/linux64:$R/extlib/h3d/lib/linux64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}
