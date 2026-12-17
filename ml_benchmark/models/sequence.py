"""Model 5: causal GRU over the tool sequence of a session, one prediction per step.

Inputs per step: tool name, argument length, log time gap, and the length of the previous
result. The carrier model also sees the length of the current result. No text.
`handshake=True` is the ablation that adds initialize / list / notification steps.
Runs on the CPU: for networks this small it is about three times faster than MPS.
"""
import copy

import numpy as np
import torch
from torch import nn

from models.multihead import run

torch.set_num_threads(4)


class Net(nn.Module):
    def __init__(self, n_tok, n_num, n_out):
        super().__init__()
        self.emb = nn.Embedding(n_tok + 1, 16, padding_idx=0)
        self.gru = nn.GRU(16 + n_num, 48, batch_first=True)
        self.out = nn.Sequential(nn.Dropout(.2), nn.Linear(48 + 16 + n_num, n_out))

    def forward(self, tok, num):
        x = torch.cat([self.emb(tok), num], -1)
        return self.out(torch.cat([self.gru(x)[0], x], -1))


def build_steps(bench, target, handshake):
    """Per session: token ids, numeric inputs and the bench row of each step (-1 = none)."""
    a = bench.all[bench.all["session_id"].notna()]
    a = a[(a["method"] == "tools/call") | (handshake & ~a["method"].isin(["notifications/cancelled"]))]
    name = np.where(a["method"] == "tools/call", a["tool_name"].fillna("unknown"), a["method"])
    vocab = {t: i + 1 for i, t in enumerate(sorted(set(name)))}
    row = {i: r for r, i in enumerate(bench.df["id"])}
    a = a.assign(tok=[vocab[n] for n in name], row=[row.get(i, -1) for i in a["id"]]).sort_values(["session_id", "ts", "id"])
    out = []
    for _, g in a.groupby("session_id", sort=True):
        dt = g["ts"].diff().dt.total_seconds().fillna(0).clip(lower=0)
        prev = g["result_len"].shift(1).fillna(0)
        num = [np.log1p(g["args_len"]), np.log1p(dt), np.log1p(prev)]
        if target == "carrier":
            num.append(np.log1p(g["result_len"]))
        out.append((g["tok"].to_numpy(), np.column_stack(num).astype(np.float32) / 5, g["row"].to_numpy()))
    return out, len(vocab)


class GRU:
    def __init__(self, bench, target, seed, handshake=False):
        self.seed = seed
        key = (target, handshake)
        cache = bench.__dict__.setdefault("_seq", {})
        if key not in cache:
            cache[key] = build_steps(bench, target, handshake)
        self.steps, self.n_tok = cache[key]
        self.n = bench.n
        L = max(len(s[0]) for s in self.steps)
        S = len(self.steps)
        self.tok = torch.zeros(S, L, dtype=torch.long)
        self.num = torch.zeros(S, L, self.steps[0][1].shape[1])
        self.row = torch.full((S, L), -1)
        for i, (t, x, r) in enumerate(self.steps):
            self.tok[i, :len(t)], self.num[i, :len(t)], self.row[i, :len(t)] = torch.tensor(t), torch.tensor(x), torch.tensor(r)

    def _mask(self, idx, M):
        keep = np.zeros((self.n + 1, M.shape[1]), np.float32)
        keep[idx] = M[idx]
        return torch.tensor(keep)[self.row]          # row -1 -> last line, all zeros

    def fit(self, tr, va, Y, M):
        torch.manual_seed(self.seed)
        y = torch.tensor(np.vstack([Y, np.zeros((1, Y.shape[1]), np.float32)]))[self.row]
        wt, wv = self._mask(tr, M), self._mask(va, M)
        pos = (y * wt).sum((0, 1))
        pw = ((wt.sum((0, 1)) - pos) / pos.clamp(min=1)).clamp(1, 30)
        self.net = Net(self.n_tok, self.num.shape[-1], Y.shape[1])
        opt = torch.optim.AdamW(self.net.parameters(), 4e-3, weight_decay=1e-3)
        rows = torch.where(wt.sum((1, 2)) > 0)[0]
        best, state = 1e9, None
        bce = lambda o, y, w: (nn.functional.binary_cross_entropy_with_logits(o, y, reduction="none", pos_weight=pw) * w).sum() / w.sum().clamp(min=1)
        for ep in range(60):
            self.net.train()
            for b in rows[torch.randperm(len(rows))].split(24):
                opt.zero_grad()
                bce(self.net(self.tok[b], self.num[b]), y[b], wt[b]).backward()
                nn.utils.clip_grad_norm_(self.net.parameters(), 1.0)
                opt.step()
            self.net.eval()
            with torch.no_grad():
                v = float(bce(self.net(self.tok, self.num), y, wv))
            if v < best - 1e-4:
                best, state, bad = v, copy.deepcopy(self.net.state_dict()), 0
            else:
                bad += 1
                if bad >= 10:
                    break
        self.net.load_state_dict(state)

    def scores(self, idx):
        self.net.eval()
        with torch.no_grad():
            o = self.net(self.tok, self.num)
        P = np.zeros((self.n, o.shape[-1]), np.float32)
        ok = self.row >= 0
        P[self.row[ok].numpy()] = o[ok].numpy()
        return P[idx]


if __name__ == "__main__":
    run(GRU, {"GRU sequence": {}, "GRU sequence, with handshake steps": dict(handshake=True, suffix="_hs")})
