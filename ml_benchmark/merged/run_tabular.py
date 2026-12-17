"""Models 1-4 on every event and protocol. Same models and threshold rule as the first benchmark."""
import os
import pickle
import sys
import time

import numpy as np

from config import DEEP_SEEDS
from eval.run_tabular import threshold
from merged.tasks import EVENTS, PROTOCOLS, SCORES, Bench, eligible, labels, splits
from models.tabular import LGBM, RF, AutoEnc, IForest, LRTfidf, RFNoPos, ToolOnly

MODELS = [RFNoPos, LRTfidf, RF, LGBM, IForest, AutoEnc, ToolOnly]


def main():
    os.makedirs(SCORES, exist_ok=True)
    B = Bench()
    groups = B.df["session_id"].to_numpy()
    for e in EVENTS:
        y, el = labels(B.df, e), eligible(B.df, e)
        for pr in PROTOCOLS:
            for cls in MODELS:
                path = os.path.join(SCORES, f"{e}__{pr}__{cls.__name__}.pkl")
                if os.path.exists(path) and "--fresh" not in sys.argv:
                    continue
                rec, imp, t0 = [], [], time.time()
                for k, trm, tem in splits(B.df, pr):
                    tr, te = np.where(trm & el)[0], np.where(tem & el)[0]
                    if not len(te) or len(tr) < 20 or y[tr].sum() == 0 or (y[tr] == 0).sum() < 10:
                        continue
                    for seed in (DEEP_SEEDS if cls.seeds > 1 else [0]):
                        thr = threshold(cls, B, e, "action", seed, tr, y, groups)
                        m = cls(B, e, "action", seed)
                        m.fit(tr, y[tr])
                        rec.append(dict(seed=seed, fold=k, idx=te, score=m.raw_score(te), thr=thr))
                        if issubclass(cls, RF):
                            imp.append(dict(zip(m.names, m.m.feature_importances_)))
                if rec and sum(y[r["idx"]].sum() for r in rec):
                    pickle.dump(dict(event=e, protocol=pr, model=cls.name, runs=rec, importances=imp), open(path, "wb"))
                print(f"{e:13s}{pr:9s}{cls.__name__:9s}{time.time()-t0:6.1f}s", flush=True)


if __name__ == "__main__":
    main()
