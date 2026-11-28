"""LM-1 APPROVED download: Qwen/Qwen2.5-VL-7B-Instruct into HF_HOME (/hdd_10tb/devashri/lm1_cache/hf), anonymous
(HF_TOKEN / HF_TOKEN_PATH unset, token=False). Stops first if /hdd_10tb has < 60 GB free. Logs files and sizes."""
import json, os, shutil, sys, time
assert not os.environ.get('HF_TOKEN') and not os.environ.get('HF_TOKEN_PATH') and os.environ['HF_HOME'].startswith('/hdd_10tb/devashri/')
free = shutil.disk_usage('/hdd_10tb').free / 1e9
print('hdd free GB', round(free, 1))
if free < 60:
    print('STOP: /hdd_10tb < 60 GB free'); sys.exit(2)
from huggingface_hub import snapshot_download
t0 = time.time()
p = snapshot_download('Qwen/Qwen2.5-VL-7B-Instruct', token=False)
files = sorted((f, os.path.getsize(os.path.join(p, f))) for f in os.listdir(p))
out = dict(path=p, seconds=round(time.time() - t0), files=files, total_GB=round(sum(s for _, s in files) / 1e9, 3), hdd_free_after_GB=round(shutil.disk_usage('/hdd_10tb').free / 1e9, 1))
open('/ssd_4TB/devashri/mpb/results/lm1/download.json', 'w').write(json.dumps(out, indent=1)); print(json.dumps(out)[:1500])
