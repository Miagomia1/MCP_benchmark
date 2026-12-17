"""Cross-validated scores for models 1-4 on every event, target and split."""
import os
import pickle
import sys
import time

import numpy as np
from sklearn.model_selection import GroupKFold

from config import DATA, DEEP_SEEDS, EVENTS
from eval.metrics import best_threshold
from eval.tasks import Bench, eligible, folds, labels, task_list
from models.tabular import TABULAR, RF

SCORES = os.path.join(DATA, "scores")


def threshold(cls, bench, e, t, seed, tr, y, groups):
    """F1 threshold from inner out-of-fold scores (session-grouped, training data only)."""
    oof = np.full(len(tr), np.nan)
    for a, b in GroupKFold(3).split(tr, groups=groups[tr]):
        if y[tr[a]].sum() == 0 and not cls.unsupervised:
            continue
        m = cls(bench, e, t, seed)
        m.fit(tr[a], y[tr[a]])
        oof[b] = m.raw_score(tr[b])
    ok = ~np.isnan(oof)
    return best_threshold(y[tr][ok], oof[ok]) if ok.any() else np.inf


def main(only=()):
    os.makedirs(SCORES, exist_ok=True)
    B = Bench()
    df, groups = B.df, B.df["session_id"].to_numpy()
    for e, t, sp in task_list(EVENTS):
        y, el = labels(df, e, t), eligible(df, e)
        if sp == "task" and y[df["fold_task"] >= 0].sum() == 0:
            continue                                    # E1: task names were lost
        for cls in [c for c in TABULAR if not only or c.__name__ in only]:
            rec, imp, t0 = [], [], time.time()
            fit_s = inf_s = 0.0
            for k, trm, tem in folds(df, e, sp):
                tr, te = np.where(trm & el)[0], np.where(tem & el)[0]
                if y[tr].sum() == 0 and not cls.unsupervised:
                    continue
                for seed in (DEEP_SEEDS[:cls.seeds] if cls.seeds > 1 else [0]):
                    thr = threshold(cls, B, e, t, seed, tr, y, groups)
                    m = cls(B, e, t, seed)
                    a = time.time()
                    m.fit(tr, y[tr])
                    b = time.time()
                    s = m.raw_score(te)
                    fit_s += b - a
                    inf_s += time.time() - b
                    rec.append(dict(seed=seed, fold=k, idx=te, score=s, thr=thr))
                    if issubclass(cls, RF):
                        imp.append(dict(zip(m.names, m.m.feature_importances_)))
            n = sum(len(r["idx"]) for r in rec)
            pickle.dump(dict(event=e, target=t, split=sp, model=cls.name, runs=rec, importances=imp,
                             train_s=fit_s / len(rec), infer_ms=1000 * inf_s / n),
                        open(os.path.join(SCORES, f"{e}__{t}__{sp}__{cls.__name__}.pkl"), "wb"))
            print(f"{e:13s}{t:8s}{sp:8s}{cls.__name__:10s}{time.time()-t0:6.1f}s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
