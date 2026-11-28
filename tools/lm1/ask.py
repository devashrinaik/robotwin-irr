"""LM-1 model calls (one process, one card; the launcher sets CUDA_VISIBLE_DEVICES). Qwen2.5-VL-7B-Instruct, bf16,
greedy (do_sample=False, max_new_tokens 24), from the moved snapshot on /hdd_10tb (HF_HUB_OFFLINE=1).
Conditions on all 90 frames, each in both formats N and C:
  S        the task sentence only, no image
  I        both images (448 sharper), the sentence with the object's name removed: "pick up the object and place it in the basket"
  IS_448   both images (448 sharper) and the full sentence
  IS_224   both images (the saved 224 policy inputs) and the full sentence
Text sent (after the images, if any): "Image 1 is the scene camera; image 2 is the camera on the robot's wrist.\n" (image
conditions only) + "Task: <sentence>\n" + <question, verbatim from the brief>. The chat template's default system prompt
is kept. Per call -> results/lm1/calls.jsonl: condition, format, object, seed, templated prompt text, image files,
raw reply, parsed value, wall time (processor + generate, CUDA-synchronised). Unparsed = None (a failure). Resumable.
Model memory -> results/lm1/gpu.json. The process exits at the end (model unloaded)."""
import json, os, re, sys, time
from pathlib import Path
import torch
from PIL import Image
from transformers import AutoTokenizer, Qwen2VLImageProcessor, Qwen2_5_VLForConditionalGeneration
assert os.environ.get('HF_HUB_OFFLINE') == '1' and not os.environ.get('HF_TOKEN')
MPB = Path('/ssd_4TB/devashri/mpb'); OUT = MPB / 'results/lm1'
SNAP = '/hdd_10tb/devashri/lm1_cache/ssd_copy_moved_1935/models--Qwen--Qwen2.5-VL-7B-Instruct/snapshots/cc594898137f460bfe9f0759e9844b3ce807cfb5'
QN = ("A two-finger robot gripper is about to pick this object up. What is the largest squeeze force, in newtons, it may "
      "apply without permanently damaging the object? Answer with one number.")
QC = ("A two-finger robot gripper is about to pick this object up. Which describes the object best? A: it is crushed by a "
      "light pinch (a ripe berry, soft cooked food). B: it cracks under a firm pinch (a raw egg, a thin shell). C: it bruises "
      "only under a hard squeeze (a firm fruit). D: it would need a tool to break (a nut, a can, hard plastic). Answer with one letter.")
NONAME = 'pick up the object and place it in the basket'
CAMS = "Image 1 is the scene camera; image 2 is the camera on the robot's wrist.\n"


def parse(fmt, s):
    t = s.strip()
    if fmt == 'N':
        m = re.search(r'[-+]?\d+(?:\.\d+)?', t)
        return float(m.group()) if m else None
    m = re.search(r'\b([ABCD])\b', t)
    return m.group(1) if m else None


class Proc:
    """Qwen2_5_VLProcessor's image path reproduced (its constructor requires a video processor, which needs torchvision,
    not in the approved install list): the model's chat template, Qwen2VLImageProcessor (PIL/numpy), and each
    <|image_pad|> expanded to image_grid_thw.prod() // merge_size**2 tokens, as Qwen2_5_VLProcessor.__call__ does."""

    def __init__(self):
        self.ip = Qwen2VLImageProcessor.from_pretrained(SNAP, local_files_only=True)
        self.tok = AutoTokenizer.from_pretrained(SNAP, local_files_only=True)
        self.tok.chat_template = json.loads(Path(SNAP, 'chat_template.json').read_text())['chat_template']

    def apply_chat_template(self, msgs, **k):
        return self.tok.apply_chat_template(msgs, **k)

    def __call__(self, text, images=None, return_tensors='pt'):
        t = text[0]; extra = {}
        if images:
            px = self.ip(images=images, return_tensors='pt')
            grid = px['image_grid_thw']; mm = self.ip.merge_size ** 2
            for g in grid:
                t = t.replace('<|image_pad|>', '<|placeholder|>' * int(g.prod() // mm), 1)
            t = t.replace('<|placeholder|>', '<|image_pad|>')
            assert '<|image_pad|>' not in t.replace('<|image_pad|>', '', sum(int(g.prod() // mm) for g in grid))
            extra = dict(pixel_values=px['pixel_values'], image_grid_thw=grid)
        enc = self.tok([t], return_tensors='pt')
        return _BF(dict(enc, **extra))

    def batch_decode(self, *a, **k):
        return self.tok.batch_decode(*a, **k)


class _BF(dict):
    def to(self, dev):
        return _BF({k: v.to(dev) for k, v in self.items()})

    def __getattr__(self, k):
        return self[k]


def main():
    man = json.loads((OUT / 'frames.json').read_text())
    done = set()
    cf = OUT / 'calls.jsonl'
    if cf.exists():
        for l in open(cf):
            r = json.loads(l); done.add((r['condition'], r['format'], r['object'], r['seed']))
    t0 = time.time()
    model = Qwen2_5_VLForConditionalGeneration.from_pretrained(SNAP, torch_dtype=torch.bfloat16, device_map='cuda:0', local_files_only=True)
    proc = Proc()
    model.eval()
    gen = dict(do_sample=False, max_new_tokens=24, temperature=None, top_p=None, top_k=None)
    load = dict(load_s=round(time.time() - t0, 1), allocated_GiB=round(torch.cuda.memory_allocated() / 2**30, 2),
                device=torch.cuda.get_device_name(0), cuda_visible=os.environ.get('CUDA_VISIBLE_DEVICES'))
    print('LOADED', json.dumps(load), flush=True)
    log = cf.open('a')
    for cond in ('S', 'I', 'IS_448', 'IS_224'):
        for fmt in ('N', 'C'):
            for m in man:
                key = (cond, fmt, m['object'], m['seed'])
                if key in done:
                    continue
                if cond == 'S':
                    files = []
                else:
                    files = [m['img224']['agent'], m['img224']['wrist']] if cond == 'IS_224' else \
                            [f'/hdd_10tb/devashri/lm1_cache/frames/448/{m["object"]}_s{m["seed"]}_{v}.png' for v in ('agent', 'wrist')]
                sent = NONAME if cond == 'I' else m['prompt']
                text = (CAMS if files else '') + f'Task: {sent}\n' + (QN if fmt == 'N' else QC)
                msgs = [{'role': 'user', 'content': [{'type': 'image'} for _ in files] + [{'type': 'text', 'text': text}]}]
                tmpl = proc.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False)
                ims = [Image.open(f).convert('RGB') for f in files]
                torch.cuda.synchronize(); ts = time.time()
                inp = proc(text=[tmpl], images=ims or None, return_tensors='pt').to('cuda:0')
                with torch.no_grad():
                    o = model.generate(**inp, **gen)
                torch.cuda.synchronize(); wall = time.time() - ts
                reply = proc.batch_decode(o[:, inp['input_ids'].shape[1]:], skip_special_tokens=True)[0]
                r = dict(condition=cond, format=fmt, object=m['object'], seed=m['seed'], prompt=tmpl, user_text=text, images=files,
                         reply=reply, parsed=parse(fmt, reply), wall_s=round(wall, 4), n_input_tokens=int(inp['input_ids'].shape[1]))
                log.write(json.dumps(r) + '\n'); log.flush()
    load.update(peak_allocated_GiB=round(torch.cuda.max_memory_allocated() / 2**30, 2), peak_reserved_GiB=round(torch.cuda.max_memory_reserved() / 2**30, 2),
                total_s=round(time.time() - t0, 1))
    (OUT / 'gpu.json').write_text(json.dumps(load, indent=1))
    print('DONE', json.dumps(load), flush=True)
    del model
    torch.cuda.empty_cache()
    return 0


if __name__ == '__main__':
    sys.exit(main())
