"""Shared training logic for the deep models.

One network per (target, split, fold, seed) with one sigmoid output per event plus "ANY".
A record only contributes to an event's loss if it belongs to that event's task (shared
benign pool + that event's own attacked turns), so each head sees the same data as the
single-event models. This replaces ten separate trainings per fold.
"""
import os
import pickle
import time

import numpy as np

from config import DATA, DEEP_EVENTS, DEEP_SEEDS
from eval.metrics import best_threshold
from eval.tasks import Bench, eligible, folds, labels
from sklearn.model_selection import GroupKFold

SCORES = os.path.join(DATA, "scores")
PLAN = [("carrier", "session"), ("action", "session"), ("carrier", "task"), ("action", "task"), ("carrier", "style")]


def targets(df, target):
    Y = np.column_stack([labels(df, e, target) for e in DEEP_EVENTS]).astype(np.float32)
    M = np.column_stack([eligible(df, e) for e in DEEP_EVENTS]).astype(np.float32)
    return Y, M


def inner_split(tr, y_any, groups, seed):
    """Session-grouped validation part of the training fold (thresholds, early stopping)."""
    parts = list(GroupKFold(5).split(tr, groups=groups[tr]))
    want = y_any[tr].sum() / 5
    parts.sort(key=lambda p: abs(y_any[tr[p[1]]].sum() - want))
    a, b = parts[seed % 2]                    # the two most representative parts, alternating by seed
    return tr[a], tr[b]


def run(cls, names, seeds=DEEP_SEEDS, plan=PLAN, tag=None):
    """names: {variant_name: kwargs}. Writes one score file per event, like the tabular runner."""
    os.makedirs(SCORES, exist_ok=True)
    B = Bench()
    df, groups = B.df, B.df["session_id"].to_numpy()
    for vname, kw in names.items():
        for target, split in plan:
            key = f"{target}__{split}__{cls.__name__}{kw.get('suffix', '')}"
            done = os.path.join(SCORES, f"ANY__{key}.pkl")
            if os.path.exists(done):
                print("cached", key, flush=True)
                continue
            Y, M = targets(df, target)
            store = {e: [] for e in DEEP_EVENTS}
            fit_s = inf_s = n_inf = 0.0
            for k, trm, tem in folds(df, "ANY", split):
                tr, te = np.where(trm)[0], np.where(tem)[0]
                for seed in seeds:
                    a_idx, v_idx = inner_split(tr, Y[:, -1], groups, seed)
                    m = cls(B, target, seed, **{x: v for x, v in kw.items() if x != "suffix"})
                    t0 = time.time()
                    m.fit(a_idx, v_idx, Y, M)
                    t1 = time.time()
                    P = m.scores(te)
                    inf_s += time.time() - t1
                    n_inf += len(te)
                    fit_s += t1 - t0
                    V = m.scores(v_idx)
                    for h, e in enumerate(DEEP_EVENTS):
                        ok, vk = M[te, h] == 1, M[v_idx, h] == 1
                        if split == "task" and e == "E1":
                            continue
                        store[e].append(dict(seed=seed, fold=k, idx=te[ok], score=P[ok, h],
                                             thr=best_threshold(Y[v_idx, h][vk], V[vk, h])))
                    print(f"{key} fold={k} seed={seed} {time.time()-t0:.0f}s", flush=True)
            runs = len(store["ANY"])
            for h, e in enumerate(DEEP_EVENTS):
                if store[e] and not (split == "style" and e != "ANY"):
                    pickle.dump(dict(event=e, target=target, split=split, model=vname, runs=store[e], importances=[],
                                     train_s=fit_s / runs, infer_ms=1000 * inf_s / n_inf),
                                open(os.path.join(SCORES, f"{e}__{key}.pkl"), "wb"))
