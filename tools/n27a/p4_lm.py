"""N27-A Part 4: does the language model's uncertainty give a safe budget? = tools/lm1/ask.py copied and adapted (LM-1's
model, frames, class question and image path unchanged; no install, no download, HF_HUB_OFFLINE=1).
FLAG: LM-1's SNAP path (lm1_cache/ssd_copy_moved_1935/...) was the copy deleted in N27-A Part 0c; the identical snapshot
cc594898137f460bfe9f0759e9844b3ce807cfb5 under lm1_cache/hf/hub (verified blob by blob, tools/n27a/p0c_verify.py) is used.
Conditions S, I, IS_448 ("IS sharper"), 90 frames each, format C only (the class question). Each frame and condition is
asked twice: ORDER 'fwd' = LM-1's question verbatim; ORDER 'rev' = the four descriptions in reverse order under the
letters A-D (A = "would need a tool", ..., D = "crushed by a light pinch"). At the answer position (the first generated
token, i.e. the logits after the chat template's assistant prompt) the probability of each letter = softmax over the four
letter token ids only; the full-vocabulary mass on those four is logged too. Reversed answers are mapped back to LM-1's
classes; the class probabilities of the two orders are averaged per frame and condition. The raw reply = greedy decode,
max_new_tokens 24 (LM-1's settings), from the same call. Every prompt, the four probabilities (per order) and the raw
reply -> results/n27a/p4_calls.jsonl (resumable). torch threads 2.
usage: envs/lm1/bin/python tools/n27a/p4_lm.py   (CUDA_VISIBLE_DEVICES set by the caller)"""
import json, os, re, sys, time
from pathlib import Path
import torch
from PIL import Image
from transformers import Qwen2_5_VLForConditionalGeneration
assert os.environ.get('HF_HUB_OFFLINE') == '1' and not os.environ.get('HF_TOKEN') and not os.environ.get('HF_TOKEN_PATH')
torch.set_num_threads(2)
MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'tools/lm1'))
import ask as LM  # noqa: E402  (unchanged: Proc, QC, NONAME, CAMS, parse)
SNAP = '/hdd_10tb/devashri/lm1_cache/hf/hub/models--Qwen--Qwen2.5-VL-7B-Instruct/snapshots/cc594898137f460bfe9f0759e9844b3ce807cfb5'
LM.SNAP = SNAP                                                         # Proc reads LM.SNAP at construction
OUT = MPB / 'results/n27a/p4_calls.jsonl'
DESC = ["it is crushed by a light pinch (a ripe berry, soft cooked food)", "it cracks under a firm pinch (a raw egg, a thin shell)",
        "it bruises only under a hard squeeze (a firm fruit)", "it would need a tool to break (a nut, a can, hard plastic)"]
LEAD = "A two-finger robot gripper is about to pick this object up. Which describes the object best? "
TAIL = " Answer with one letter."


def question(order):
    d = DESC if order == 'fwd' else DESC[::-1]
    q = LEAD + ' '.join(f'{L}: {x}.' for L, x in zip('ABCD', d)) + TAIL
    return q


assert question('fwd') == LM.QC, 'fwd question must be LM-1 verbatim'


def main():
    man = json.loads((MPB / 'results/lm1/frames.json').read_text())
    done = set()
    if OUT.exists():
        for l in open(OUT):
            r = json.loads(l); done.add((r['condition'], r['order'], r['object'], r['seed']))
    t0 = time.time()
    model = Qwen2_5_VLForConditionalGeneration.from_pretrained(SNAP, torch_dtype=torch.bfloat16, device_map='cuda:0', local_files_only=True)
    model.eval()
    proc = LM.Proc()
    ids = {}
    for L in 'ABCD':
        e = proc.tok.encode(L, add_special_tokens=False)
        assert len(e) == 1, (L, e)
        ids[L] = e[0]
    meta = dict(letter_token_ids=ids, load_s=round(time.time() - t0, 1), allocated_GiB=round(torch.cuda.memory_allocated() / 2**30, 2),
                snapshot=SNAP)
    (MPB / 'results/n27a/p4_meta.json').write_text(json.dumps(meta, indent=1))
    print('LOADED', json.dumps(meta), flush=True)
    gen = dict(do_sample=False, max_new_tokens=24, temperature=None, top_p=None, top_k=None, output_logits=True, return_dict_in_generate=True)
    log = OUT.open('a')
    for cond in ('S', 'I', 'IS_448'):
        for order in ('fwd', 'rev'):
            for m in man:
                key = (cond, order, m['object'], m['seed'])
                if key in done:
                    continue
                files = [] if cond == 'S' else [f'/hdd_10tb/devashri/lm1_cache/frames/448/{m["object"]}_s{m["seed"]}_{v}.png' for v in ('agent', 'wrist')]
                sent = LM.NONAME if cond == 'I' else m['prompt']
                text = (LM.CAMS if files else '') + f'Task: {sent}\n' + question(order)
                msgs = [{'role': 'user', 'content': [{'type': 'image'} for _ in files] + [{'type': 'text', 'text': text}]}]
                tmpl = proc.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False)
                ims = [Image.open(f).convert('RGB') for f in files]
                torch.cuda.synchronize(); ts = time.time()
                inp = proc(text=[tmpl], images=ims or None, return_tensors='pt').to('cuda:0')
                with torch.no_grad():
                    o = model.generate(**inp, **gen)
                torch.cuda.synchronize(); wall = time.time() - ts
                lg = o.logits[0][0].float()                              # logits of the first generated token
                full = torch.softmax(lg, -1)
                v = torch.stack([lg[ids[L]] for L in 'ABCD'])
                p4 = torch.softmax(v, -1).tolist()
                mass4 = float(sum(full[ids[L]] for L in 'ABCD'))
                reply = proc.batch_decode(o.sequences[:, inp['input_ids'].shape[1]:], skip_special_tokens=True)[0]
                letter_p = dict(zip('ABCD', p4))
                cls = dict(zip('ABCD', p4 if order == 'fwd' else p4[::-1]))    # mapped back to LM-1's classes A..D
                r = dict(condition=cond, order=order, object=m['object'], seed=m['seed'], prompt=tmpl, user_text=text, images=files,
                         letter_probs=letter_p, class_probs=cls, mass_on_4_letters=mass4, reply=reply,
                         parsed_letter=LM.parse('C', reply), wall_s=round(wall, 4), n_input_tokens=int(inp['input_ids'].shape[1]))
                log.write(json.dumps(r) + '\n'); log.flush()
    meta.update(peak_allocated_GiB=round(torch.cuda.max_memory_allocated() / 2**30, 2), total_s=round(time.time() - t0, 1))
    (MPB / 'results/n27a/p4_meta.json').write_text(json.dumps(meta, indent=1))
    print('DONE', json.dumps(meta), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
