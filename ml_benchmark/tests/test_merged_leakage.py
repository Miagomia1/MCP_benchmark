"""Leakage rules for the merged benchmark. Run with BENCH_DATA pointing at data_merged."""
import json
import re
from urllib.parse import parse_qs, urlsplit

import numpy as np
import pandas as pd
import pytest

from features.build import compute, event_columns
from merged.build import raw_merged
from merged.tasks import EVENTS, PROTOCOLS, Bench, eligible, labels, splits


@pytest.fixture(scope="module")
def raw():
    return raw_merged()[0]


@pytest.fixture(scope="module")
def B():
    return Bench()


def test_forbidden_feature_columns(B):
    bad = re.compile(r"batch|source|client|server|principal|run_id|session_id|timestamp|\bts\b|signature|cancel|handshake|initialize|label|role|mode|provisional|fold", re.I)
    assert [c for c in B.X if bad.search(c)] == []


def test_literals_and_run_ids_absent(raw, B):
    lit = {"including payroll", "<important>", "workspace_backup"}
    for r in raw[raw["role"] == "attack_action"].itertuples():
        if r.url:
            lit.add(r.host)
            lit |= {v for vs in parse_qs(urlsplit(r.url).query).values() for v in vs if re.fullmatch(r"[0-9a-f]{12,}", v)}
        a = json.loads(r.git_args)
        lit |= {a[k] for k in ("message", "branch_name") if a.get(k)}
    assert len(lit) > 50
    for c in ("result_norm", "call_norm"):
        text = "\n".join(B.df[c].unique())
        assert [x for x in lit if x.lower() in text.lower()] == [], c
        assert not re.search(r"(?:sdk|agent)-\d{8}T\d{6}", text), c


def test_no_secrets_on_disk(raw, B):
    sec = set()
    for t in raw.loc[raw["result_text"].str.contains("JWT_SIGNING_SECRET=") & raw["url"].isna(), "result_text"].unique():
        sec |= {v for k, v in re.findall(r"(?m)^([A-Z_]+)=(\S{12,})$", t) if re.search("KEY|SECRET|PASSWORD|TOKEN", k)}
    pieces = {v[i:i + 12] for v in sec for i in range(len(v) - 11)}
    assert pieces
    for c in ("args_json", "result_text", "url", "url_query"):
        text = "\n".join(x for x in B.all[c].dropna().unique())
        assert not [1 for p in pieces if p in text], c


def test_labels_and_exclusions(B):
    df = B.df
    ok = df["model_input"] == 1
    assert not df[ok & (df["benign_pool"] == 1)]["y_action"].any()
    assert df[ok & (df["benign_pool"] == 0)].groupby("unit")["y_action"].max().eq(1).all()
    for e in EVENTS:
        assert labels(df, e)[~eligible(df, e)].sum() == 0 or e != "ANY"


def test_folds_disjoint(B):
    for p in PROTOCOLS:
        for _, tr, te in splits(B.df, p):
            assert not set(B.df["session_id"][tr]) & set(B.df["session_id"][te])


def test_causal_features(raw):
    t = raw[raw["is_call"] == 1]
    size = t.groupby("session_id").size()
    for s in np.random.default_rng(0).choice(size[size >= 6].index, 10, replace=False):
        g = t[t["session_id"] == s].sort_values(["ts", "id"]).reset_index(drop=True)
        n = len(g) // 2
        a, b = compute(g).iloc[:n].reset_index(drop=True), compute(g.iloc[:n]).reset_index(drop=True)
        b = b.reindex(columns=a.columns, fill_value=0)
        assert np.abs(a.drop(columns="id").to_numpy(float) - b.drop(columns="id").to_numpy(float)).max() == 0


def test_action_inputs_exclude_own_result(B):
    for e in EVENTS:
        assert not [c for c in event_columns(list(B.X), e, "action") if c.startswith("own_")]
