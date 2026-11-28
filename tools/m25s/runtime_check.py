"""M25-S check: the benchmark's own runtime resolution for the openradioss backend (Runtime.files / fingerprint / bind),
as the scorer does before a solve. Read-only. usage: PYTHONPATH=ManiPhysicsBench/src envs/fem/bin/python tools/m25s/runtime_check.py"""
import json
from pathlib import Path
from maniphysics.assessment.runtime import Runtime
cfg = json.loads(Path('/ssd_4TB/devashri/mpb/ManiPhysicsBench/runtime/fem.json').read_text())
rt = Runtime(**{k: (tuple(v) if isinstance(v, list) else v) for k, v in cfg.items()})
files = rt.files('openradioss'); print('files:', {k: str(v) for k, v in files.items()})
fp = rt.fingerprint('openradioss'); print('fingerprint keys:', sorted(fp))
rt.bind('openradioss')
from maniphysics.assessment.core import radioss
print('bound ROOT', radioss.ROOT, 'EXEC', radioss.EXEC); print('OK')
