"""GRU, GNN and DistilBERT (action target only), one output per event as before.

DistilBERT runs on the merged and cross-batch protocols only: about 2.6 minutes per fit puts
all five protocols at 3.7 hours, over the 2-hour limit set for it.
"""
import os
import pickle
import sys
import time

import torch  # noqa: F401  (must load before scikit-learn: OpenMP clash on macOS)
import numpy as np

from config import DEEP_SEEDS
from eval.metrics import best_threshold
from merged.tasks import EVENTS, SCORES, Bench, eligible, labels, splits
from models.multihead import inner_split


def run(cls, name, protocols, seeds=DEEP_SEEDS, limit=None):
    B = Bench()
    df, groups = B.df, B.df["session_id"].to_numpy()
    Y = np.column_stack([labels(df, e) for e in EVENTS]).astype(np.float32)
    M = np.column_stack([eligible(df, e) for e in EVENTS]).astype(np.float32)
    for pr in protocols:
        if os.path.exists(os.path.join(SCORES, f"ANY__{pr}__{cls.__name__}.pkl")):
            continue
        store = {e: [] for e in EVENTS}
        for k, trm, tem in splits(df, pr):
            tr, te = np.where(trm & (M[:, -1] == 1))[0], np.where(tem & (M[:, -1] == 1))[0]
            for seed in seeds:
                a, v = inner_split(tr, Y[:, -1], groups, seed)
                t0 = time.time()
                m = cls(B, "action", seed)
                m.fit(a, v, Y, M)
                P, V = m.scores(te), m.scores(v)
                for h, e in enumerate(EVENTS):
                    ok, vk = M[te, h] == 1, M[v, h] == 1
                    if Y[tr, h].sum():
                        store[e].append(dict(seed=seed, fold=k, idx=te[ok], score=P[ok, h], thr=best_threshold(Y[v, h][vk], V[vk, h])))
                print(f"{cls.__name__} {pr} fold={k} seed={seed} {time.time()-t0:.0f}s", flush=True)
                if limit:
                    return
        for h, e in enumerate(EVENTS):
            if store[e] and sum(Y[r["idx"], h].sum() for r in store[e]):
                pickle.dump(dict(event=e, protocol=pr, model=name, runs=store[e], importances=[]),
                            open(os.path.join(SCORES, f"{e}__{pr}__{cls.__name__}.pkl"), "wb"))


if __name__ == "__main__":
    which, P = sys.argv[1], ["merged", "old2new", "new2old", "old", "new"]
    if which == "gru":
        from models.sequence import GRU
        run(GRU, "GRU sequence", P)
    elif which == "gnn":
        from models.graph import GNN
        run(GNN, "GNN interaction graph", P)
    else:
        from models.bert import BERT
        run(BERT, "DistilBERT fine-tuned", P[:3], limit=1 if "time" in sys.argv else None)
