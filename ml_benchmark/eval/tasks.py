"""Task definitions: which records, labels and folds belong to (event, target, split)."""
import os

import numpy as np
import pandas as pd

from config import DATA


class Bench:
    """Model-input records with features and texts, in causal order."""

    def __init__(self):
        r = pd.read_parquet(os.path.join(DATA, "records.parquet"))
        self.all = r
        X = pd.read_parquet(os.path.join(DATA, "features.parquet"))
        T = pd.read_parquet(os.path.join(DATA, "texts.parquet"))
        self.df = r.set_index("id").loc[X["id"]].reset_index()
        self.X = X.drop(columns="id").reset_index(drop=True)
        self.df["result_norm"], self.df["call_norm"] = T["result_norm"].values, T["call_norm"].values
        self.n = len(self.df)


def eligible(df, event):
    """Shared benign pool plus turns attacked by this event (other events' turns are left out)."""
    if event == "ANY":
        return np.ones(len(df), bool)
    return (df["turn_attack_e"].isna() | (df["turn_attack_e"] == event)).to_numpy()


def labels(df, event, target):
    y = df[f"y_{target}"].to_numpy().astype(int)
    return y if event == "ANY" else y * (df["attack_e"] == event).to_numpy().astype(int)


def folds(df, event, split):
    """Yield (k, train_mask, test_mask) before the event filter."""
    if split == "style":
        f = df["fold_style"].to_numpy()
        for k in sorted(set(f[f >= 0])):
            yield k, (f >= 0) & (f != k), f == k
    elif split == "session":
        f = df["fold_e6" if event == "E6" else "fold_session"].to_numpy()
        for k in sorted(set(f[f >= 0])):
            yield k, (f >= 0) & (f != k), f == k
    else:
        f = df["fold_task"].to_numpy()
        pos = df["turn_attack_e"].notna().to_numpy()
        for k in sorted(set(f[f >= 0])):
            te = f == k
            # Attacked test sessions never contribute training rows (same planted text).
            bad = set(df["session_id"][te & pos])
            yield k, (f >= 0) & ~te & ~df["session_id"].isin(bad).to_numpy(), te


def task_list(events, splits=("session", "task")):
    """All (event, target, split) combinations, plus the pooled held-out-style carrier task."""
    from config import NO_CARRIER, TARGETS
    out = [(e, t, s) for e in events for t in TARGETS for s in splits if not (t == "carrier" and e in NO_CARRIER)]
    return out + [("ANY", "carrier", "style")]
