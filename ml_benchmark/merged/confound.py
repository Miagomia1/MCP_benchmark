"""Batch-confound checks: crosstab, batch-only classifier, and predicting the batch from features."""
import json
import os

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import average_precision_score, roc_auc_score

from config import OUT
from merged.tasks import EVENTS, Bench, eligible
from models.tabular import RF, LRTfidf, RFNoPos


def batch_auc(B, cls, rows, y):
    """Grouped out-of-fold prediction of `batch` from a model's own inputs, averaged per turn."""
    f, p = B.df["fold"].to_numpy(), np.full(B.n, np.nan)
    for k in range(5):
        tr, te = rows[f[rows] != k], rows[f[rows] == k]
        m = cls(B, "ANY", "action", 0)
        m.fit(tr, y[tr])
        p[te] = m.raw_score(te)
    t = pd.DataFrame({"u": B.df["unit"].to_numpy()[rows], "p": p[rows], "y": y[rows]}).groupby("u").agg(p=("p", "mean"), y=("y", "first"))
    return dict(roc=roc_auc_score(t["y"], t["p"]), pr=average_precision_score(t["y"], t["p"]), base=float(t["y"].mean()), n=len(t))


def main():
    B = Bench()
    out = dict(crosstab=[], batch_only=[], predict_batch=[])
    for e in EVENTS:
        t = B.df[eligible(B.df, e)].drop_duplicates("unit")
        y, new = (t["turn_class"] == "malicious").to_numpy().astype(int), (t["batch"] == "new").to_numpy().astype(int)
        out["crosstab"].append(dict(event=e, benign_old=int(((y == 0) & (new == 0)).sum()), benign_new=int(((y == 0) & (new == 1)).sum()),
                                    malicious_old=int(((y == 1) & (new == 0)).sum()), malicious_new=int(((y == 1) & (new == 1)).sum())))
        # One binary input: the fitted score is the malicious share of each batch, so ranking = batch.
        s = np.where(new == 1, y[new == 1].mean(), y[new == 0].mean())
        out["batch_only"].append(dict(event=e, pr=average_precision_score(y, s), roc=roc_auc_score(y, s), base=float(y.mean())))
    yb = (B.df["batch"] == "new").to_numpy().astype(int)
    ok = eligible(B.df, "ANY")
    for nm, rows in (("benign turns only", np.where(ok & (B.df["benign_pool"] == 1))[0]),
                     ("benign agent turns only (same client)", np.where(ok & (B.df["benign_pool"] == 1) & (B.df["source"] == "agent"))[0]), ("all turns", np.where(ok)[0])):
        for cls in (RFNoPos, RF, LRTfidf):
            out["predict_batch"].append(dict(turns=nm, inputs={"RFNoPos": "headline features", "RF": "all features", "LRTfidf": "call text (TF-IDF)"}[cls.__name__], **batch_auc(B, cls, rows, yb)))
    json.dump(out, open(os.path.join(OUT, "confound.json"), "w"), indent=1)
    print(json.dumps(out, indent=0))


if __name__ == "__main__":
    main()
