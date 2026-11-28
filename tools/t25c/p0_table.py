"""T25-C Part 0 table from results/t25c/p0_episodes.csv (CPU, read only) -> stdout (PART0.md body)."""
import csv
from pathlib import Path
import numpy as np
R = list(csv.DictReader(open('/ssd_4TB/devashri/mpb/results/t25c/p0_episodes.csv')))
OBJ = ['Potato', 'CherryTomatoW30L40', 'Walnut', 'Egg']
f = lambda rs, k: np.array([float(r[k]) for r in rs if r.get(k) not in ('', None)])
def m(rs, k, nd=1):
    x = f(rs, k)
    return f'{np.median(x):.{nd}f} [{np.percentile(x, 25):.{nd}f}, {np.percentile(x, 75):.{nd}f}] (n {len(x)})' if len(x) else '–'
print('| object | episodes | with a closing command | first closing step | hand speed at the command, mm/s | share > 10 mm/s | velocity across, mm/s | along, mm/s | vertical, mm/s |')
print('|---|---|---|---|---|---|---|---|---|')
for o in OBJ:
    rs = [r for r in R if r['object'] == o]; c = [r for r in rs if r['t_cmd'] != '']
    sp = f(c, 'speed_mms')
    print(f"| {o} | {len(rs)} | {len(c)} | {m(c, 't_cmd', 0)} | {m(c, 'speed_mms')} | {int((sp > 10).sum())}/{len(sp)} | {m(c, 'v_across_mms')} | {m(c, 'v_along_mms')} | {m(c, 'v_vertical_mms')} |")
print()
print('Hand travel after the first closing command (tcp displacement from the start of the command step), mm: median [IQR]')
print()
print('| object | 10 steps: across | along | vertical | 20 steps: across | along | vertical | 20 steps: horizontal distance |')
print('|---|---|---|---|---|---|---|---|')
for o in OBJ:
    c = [r for r in R if r['object'] == o and r['t_cmd'] != '']
    for r in c:
        r['h20'] = str(float(np.hypot(float(r['travel20_across_mm']), float(r['travel20_along_mm']))))
    print(f"| {o} | {m(c, 'travel10_across_mm')} | {m(c, 'travel10_along_mm')} | {m(c, 'travel10_vertical_mm')} | {m(c, 'travel20_across_mm')} | {m(c, 'travel20_along_mm')} | {m(c, 'travel20_vertical_mm')} | {m(c, 'h20')} |")
print()
print('When the finger gap first equals the object width (box width along the pads), and where the object centre is then (COM − pad midpoint), mm')
print()
print('| object | reached | steps after the command | gap, mm | width, mm | COM across | COM along | COM vertical | COM distance | first two-pad contact: reached, steps after the command | gap at two-pad contact, mm |')
print('|---|---|---|---|---|---|---|---|---|---|---|')
for o in OBJ:
    c = [r for r in R if r['object'] == o and r['t_cmd'] != '']
    h = [r for r in c if r['gap_eq_width_step'] != '']; b = [r for r in c if r['two_pad_contact_step'] != '']
    print(f"| {o} | {len(h)}/{len(c)} | {m(h, 'gap_eq_width_step', 0)} | {m(h, 'gap_mm')} | {m(h, 'width_mm')} | {m(h, 'com_across_mm')} | {m(h, 'com_along_mm')} | {m(h, 'com_vertical_mm')} | {m(h, 'com_dist_mm')} | {len(b)}/{len(c)}, {m(b, 'two_pad_contact_step', 0)} | {m(b, 'gap_at_two_pad_mm')} |")
print()
print("Beside it, M25-E's centring on the same seeds (CEN20; the wrapper's pad-midpoint correction from the fork, and its starting error COM − pad midpoint at the fork), mm")
print()
print('| object | correction across | along | vertical | starting error across | along | vertical | fork step | travel along in the 20 steps after the command, same seeds |')
print('|---|---|---|---|---|---|---|---|---|')
for o in OBJ[:3]:
    c = [r for r in R if r['object'] == o and r['cen_corr_across_mm'] != '']
    print(f"| {o} | {m(c, 'cen_corr_across_mm')} | {m(c, 'cen_corr_along_mm')} | {m(c, 'cen_corr_vertical_mm')} | {m(c, 'cen_err0_across_mm')} | {m(c, 'cen_err0_along_mm')} | {m(c, 'cen_err0_vertical_mm')} | {m(c, 'cen_t', 0)} | {m(c, 'travel20_along_mm')} |")
print('| Egg | – (M25-E did not run the Egg) | | | | | | | |')
