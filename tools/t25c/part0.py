"""T25-C Part 0 (CPU, read only): is the hand still arriving when the policy closes? Forms: results/t25c/NOTES.md.
REC (stock) of M25-C Part 1 (Potato, CherryTomatoW30L40, Walnut; 50 seeds) and F2's REC (Egg; 100 seeds).
-> results/t25c/p0_episodes.csv (one row per episode, written as each is done) and the table on stdout."""
import csv, glob, json, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as Rot

MPB = Path('/ssd_4TB/devashri/mpb')
RUNS = [('Potato', MPB / 'results/m25c/p1_Potato/REC', 50), ('CherryTomatoW30L40', MPB / 'results/m25c/p1_CherryTomatoW30L40/REC', 50),
        ('Walnut', MPB / 'results/m25c/p1_Walnut/REC', 50), ('Egg', MPB / 'results/f2/full/REC', 100)]
OUT = MPB / 'results/t25c/p0_episodes.csv'
R = lambda q: Rot.from_quat([q[1], q[2], q[3], q[0]]).as_matrix()      # recorder quaternions are w, x, y, z


def cen():
    """M25-E CEN20 episodes per (food, seed)."""
    out = {}
    for f in glob.glob(str(MPB / 'results/m25e/p1_*/w*.jsonl')):
        for l in open(f):
            r = json.loads(l)
            if r.get('kind') == 'episode' and r['arm'] == 'CEN20':
                out[(Path(f).parent.name[3:], r['seed'])] = r
    return out


def start_row(cs, t):
    """Recorder row holding the state at the START of control step t (last substep of step t-1)."""
    w = np.flatnonzero(cs == t)
    return int(w[-1]) if len(w) else None


def calib(C):
    """Pad midpoint offset in the tcp frame: median over M25-E's fork steps of R^T (mid0 - tcp_p)."""
    off = []
    for (food, s), r in C.items():
        z = np.load(MPB / f'results/m25c/p1_{food}/REC/traj/env01_ep{s:04d}_traj.npz')
        i = start_row(z['control_step'], r['cen']['start_t'])
        off.append(R(z['tcp_q'][i]).T @ (np.array(r['cen']['mid0']) - z['tcp_p'][i]))
    off = np.array(off); c = np.median(off, axis=0)
    return c, np.linalg.norm(off - c, axis=1)


def main():
    C = cen()
    c_off, resid = calib(C)
    print(f'pad-midpoint offset in the tcp frame (median of {len(resid)} M25-E fork steps): {np.round(c_off * 1e3, 2)} mm; '
          f'residual median {np.median(resid) * 1e3:.2f} mm, 90th pct {np.percentile(resid, 90) * 1e3:.2f} mm, max {resid.max() * 1e3:.2f} mm')
    done = set()
    if OUT.exists():
        done = {(r['object'], int(r['seed'])) for r in csv.DictReader(open(OUT))}
    fh = OUT.open('a', newline=''); W = None
    for obj, d, n in RUNS:
        for s in range(n):
            if (obj, s) in done:
                continue
            z = np.load(d / 'traj' / f'env01_ep{s:04d}_traj.npz'); meta = json.load(open(d / 'traj' / f'env01_ep{s:04d}_traj.json'))
            S = np.load(d / 'steps' / f's_seed{s:03d}.npz')
            cl = np.flatnonzero(S['closing'] == 1)
            row = dict(object=obj, seed=s, success=int(meta['success']))
            if not len(cl):
                row['t_cmd'] = ''
            else:
                t = int(S['t'][cl[0]]); cs = z['control_step']; i = start_row(cs, t)
                Rt = R(z['tcp_q'][i]); u = Rt[:, 0].copy(); u[2] = 0; u /= np.linalg.norm(u); v = np.cross([0, 0, 1.0], u)
                ax = lambda x: (float(x @ u), float(x @ v), float(x[2]))
                vel = ax(z['tcp_v'][i])
                row.update(t_cmd=t, v_across_mms=vel[0] * 1e3, v_along_mms=vel[1] * 1e3, v_vertical_mms=vel[2] * 1e3,
                           speed_mms=float(np.linalg.norm(z['tcp_v'][i])) * 1e3)
                for k in (10, 20):
                    j = start_row(cs, t + k)
                    if j is None:
                        j = len(cs) - 1
                    tr = ax(z['tcp_p'][j] - z['tcp_p'][i])
                    row.update({f'travel{k}_across_mm': tr[0] * 1e3, f'travel{k}_along_mm': tr[1] * 1e3, f'travel{k}_vertical_mm': tr[2] * 1e3})
                bb = meta['props']['bbox']; ext = np.array(bb['max']) - np.array(bb['min'])
                ipos = np.array(meta['obj_ipos'])
                # per control step from t on: gap at the end of the step, width along u, COM - pad midpoint
                last = int(cs[-1])
                hit = None; both = None
                for tt in range(t, last):
                    j = start_row(cs, tt + 1)
                    if j is None:
                        break
                    gap = float(z['grip_qpos'][j, 0] - z['grip_qpos'][j, 1])
                    Ro = R(z['obj_q'][j]); width = float(np.abs(Ro.T @ u) @ ext)
                    if both is None:
                        rr = np.flatnonzero(cs == tt + 1)
                        if ((z['contact_f_L'][rr] > 0) & (z['contact_f_R'][rr] > 0)).any():
                            both = (tt, gap)
                    if hit is None and gap <= width:
                        com = z['obj_p'][j] + Ro @ ipos
                        mid = z['tcp_p'][j] + R(z['tcp_q'][j]) @ c_off
                        o = ax(com - mid)
                        hit = (tt, gap, width, o, float(np.linalg.norm(com - mid)))
                    if hit is not None and both is not None:
                        break
                if hit:
                    row.update(gap_eq_width_step=hit[0] - t, gap_mm=hit[1] * 1e3, width_mm=hit[2] * 1e3,
                               com_across_mm=hit[3][0] * 1e3, com_along_mm=hit[3][1] * 1e3, com_vertical_mm=hit[3][2] * 1e3,
                               com_dist_mm=hit[4] * 1e3)
                if both:
                    row.update(two_pad_contact_step=both[0] - t, gap_at_two_pad_mm=both[1] * 1e3)
                e = C.get((obj, s))
                if e:
                    c = e['cen']
                    row.update(cen_corr_across_mm=c['corr_across_mm'], cen_corr_along_mm=c['corr_along_mm'],
                               cen_corr_vertical_mm=c['corr_vertical_mm'], cen_err0_across_mm=c['err0_mm'][0],
                               cen_err0_along_mm=c['err0_mm'][1], cen_err0_vertical_mm=c['err0_mm'][2],
                               cen_t=c['start_t'])
            if W is None:
                W = csv.DictWriter(fh, FIELDS, extrasaction='raise')
                if not done:
                    W.writeheader()
            W.writerow(row); fh.flush()
    fh.close()


FIELDS = ['object', 'seed', 'success', 't_cmd', 'v_across_mms', 'v_along_mms', 'v_vertical_mms', 'speed_mms',
          'travel10_across_mm', 'travel10_along_mm', 'travel10_vertical_mm', 'travel20_across_mm', 'travel20_along_mm',
          'travel20_vertical_mm', 'gap_eq_width_step', 'gap_mm', 'width_mm', 'com_across_mm', 'com_along_mm',
          'com_vertical_mm', 'com_dist_mm', 'two_pad_contact_step', 'gap_at_two_pad_mm', 'cen_corr_across_mm',
          'cen_corr_along_mm', 'cen_corr_vertical_mm', 'cen_err0_across_mm', 'cen_err0_along_mm', 'cen_err0_vertical_mm', 'cen_t']

if __name__ == '__main__':
    main()
