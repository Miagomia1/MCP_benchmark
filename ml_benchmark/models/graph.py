"""Model 7: relational GNN on a causal session interaction graph.

Nodes: one per call, plus entity nodes (domain, URL, path, sheet, git ref). To keep the graph
causal, an entity gets one node per call that touches it ("entity as seen at call i"), which
receives messages only from earlier calls. All edges therefore point forward in time.
Relations: 0 temporal (previous call -> call), 1 earlier call MENTIONS entity, 2 earlier call
USES entity, 3 entity -> call that USES it, 4 entity -> call that MENTIONS it (carrier only,
because for the action target a call's own result is not known yet).
Entity strings are never features; only their type and earlier mention / use counts are.
"""
import copy
import json
import re

import numpy as np
import torch
from torch import nn
from torch_geometric.nn import RGCNConv

from models.multihead import run

torch.set_num_threads(4)
KINDS = ["domain", "url", "path", "sheet", "gitref"]
URL = re.compile(r"https?://([^/\s\"'<>)?]+)[^\s\"'<>)]*")
PATH = re.compile(r"/home/[\w./\-]+")


def used(r):
    e = set()
    if r.url:
        e |= {("url", r.url.split("?")[0].rstrip("/")), ("domain", r.host)}
    e |= {("path", p.rstrip("/")) for p in json.loads(r.paths)}
    if r.sheet:
        e.add(("sheet", r.sheet))
    g = json.loads(r.git_args)
    e |= {("gitref", str(g[k])) for k in ("revision", "branch_name") if g.get(k)}
    return e


def mentioned(r):
    t = re.sub(r"\\([_\-*~`#.])", r"\1", r.result_text)
    e = set()
    for m in URL.finditer(t):
        e |= {("domain", m[1]), ("url", m[0].split("?")[0].rstrip("/."))}
    e |= {("path", p.rstrip("/.")) for p in PATH.findall(t)}
    e |= {("sheet", s) for s in re.findall(r'"name":"([^"]+)"', t)}
    e |= {("gitref", s) for s in re.findall(r"\b[0-9a-f]{40}\b", t)}
    return set(sorted(e)[:60])


def build_graph(bench, target):
    df = bench.df
    tools = sorted(df["tool_name"].fillna("unknown").unique())
    X, src, dst, rel, row_node = [], [], [], [], np.zeros(len(df), int)
    F = 2 + len(tools) + 5 + len(KINDS) + 2
    for _, g in df.reset_index().sort_values(["session_id", "ts", "id"]).groupby("session_id"):
        hist, prev, prev_r = {}, None, None
        for r in g.itertuples(index=False):
            me = len(X)
            x = np.zeros(F, np.float32)
            x[0] = 1
            x[2 + tools.index(r.tool_name or "unknown")] = 1
            o = 2 + len(tools)
            x[o] = np.log1p(r.args_len) / 5
            x[o + 1] = np.log1p(max((r.ts - prev_r.ts).total_seconds(), 0)) / 5 if prev_r is not None else 0
            x[o + 2] = np.log1p(prev_r.result_len) / 5 if prev_r is not None else 0
            if target == "carrier":
                x[o + 3], x[o + 4] = np.log1p(r.result_len) / 5, 1
            X.append(x)
            row_node[r.index] = me
            if prev is not None:
                src.append(prev), dst.append(me), rel.append(0)
            U, Me = used(r), mentioned(r)
            for role, ents in ((3, U), (4, Me - U if target == "carrier" else set())):
                for e in ents:
                    n = len(X)
                    z = np.zeros(F, np.float32)
                    z[1] = 1
                    z[o + 5 + KINDS.index(e[0])] = 1
                    h = hist.get(e, [])
                    z[-2], z[-1] = np.log1p(sum(k == 1 for _, k in h)), np.log1p(sum(k == 2 for _, k in h))
                    X.append(z)
                    for j, k in h[-8:]:
                        src.append(j), dst.append(n), rel.append(k)
                    src.append(n), dst.append(me), rel.append(role)
            for e in Me:
                hist.setdefault(e, []).append((me, 1))
            for e in U:
                hist.setdefault(e, []).append((me, 2))
            prev, prev_r = me, r
    return torch.tensor(np.array(X)), torch.tensor([src, dst]), torch.tensor(rel), torch.tensor(row_node)


class Net(nn.Module):
    def __init__(self, d, n_out, h=48):
        super().__init__()
        self.inp = nn.Linear(d, h)
        self.c = nn.ModuleList([RGCNConv(h, h, 5, aggr="mean") for _ in range(3)])
        self.out = nn.Linear(2 * h, n_out)
        self.drop = nn.Dropout(.2)

    def forward(self, x, ei, et):
        h0 = h = torch.relu(self.inp(x))
        for c in self.c:
            h = h + torch.relu(c(self.drop(h), ei, et))
        return self.out(torch.cat([h, h0], 1))


class GNN:
    def __init__(self, bench, target, seed):
        self.seed = seed
        cache = bench.__dict__.setdefault("_graph", {})
        if target not in cache:
            cache[target] = build_graph(bench, target)
        self.X, self.ei, self.et, self.node = cache[target]

    def fit(self, tr, va, Y, M):
        # Sessions are separate components, so training on masked rows never mixes sessions.
        torch.manual_seed(self.seed)
        y, w = torch.tensor(Y), torch.tensor(M)
        tr, va = torch.tensor(tr), torch.tensor(va)
        pos = (y[tr] * w[tr]).sum(0)
        pw = ((w[tr].sum(0) - pos) / pos.clamp(min=1)).clamp(1, 30)
        self.net = Net(self.X.shape[1], Y.shape[1])
        opt = torch.optim.AdamW(self.net.parameters(), 5e-3, weight_decay=1e-3)
        loss = lambda o, i: (nn.functional.binary_cross_entropy_with_logits(o[self.node[i]], y[i], reduction="none", pos_weight=pw) * w[i]).sum() / w[i].sum()
        best, state, bad = 1e9, None, 0
        for ep in range(200):
            self.net.train()
            opt.zero_grad()
            loss(self.net(self.X, self.ei, self.et), tr).backward()
            opt.step()
            self.net.eval()
            with torch.no_grad():
                v = float(loss(self.net(self.X, self.ei, self.et), va))
            if v < best - 1e-4:
                best, state, bad = v, copy.deepcopy(self.net.state_dict()), 0
            else:
                bad += 1
                if bad >= 25:
                    break
        self.net.load_state_dict(state)

    def scores(self, idx):
        self.net.eval()
        with torch.no_grad():
            return self.net(self.X, self.ei, self.et)[self.node[torch.tensor(idx)]].numpy()


if __name__ == "__main__":
    run(GNN, {"GNN interaction graph": {}})
