"""Models 1-4: LR + TF-IDF, random forest / LightGBM, isolation forest, autoencoder."""
import difflib
import warnings

import lightgbm as lgb
import numpy as np
import pandas as pd
import scipy.sparse as sp
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.feature_extraction.text import HashingVectorizer, TfidfTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler

from features.build import PROV_COLS, event_columns
from models.base import Model

warnings.filterwarnings("ignore")
_hash_cache = {}


def hashed(bench, col):
    """Stateless character 3-5-gram counts (hashing has no fitted vocabulary)."""
    if col not in _hash_cache:
        hv = HashingVectorizer(analyzer="char", ngram_range=(3, 5), n_features=2 ** 18, norm=None, alternate_sign=False, lowercase=True)
        u, inv = np.unique(bench.df[col].to_numpy().astype(str), return_inverse=True)
        _hash_cache[col] = (hv.transform(u).tocsr(), inv)
    return _hash_cache[col]


class LRTfidf(Model):
    name = "LR + TF-IDF"

    def _rows(self, idx):
        M, inv = hashed(self.b, "result_norm" if self.target == "carrier" else "call_norm")
        return M, inv[idx]

    def fit(self, idx, y):
        M, r = self._rows(idx)
        g = pd.DataFrame({"r": r, "y": y}).value_counts().reset_index(name="n")      # identical texts -> weight
        self.tf = TfidfTransformer(sublinear_tf=True).fit(M[g["r"]])
        w = g["n"].to_numpy(float)
        w *= np.where(g["y"] == 1, len(y) / (2 * max(y.sum(), 1)), len(y) / (2 * max((1 - y).sum(), 1)))
        self.m = LogisticRegression(C=10, max_iter=500, solver="liblinear", random_state=0).fit(self.tf.transform(M[g["r"]]), g["y"], sample_weight=w)

    def raw_score(self, idx):
        M, r = self._rows(idx)
        u, inv = np.unique(r, return_inverse=True)
        return self.m.decision_function(self.tf.transform(M[u]))[inv]


class ToolOnly(Model):
    """Baseline: tool name only. Shows how far tool choice alone separates the classes."""
    name = "Tool name only (baseline)"

    def _x(self, idx):
        return self.b.X[[c for c in self.b.X if c.startswith("f_tool=")]].to_numpy(float)[idx]

    def fit(self, idx, y):
        self.m = LogisticRegression(class_weight="balanced", max_iter=500).fit(self._x(idx), y)

    def raw_score(self, idx):
        return self.m.decision_function(self._x(idx))


class Features(Model):
    """Adds the one fold-fitted feature (distance to hosts seen in benign training fetches)."""
    drop_prov = False

    def prepare(self, idx, y):
        h = self.b.df["host"].to_numpy()
        ben = self.b.df["benign_pool"].to_numpy() == 1
        self.known = sorted({h[i] for i in idx if ben[i] and h[i]})
        self.cols = [c for c in event_columns(list(self.b.X), self.event, self.target)
                     if not (self.drop_prov and (c[2:] in PROV_COLS or c.startswith(("f_prev_", "f_turnmax_"))))]
        self.use_host = self.event in ("E1", "E2", "ANY") and self.target == "action"

    def x(self, idx):
        A = self.b.X[self.cols].to_numpy(float)[idx]
        if self.use_host:
            hosts = self.b.df["host"].to_numpy()[idx]
            uniq = {h: 1 - max((difflib.SequenceMatcher(None, h, k).ratio() for k in self.known), default=0) if h else 0 for h in set(hosts)}
            A = np.column_stack([A, [uniq[h] for h in hosts]])
        return A

    @property
    def names(self):
        return self.cols + (["fold_host_distance"] if self.use_host else [])


class RF(Features):
    name = "Random forest"

    def fit(self, idx, y):
        self.prepare(idx, y)
        self.m = RandomForestClassifier(300, min_samples_leaf=2, class_weight="balanced_subsample", n_jobs=-1, random_state=0).fit(self.x(idx), y)

    def raw_score(self, idx):
        return self.m.predict_proba(self.x(idx))[:, 1]


class RFNoProv(RF):
    name = "Random forest, no provenance features"
    drop_prov = True


class RFNoPos(RF):
    """Ablation for a testbed artefact: legitimate sensitive reads always sit at the same
    positions in a turn, so position, timing and length can stand in for the attack."""
    name = "Random forest, no position, timing or length features"
    drop = {"f_log_dt", "f_calls_in_turn", "f_calls_in_session", "f_args_len", "f_prev_result_len", "own_result_len"}

    def prepare(self, idx, y):
        super().prepare(idx, y)
        self.cols = [c for c in self.cols if c not in self.drop]


class LGBM(Features):
    name = "LightGBM"

    def fit(self, idx, y):
        self.prepare(idx, y)
        self.m = lgb.LGBMClassifier(n_estimators=150, num_leaves=15, learning_rate=.05, min_child_samples=5, subsample=.8, subsample_freq=1,
                                    colsample_bytree=.8, scale_pos_weight=min((1 - y).sum() / max(y.sum(), 1), 50), random_state=0,
                                    n_jobs=4, verbose=-1).fit(self.x(idx), y)

    def raw_score(self, idx):
        return self.m.predict_proba(self.x(idx))[:, 1]


class IForest(Features):
    name, unsupervised = "Isolation forest", True

    def fit(self, idx, y):
        idx = idx[y == 0]
        self.prepare(idx, y)
        self.m = IsolationForest(n_estimators=300, random_state=0, n_jobs=-1).fit(self.x(idx))
        s = -self.m.score_samples(self.x(idx))
        self.mu, self.sd = s.mean(), s.std() + 1e-9

    def raw_score(self, idx):
        return (-self.m.score_samples(self.x(idx)) - self.mu) / self.sd


class AutoEnc(Features):
    name, unsupervised, seeds = "Autoencoder", True, 5

    def fit(self, idx, y):
        # scikit-learn MLP trained to reproduce its input: torch and LightGBM cannot share a
        # process on macOS (two OpenMP runtimes), and a small MLP does not need torch.
        idx = idx[y == 0]
        self.prepare(idx, y)
        A = self.x(idx)
        self.sc = StandardScaler().fit(A)
        Z = np.clip(self.sc.transform(A), -8, 8)
        self.net = MLPRegressor((32, 8, 32), activation="relu", learning_rate_init=3e-3, alpha=1e-5, batch_size=128,
                                max_iter=40, tol=0, n_iter_no_change=40, random_state=self.seed).fit(Z, Z)
        s = self._err(idx)
        self.mu, self.sd = s.mean(), s.std() + 1e-9

    def _err(self, idx):
        Z = np.clip(self.sc.transform(self.x(idx)), -8, 8)
        return np.log1p(((self.net.predict(Z) - Z) ** 2).mean(1))

    def raw_score(self, idx):
        return (self._err(idx) - self.mu) / self.sd


TABULAR = [ToolOnly, LRTfidf, RF, RFNoProv, RFNoPos, LGBM, IForest, AutoEnc]
