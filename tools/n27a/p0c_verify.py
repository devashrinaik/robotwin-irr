"""N27-A Part 0c: verify a HF hub model copy: every snapshot link resolves to a blob; LFS blobs (64-hex names) match their
sha256; small blobs (40-hex) match their git blob sha1; every shard named in model.safetensors.index.json is present and its
safetensors header opens. usage: python3 p0c_verify.py <models--...dir>"""
import hashlib, json, sys, struct
from pathlib import Path
R = Path(sys.argv[1]); snap = next((R / 'snapshots').iterdir()); bad = []
for l in sorted(snap.iterdir()):
    b = l.resolve()
    if not b.exists():
        bad.append(f'missing blob for {l.name}'); continue
    name = b.name
    if len(name) == 64:
        h = hashlib.sha256()
        with open(b, 'rb') as f:
            for c in iter(lambda: f.read(1 << 24), b''):
                h.update(c)
        ok = h.hexdigest() == name
    else:
        data = b.read_bytes(); ok = hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest() == name
    print(f'{l.name}: {"ok" if ok else "MISMATCH"} ({b.stat().st_size} B)', flush=True)
    if not ok:
        bad.append(l.name)
idx = json.loads((snap / 'model.safetensors.index.json').read_text())
for sh in sorted(set(idx['weight_map'].values())):
    p = snap / sh
    with open(p, 'rb') as f:
        n = struct.unpack('<Q', f.read(8))[0]; hdr = json.loads(f.read(n))
    print(f'{sh}: header ok, {len(hdr) - ("__metadata__" in hdr)} tensors')
print('COMPLETE' if not bad else f'INCOMPLETE {bad}')
