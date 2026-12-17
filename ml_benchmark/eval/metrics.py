"""Metrics, operating points and session-level bootstrap intervals."""
import numpy as np
from sklearn.metrics import average_precision_score, precision_recall_curve, roc_auc_score, roc_curve

from config import N_BOOT, SEED

BASE = (0.01, 0.03, 0.10)


def best_threshold(y, s):
    """F1-optimal threshold on inner validation; 99th benign percentile if it has no positives."""
    y, s = np.asarray(y), np.asarray(s)
    if y.sum() == 0:
        return float(np.quantile(s, .99)) + 1e-9
    p, r, t = precision_recall_curve(y, s)
    f = 2 * p * r / np.maximum(p + r, 1e-12)
    i = int(np.argmax(f[:-1]))
    lower = s[s < t[i]]                       # put the cut halfway to the next lower score
    return float((t[i] + lower.max()) / 2) if len(lower) else float(t[i])


def point(y, s, flag):
    """All metrics for one score vector. `flag` = decision at the inner-validation threshold."""
    y, s, flag = np.asarray(y), np.asarray(s, float), np.asarray(flag, bool)
    out = {"pr_auc": np.nan, "roc_auc": np.nan, "f1": np.nan, "fpr90": np.nan, "recall": np.nan, "fpr": np.nan}
    if y.sum() and (y == 0).any():
        out["pr_auc"], out["roc_auc"] = average_precision_score(y, s), roc_auc_score(y, s)
        fpr, tpr, _ = roc_curve(y, s)
        out["fpr90"] = float(fpr[np.argmax(tpr >= .9)])
        tp, fp = (flag & (y == 1)).sum(), (flag & (y == 0)).sum()
        out["f1"] = 2 * tp / (flag.sum() + y.sum())
        out["recall"], out["fpr"] = tp / y.sum(), fp / (y == 0).sum()
    for b in BASE:
        tpb, fpb = out["recall"] * b, out["fpr"] * (1 - b)
        out[f"prec@{int(b*100)}%"] = tpb / (tpb + fpb) if tpb + fpb > 0 else (0.0 if y.sum() else np.nan)
    return out


def evaluate(y, seeds, groups):
    """`seeds` = list of (scores, flags). Returns mean, sd over seeds and a bootstrap 95% CI."""
    pts = [point(y, s, f) for s, f in seeds]
    keys = list(pts[0])
    res = {k: {"mean": float(np.mean([p[k] for p in pts])), "sd": float(np.std([p[k] for p in pts]))} for k in keys}
    rng = np.random.default_rng(SEED)
    groups = np.asarray(groups)
    u, inv = np.unique(groups, return_inverse=True)
    order = np.argsort(inv, kind="stable")
    parts = np.split(order, np.cumsum(np.bincount(inv))[:-1])
    boot = {k: [] for k in keys}
    for _ in range(N_BOOT):
        i = np.concatenate([parts[j] for j in rng.integers(len(u), size=len(u))])
        if y[i].sum() == 0:
            continue
        b = [point(y[i], s[i], f[i]) for s, f in seeds]
        for k in keys:
            boot[k].append(np.mean([x[k] for x in b]))
    for k in keys:
        lo, hi = np.percentile(boot[k], [2.5, 97.5]) if boot[k] else (np.nan, np.nan)
        res[k] |= {"lo": float(lo), "hi": float(hi)}
    return res
