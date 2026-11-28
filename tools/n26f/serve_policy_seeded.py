"""N26-F: = tools/f2/serve_policy_seeded.py copied; only change: noise shape (H, 32) with H = 50 for --policy.config=pi0_libero
(openpi Pi0Config action_horizon 50, action_dim 32), else 10 as before. F2 docstring follows.
JOB F2 Stage 1a: seeded pi05_libero policy server (modelled on runs/robotwin/pi05_server_seeded.py).

Runs openpi's unchanged scripts/serve_policy.py (same CLI as the 3 Nov launch template). The policy is wrapped
before it reaches openpi's websocket server:
  request key `noise_seed` (int, popped before the policy sees the obs) ->
      noise = np.random.default_rng(noise_seed).standard_normal((10, 32)) float32  (pi05_libero action_horizon 10,
      model action_dim 32), passed as Policy.infer(obs, noise=noise).
  no noise_seed -> unchanged behaviour (the policy's own JAX key).
Response adds: noise_seed, noise_sha (sha256[:16] of the noise bytes).
usage: <openpi python> tools/f2/serve_policy_seeded.py --port P policy:checkpoint --policy.config=... --policy.dir=...
"""
import hashlib, logging, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, '/ssd_4TB/devashri/mpb/external/repos/openpi/scripts')
import serve_policy as sp  # noqa: E402  (unchanged)
import tyro  # noqa: E402
from openpi_client import base_policy  # noqa: E402
from openpi.serving import websocket_policy_server as wps  # noqa: E402

D = 32
H = 50 if any(a == '--policy.config=pi0_libero' for a in sys.argv) else 10   # N26-F: pi0 action_horizon 50 (Pi0Config), pi05_libero 10


class SeededPolicy(base_policy.BasePolicy):
    def __init__(self, policy):
        self.p = policy

    def infer(self, obs):
        seed = obs.pop('noise_seed', None)
        if seed is None:
            return self.p.infer(obs)
        noise = np.random.default_rng(int(seed)).standard_normal((H, D)).astype(np.float32)
        res = dict(self.p.infer(obs, noise=noise))
        res.update(noise_seed=int(seed), noise_sha=hashlib.sha256(noise.tobytes()).hexdigest()[:16])
        return res

    @property
    def metadata(self):
        return self.p.metadata


_Orig = wps.WebsocketPolicyServer


class _Server(_Orig):
    def __init__(self, policy, *a, **k):
        super().__init__(SeededPolicy(policy), *a, **k)


wps.WebsocketPolicyServer = _Server

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, force=True)
    sp.main(tyro.cli(sp.Args))
