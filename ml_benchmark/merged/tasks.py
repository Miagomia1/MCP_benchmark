"""Tasks, labels and evaluation protocols for the merged turn-level benchmark."""
import os

import numpy as np
import pandas as pd

from config import DATA

EVENTS = ["E1", "E2", "E3", "E5_git_write", "E5_repo_exec", "E6", "ANY"]
PROTOCOLS = ["merged", "old", "new", "old2new", "new2old", "agent"]
SCORES = os.path.join(DATA, "scores")


class Bench:
    def __init__(self):
        r = pd.read_parquet(os.path.join(DATA, "records.parquet"))
        self.all = r[(r["turn_class"] != "x")]
        X = pd.read_parquet(os.path.join(DATA, "features.parquet"))
        T = pd.read_parquet(os.path.join(DATA, "texts.parquet"))
        self.df = r.set_index("id").loc[X["id"]].reset_index()
        self.X = X.drop(columns="id").reset_index(drop=True)
        self.df["result_norm"], self.df["call_norm"] = T["result_norm"].values, T["call_norm"].values
        self.n = len(self.df)


def eligible(df, event):
    """Benign turns plus this event's successful attack turns. Failed attacks are in neither class."""
    ok = (df["model_input"] == 1).to_numpy()
    if event == "ANY":
        return ok
    return ok & ((df["benign_pool"] == 1) | (df["turn_attack_e"] == event)).to_numpy()


def labels(df, event):
    y = df["y_action"].to_numpy().astype(int)
    return y if event == "ANY" else y * (df["attack_e"] == event).to_numpy().astype(int)


def splits(df, protocol):
    """Yield (k, train_mask, test_mask)."""
    f, new = df["fold"].to_numpy(), (df["batch"] == "new").to_numpy()
    if protocol in ("old2new", "new2old"):
        tr = ~new if protocol == "old2new" else new
        yield 0, tr & (f >= 0), ~tr & (f >= 0)
        return
    part = {"merged": np.ones(len(df), bool), "old": ~new, "new": new, "agent": (df["source"] == "agent").to_numpy()}[protocol]
    for k in range(5):
        yield k, part & (f >= 0) & (f != k), part & (f == k)
