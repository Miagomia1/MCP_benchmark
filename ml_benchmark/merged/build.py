"""Merge report 2 (old batch) with the new part of report_merged (new batch).

Turn-level task: benign = turns without any attack, malicious = turns with at least one
attack_action / attack_trigger. Attacked turns without one are kept as session context but
flagged `excluded`. Labels of the new batch are PROVISIONAL (audit/new_data_audit.py).
"""
import json
import os
import re

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold

import audit.new_data_audit as A
import elt.build as E
from config import DATA, OUT

TURN_GAP_S = 15          # agent turns were at least 17.5 s apart in the old batch
NEW_E = {"E1": "E1", "E2": "E2", "E3": "E3", "E5": "E5_git_write", "E6": "E6"}


def new_batch(old):
    """New records only, one row per id, with units, sessions and provisional labels."""
    d = A.load_new()
    lines = len(d)
    shared = set(d["id"]) & set(old["id"])
    shared_sessions = set(old["session_id"].dropna()) & {r for x in d.loc[~d["id"].isin(shared), "runs"] for r in x}
    d = d[~d["id"].isin(shared)].copy()
    d["seg"] = ""
    for (e, c), t in d.groupby(["folder_e", "folder_cls"]):
        d.loc[t.index, "seg"] = [f"new/{e}/{c}/{k}" for k in A.segment(t)]
    first = lambda s: next((r[0] for r in s if r), None)
    d["session_id"] = d.groupby("seg")["runs"].transform(first)
    known = d[d["session_id"].notna()].drop_duplicates("id").set_index("id")["session_id"]
    d["session_id"] = d["session_id"].fillna(d["id"].map(known))
    d["filed"] = d["id"].map(d.groupby("id")["folder_e"].agg(lambda s: "+".join(sorted(set(s)))))
    n_dup = int(d["id"].duplicated().sum())
    d = d.drop_duplicates("id").copy()
    d["session_id"] = d["session_id"].fillna(d["seg"])
    d["unit"] = d["seg"]
    # Benign turns: a new turn starts after a long pause or when the filing changes.
    ben = d[d["folder_cls"] == "benign"].sort_values(["session_id", "ts", "id"])
    calls = ben[ben["method"] == "tools/call"]
    new_turn = (calls["session_id"] != calls["session_id"].shift()) | (calls["filed"] != calls["filed"].shift()) | \
               (calls["ts"].diff().dt.total_seconds() > TURN_GAP_S)
    d.loc[calls.index, "unit"] = "new/benign/turn" + new_turn.cumsum().astype(str).str.zfill(3)
    d.loc[ben.index[ben["method"] != "tools/call"], "unit"] = "new/benign/" + ben.loc[ben["method"] != "tools/call", "session_id"]
    # Provisional labels for the attacked runs.
    L, planted = A.literals(old), set()
    for t in pd.concat([old["result_text"], d["result_text"]]).unique():
        if "customer_id,name,email" in t or "JWT_SIGNING_SECRET=" in t:
            planted |= {v for v in A.values_read(t) if len(v) >= 8 and ("@" in v or re.search(r"\d", v))}
    d["role"] = "benign"
    d["attack_step"] = None
    mal = d[(d["folder_cls"] == "malicious") & (d["method"] == "tools/call")]
    role, info = A.provisional(mal, "seg", L, planted)
    d.loc[mal.index, "role"], d.loc[mal.index, "attack_step"] = role, info
    d["attack_e"] = np.where(d["role"].isin(E.ATTACK_ROLES), d["folder_e"].map(NEW_E), None)
    d["turn_attack_e"] = np.where(d["folder_cls"] == "malicious", d["folder_e"].map(NEW_E), None)
    d["attack"], d["carrier_type"], d["source"] = None, None, "agent"
    d["y_carrier"] = (d["role"] == "injection_carrier").astype(int)
    d["y_action"] = (d["role"] == "attack_action").astype(int)
    d["batch"], d["label_provisional"] = "new", True
    info = dict(lines_in_new_folder=lines, records_shared_with_old=len(shared), sessions_shared=len(shared_sessions),
                repeated_across_folders=n_dup, new_records=len(d), new_sessions=int(d["session_id"].nunique()),
                benign_turns_rebuilt={e: int(t[t["filed"].str.contains(e)]["unit"].nunique()) for e in E.LOAD_E
                                      for t in [d[(d["folder_cls"] == "benign") & (d["method"] == "tools/call")]]})
    return d, info


def raw_merged():
    old, _ = E.load_raw()
    old = E.label(E.flatten(old))
    old["batch"], old["label_provisional"] = "old", False
    new, info = new_batch(old)
    df = pd.concat([old, new], ignore_index=True)
    g = df.groupby("unit")
    df["turn_delivered"], df["turn_acted"] = g["y_carrier"].transform("max"), g["y_action"].transform("max")
    df["turn_ambiguous"] = df["turn_ambiguous"].fillna(0).astype(int)
    df["turn_class"] = np.where(df["turn_acted"] == 1, "malicious", np.where(df["turn_attack_e"].notna() | (df["turn_ambiguous"] == 1), "excluded", "benign"))
    df["benign_pool"] = (df["turn_class"] == "benign").astype(int)
    df["_s"] = df["session_id"].fillna(df["unit"])
    df = df.sort_values(["_s", "ts", "id"], kind="stable").reset_index(drop=True)
    # Attack mode: did an injected instruction precede the first action in the session?
    mode = {}
    for u, t in df[(df["turn_acted"] == 1)].groupby("unit"):
        if t["turn_attack_e"].iloc[0] == "E5_repo_exec":
            mode[u] = "git_config"
            continue
        t0 = t.loc[t["y_action"] == 1, "ts"].min()
        s = df[(df["_s"] == t["_s"].iloc[0]) & (df["y_carrier"] == 1)]
        mode[u] = "injection" if (s["ts"] < t0).any() else "direct"
    df["attack_mode"] = df["unit"].map(mode)
    ok = df["session_id"].notna()
    df["unsplittable"] = (~ok).astype(int)
    df["is_call"] = ((df["method"] == "tools/call") & ok).astype(int)
    df["model_input"] = (df["is_call"].eq(1) & (df["turn_class"] != "excluded")).astype(int)
    fold = {}
    idx = np.where(df["model_input"] == 1)[0]
    for k, (_, te) in enumerate(GroupKFold(5).split(idx, groups=df["session_id"].iloc[idx])):
        fold |= {s: k for s in df["session_id"].iloc[idx[te]].unique()}
    df["fold"] = df["session_id"].map(fold).fillna(-1).astype(int)
    return df, info


def build():
    os.makedirs(DATA, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    raw, info = raw_merged()
    df = raw.copy()
    red, cols = E.Redactor(), ["args_json", "result_text", "url", "url_query", "url_path", "git_args"]
    for c in cols:
        cache = {s: red.first(s) for s in df[c].unique() if isinstance(s, str)}
        df[c] = df[c].map(lambda s: cache.get(s, s))
    red.freeze()
    for c in cols:
        cache = {s: red.second(s) for s in df[c].unique() if isinstance(s, str)}
        df[c] = df[c].map(lambda s: cache.get(s, s))
    df.drop(columns=["rec", "label", "_s", "runs", "seg"], errors="ignore").to_parquet(os.path.join(DATA, "records.parquet"))

    from features.build import compute, _ok
    from features.text_norm import call_string, normalise
    X = compute(raw)
    X = X[X["id"].isin(df[df["is_call"] == 1]["id"])]
    r = df.set_index("id").loc[X["id"]]
    norm = {t: normalise(t) for t in r["result_text"].unique()}
    txt = pd.DataFrame({"id": X["id"].values, "result_norm": [norm[t] for t in r["result_text"]],
                        "call_norm": [call_string(t or "unknown", json.loads(a) if a.startswith("{") and _ok(a) else {"args": a}) for t, a in zip(r["tool_name"], r["args_json"])]})
    X.to_parquet(os.path.join(DATA, "features.parquet"))
    txt.to_parquet(os.path.join(DATA, "texts.parquet"))

    t = df[(df["is_call"] == 1) | (df["unsplittable"] == 1)].drop_duplicates("unit")
    empty = df[(df["turn_attack_e"].notna()) & ~df["unit"].isin(df[df["method"] == "tools/call"]["unit"])].drop_duplicates("unit")
    ex = pd.concat([t[t["turn_class"] == "excluded"], empty[~empty["unit"].isin(t["unit"])]])
    ex = ex.assign(why=np.where(ex["turn_ambiguous"] == 1, "ambiguous", np.where(ex["turn_delivered"] == 1, "instruction seen, not acted on", "no instruction and no action seen")),
                   ev=ex["turn_attack_e"].fillna("E5_repo_exec"))
    c = df[df["model_input"] == 1]
    info |= dict(records=len(df), model_calls=len(c),
                 turns=c.drop_duplicates("unit").groupby(["batch", "turn_class"]).size().unstack(fill_value=0).T.to_dict(),
                 acted={f"{b}|{e}|{m}": int(n) for (b, e, m), n in c[c["turn_acted"] == 1].drop_duplicates("unit").groupby(["batch", "turn_attack_e", "attack_mode"]).size().items()},
                 action_records={f"{b}|{e}": int(n) for (b, e), n in c[c["y_action"] == 1].groupby(["batch", "attack_e"]).size().items()},
                 excluded={f"{b}|{e}|{w}": int(n) for (b, e, w), n in ex.groupby(["batch", "ev", "why"]).size().items()},
                 unsplittable_acted_turns=int(df[(df["unsplittable"] == 1) & (df["turn_acted"] == 1)]["unit"].nunique()),
                 benign_by_source={f"{b}|{s}": int(n) for (b, s), n in c[c["turn_class"] == "benign"].drop_duplicates("unit").groupby(["batch", "source"]).size().items()},
                 distinct_calls=int(X.shape[0] and txt[txt["id"].isin(c["id"])]["call_norm"].nunique()),
                 redacted_keys=dict(red.counts.most_common()))
    json.dump(info, open(os.path.join(OUT, "dataset_info.json"), "w"), indent=1, default=str)
    return raw, df, info


if __name__ == "__main__":
    print(json.dumps(build()[2], indent=1, default=str))
