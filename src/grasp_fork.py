"""Snapshot / restore of a LIBERO-MPB episode at grasp onset (docs/EQ_INVENTORY_48.md section 2).

A snapshot holds, for the env returned by maniphysics.bench.libero.tasks.make_maniphys_env:
  1. MuJoCo integration state: mujoco.mj_getState(m, d, buf, mjSTATE_INTEGRATION)
     (time, qpos, qvel, act, qacc_warmstart, ctrl, qfrc_applied, xfrc_applied, eq_active, mocap, userdata, plugin).
  2. robosuite state: every plain-data attribute (arrays, numbers, buffers, dicts/lists of these) of the arm
     controller, the gripper (incl. AbsolutePandaGripper.current_action), the robot (recent_* buffers, torques),
     every observable, the task env (timestep, cur_time, done, ...) and the LIBERO wrapper.
  3. Recorder state: _mp_state, _mp_substep, _mp_contact (captured with the task env) and _mp_buf (deep copy).
  4. Launcher state: the remaining action-chunk deque, the loop counter t, the last observation, len(grips).
  5. Policy RNG: NOT captured. Declared: forks draw fresh noise. The pi05 server keeps its JAX key server-side
     (openpi/src/openpi/policies/policy.py:65,75) and the launcher protocol has no call to read or set it.

Grasp onset = the recorder's debounced grasp flag first turning on (logger.py:298-302 sets
_mp_state['grasp_armed']). It is set inside a physics substep; the snapshot is taken at the end of that control
step (<= 50 ms later), the earliest point from which the launcher loop can resume.
"""
import copy
from collections import deque

import mujoco
import numpy as np

SPEC = mujoco.mjtState.mjSTATE_INTEGRATION
POLICY_RNG = 'not_captured: forks draw fresh policy noise (declared)'
_SKIP = {'sim', 'model', 'data', 'robots', 'viewer', 'renderer', '_mp_reg', '_mp_m', '_mp_d', '_mp_buf'}


def _buffer(v):
    return type(v).__module__.startswith('robosuite.utils.buffers')


def _plain(v, depth=0):
    if depth > 4:
        return False
    if v is None or isinstance(v, (bool, int, float, str, np.generic, np.ndarray)) or _buffer(v):
        return True
    if isinstance(v, (list, tuple, deque)):
        return all(_plain(x, depth + 1) for x in v)
    if isinstance(v, dict):
        return all(isinstance(k, (str, int, tuple)) and _plain(x, depth + 1) for k, x in v.items())
    return False


def _capture(obj):
    return {k: copy.deepcopy(v) for k, v in vars(obj).items() if k not in _SKIP and _plain(v)}


def _apply(obj, saved):
    for k, v in saved.items():
        cur = getattr(obj, k, None)
        if (isinstance(cur, np.ndarray) and isinstance(v, np.ndarray) and cur.shape == v.shape
                and cur.dtype == v.dtype and cur.flags.writeable):
            cur[...] = v                      # in place: keeps any alias to this array valid
        else:
            setattr(obj, k, copy.deepcopy(v))


def _parts(env):
    """(name, object) for every object whose plain state is captured."""
    task = env.env if hasattr(env, 'env') else env
    out = [('wrapper', env), ('task', task)]
    for i, r in enumerate(task.robots):
        out += [(f'robot{i}', r), (f'robot{i}.controller', r.controller), (f'robot{i}.gripper', r.gripper)]
    for name, ob in sorted(getattr(task, '_observables', {}).items()):
        out.append((f'obs:{name}', ob))
    return task, out


def mj_state(task):
    m, d = task.sim.model._model, task.sim.data._data
    buf = np.empty(mujoco.mj_stateSize(m, SPEC), dtype=np.float64)
    mujoco.mj_getState(m, d, buf, SPEC)
    return buf


def onset(env):
    task = env.env if hasattr(env, 'env') else env
    return bool(getattr(task, '_mp_state', {}).get('grasp_armed'))


def snapshot(env, *, plan, t, obs, n_grips):
    task, parts = _parts(env)
    return dict(
        mj=mj_state(task),
        objects={name: _capture(o) for name, o in parts},
        recorder_buf=copy.deepcopy(task._mp_buf),
        launcher=dict(plan=[np.array(a, copy=True) for a in plan], t=int(t), obs=copy.deepcopy(obs), n_grips=int(n_grips)),
        policy_rng=POLICY_RNG,
    )


def restore(env, snap):
    """Restore env to snap. Returns (plan deque, t, obs) for the launcher loop."""
    task, parts = _parts(env)
    for name, o in parts:
        _apply(o, snap['objects'][name])
    task._mp_buf = copy.deepcopy(snap['recorder_buf'])
    m, d = task.sim.model._model, task.sim.data._data
    mujoco.mj_setState(m, d, snap['mj'], SPEC)
    # No mj_forward here: it would rewrite qacc_warmstart (part of the saved state). robosuite's env.step calls
    # sim.forward() before every substep (robosuite/environments/base.py:392), as in the original run.
    if not np.array_equal(mj_state(task), snap['mj']):
        raise RuntimeError('mj_setState did not reproduce the saved integration state')
    L = snap['launcher']
    return deque(np.array(a, copy=True) for a in L['plan']), L['t'], copy.deepcopy(L['obs'])


def restore_qpos_qvel_only(env, snap):
    """NEGATIVE CONTROL (P02-NC): restore only time, qpos, qvel via robosuite MjSim.set_state, as the stock
    get_state/set_state pair does (binding_utils.py:1140-1155). act, ctrl, warmstart, controller, gripper,
    recorder and launcher state are left as the previous branch ended them."""
    task = env.env if hasattr(env, 'env') else env
    m = task.sim.model._model
    mj = snap['mj']
    nq, nv = m.nq, m.nv
    s = task.sim.get_state()
    s.time, s.qpos, s.qvel = float(mj[0]), mj[1:1 + nq].copy(), mj[1 + nq:1 + nq + nv].copy()
    task.sim.set_state(s)
    task.sim.forward()
    L = snap['launcher']
    return deque(np.array(a, copy=True) for a in L['plan']), L['t'], copy.deepcopy(L['obs'])
