"""Common interface: fit(idx, y, groups) then score(idx) -> {record_id: score}."""
import numpy as np


class Model:
    name, seeds, unsupervised = "base", 1, False

    def __init__(self, bench, event, target, seed=0):
        self.b, self.event, self.target, self.seed = bench, event, target, seed

    def fit(self, idx, y):
        raise NotImplementedError

    def raw_score(self, idx):
        raise NotImplementedError

    def score(self, idx):
        return dict(zip(self.b.df["id"].to_numpy()[idx], np.asarray(self.raw_score(idx), float)))
