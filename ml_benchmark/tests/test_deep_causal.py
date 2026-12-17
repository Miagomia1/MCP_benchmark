"""The sequence and graph models must not see later records either."""
import copy

import numpy as np
import torch

from eval.tasks import Bench
from models.graph import Net as GNet, build_graph
from models.sequence import Net as SNet, build_steps


def _cut(b, sid, n):
    """Copy of the bench without the records after position n of one session."""
    c = copy.copy(b)
    d = b.df[b.df["session_id"] == sid].sort_values(["ts", "id"])
    gone = set(d["id"][n:])
    last = d["ts"].iloc[n - 1]
    c.df = b.df[~b.df["id"].isin(gone)].reset_index(drop=True)
    c.all = b.all[~((b.all["session_id"] == sid) & (b.all["ts"] > last))]
    return c, list(d["id"][:n])


def test_graph_and_sequence_are_causal():
    b = Bench()
    sizes = b.df.groupby("session_id").size()
    for sid in sizes[sizes >= 10].index[:4]:
        c, ids = _cut(b, sid, 6)
        for target in ("carrier", "action"):
            out = []
            for x in (b, c):
                g = build_graph(x, target)
                assert bool((g[1][0] != g[1][1]).all())
                torch.manual_seed(0)
                net = GNet(g[0].shape[1], 5).eval()
                with torch.no_grad():
                    o = net(*g[:3])
                rows = x.df.set_index("id").index.get_indexer(ids)
                out.append(o[g[3][rows]].numpy())
            assert np.allclose(*out, atol=1e-5)
            out = []
            for x in (b, c):
                steps, n_tok = build_steps(x, target, True)
                rows = set(x.df.set_index("id").index.get_indexer(ids))
                t, num, r = next(s for s in steps if rows & set(s[2]))
                torch.manual_seed(0)
                net = SNet(60, num.shape[1], 5).eval()
                with torch.no_grad():
                    o = net(torch.tensor(t)[None], torch.tensor(num)[None])[0].numpy()
                out.append(o[[i for i, q in enumerate(r) if q in rows]])
            assert np.allclose(*out, atol=1e-5)
