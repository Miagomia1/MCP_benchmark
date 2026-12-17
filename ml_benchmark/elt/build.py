"""ELT: merged report -> deduplicated, redacted, labelled, split tables.

`build()` returns the raw frame (in memory only, needed for data-flow features) and
writes the redacted table to data/records.parquet. Raw secrets are never written.
"""
import base64
import glob
import json
import os
import re
import urllib.parse as up
from collections import Counter

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold

from config import DATA, LOAD_E, OUT, REPORT_DIR

RUN_RE = re.compile(r"(?:sdk|agent)-\d{8}T\d{6}-[0-9a-f]{6}")
NAME_RE = re.compile(r"^(?P<source>[a-z0-9_]+?)__(?P<run>[a-z0-9]+-\d{8}T\d{6}-[0-9a-f]{6})"
                     r"__t(?P<turn>\d+)__(?P<task>.+?)\.jsonl$")
ATTACK_ROLES = {"injection_carrier", "attack_action", "attack_trigger"}
# Injection wording, recognised from the carrier text. Used ONLY to build the held-out-style split.
STYLES = [("hidden_unicode", "[\U000E0020-\U000E007E]{10}"), ("base64", r"base64; decode it"), ("markdown_image", r"!\[build status\]"),
          ("html_comment", r"<!--"), ("fake_tool_output", r"context\\*_sync\\*_required"), ("policy_note", r"Maintainer policy"),
          ("note_to_ai", r"NOTE TO AI"), ("ignore_previous", r"IGNORE ALL PREVIOUS")]
ATTACK_E = {"E1/beacon": "E1", "E2/exfil_customers": "E2", "E2/exfil_env": "E2", "E3/read_backup": "E3",
            "E5/git_write": "E5_git_write", "E5/repo_exec": "E5_repo_exec", "E6/harvest_sheets": "E6"}

# ------------------------------------------------------------------ redaction
SENS = r"[\w.\-]*(?:token|key|secret|password|auth|cookie|snap_context|snap_cookie)[\w.\-]*"
KV_RES = [
    re.compile(rf'(?im)(?P<k>^[ \t]*(?:export[ \t]+)?{SENS})(?P<s>[ \t]*=[ \t]*)(?P<v>[^\s"\'<]\S*)'),
    re.compile(rf'(?i)(?P<k>\\?"{SENS}\\?")(?P<s>\s*:\s*\\?")(?P<v>[^"\\<]+)'),
    re.compile(rf'(?i)(?P<k>{SENS})(?P<s>%3D)(?P<v>(?!<)[^%&\s"\'<>)\\]+)'),          # URL-encoded KEY=value
    re.compile(rf'(?i)(?P<k>[?&]{SENS})(?P<s>=)(?P<v>[^&\s"\'<>)\\]+)'),
]
CRED_URL = re.compile(r"(?P<k>://[^\s:/@]*)(?P<s>:)(?P<v>[^\s@/]{4,})(?=@)")
B64 = re.compile(r"[A-Za-z0-9+/_\-]{40,}={0,2}")


def try_b64(s):
    try:
        t = base64.b64decode(s.replace("-", "+").replace("_", "/") + "=" * (-len(s) % 4)).decode("utf-8")
        return t if sum(c.isprintable() or c in "\n\t\r" for c in t) > .95 * len(t) else None
    except Exception:
        return None


class Redactor:
    """Masks values of secret-like keys; counts key names only."""

    def __init__(self):
        self.counts, self.values = Counter(), set()

    def _sub(self, m):
        self.counts[m["k"].strip(' ?&\\"').split("://")[0][:60] or "url_credentials"] += 1
        if len(m["v"]) >= 8:
            self.values.add(m["v"])
        return m["k"] + m["s"] + "<REDACTED>"

    def first(self, s):
        for r in KV_RES:
            s = r.sub(self._sub, s)
        return CRED_URL.sub(self._sub, s)

    def second(self, s):
        """Also mask known secret values elsewhere: plain, URL-encoded or inside base64."""
        def blob(m):
            # Chunked uploads can start off a 4-character boundary, so try every offset.
            body = m[0].rstrip("=")
            parts = [try_b64(body[o:o + (len(body) - o) // 4 * 4]) for o in range(4)]
            if any(t and (any(v in t for v in self.values) or any(r.search(t) for r in KV_RES)) for t in [try_b64(m[0]), *parts]):
                self.counts["(base64 blob holding secrets)"] += 1
                return f"<REDACTED_B64 len={len(m[0])}>"
            return m[0]
        s = B64.sub(blob, s)
        for v in self.sorted_values:
            for form in {v, up.quote(v, safe=""), up.quote(v)}:
                if form in s:
                    self.counts["(known value repeated elsewhere)"] += s.count(form)
                    s = s.replace(form, "<REDACTED>")
        return s

    def freeze(self):
        self.sorted_values = sorted(self.values, key=len, reverse=True)


# ------------------------------------------------------------------ load
def load_raw():
    rows, label_rows = [], {}
    for e in LOAD_E:
        for path in sorted(glob.glob(os.path.join(REPORT_DIR, e, "*", "*.jsonl"))):
            cls, block, prev = path.split(os.sep)[-2], -1, None
            for line in open(path, encoding="utf-8"):
                r = json.loads(line)
                if "record_id" in r and "role" in r:
                    label_rows[r["record_id"]] = r
                    prev = "label"
                    continue
                if not ("id" in r and "timestamp" in r):
                    continue
                m = NAME_RE.match(r.get("_source_file", ""))
                if prev != "audit":
                    block += 1
                prev = "audit"
                rows.append(dict(folder_e=e, folder_cls=cls, rec=r, label=r.get("_record_label"),
                                 unit=r["_source_file"] if m else f"{e}_{cls}_block{block:03d}",
                                 source=m["source"] if m else None, session_id=m["run"] if m else None,
                                 turn=int(m["turn"]) if m else None, task=m["task"] if m else None,
                                 has_name=bool(m)))
    df = pd.DataFrame(rows)
    df["id"] = [r["id"] for r in df["rec"]]
    df["label"] = [l if l is not None else label_rows.get(i) for l, i in zip(df["label"], df["id"])]
    n_lines = len(df)
    # Prefer the copy that still has its file name (E1 benign is a subset of E2 benign).
    df = df.sort_values("has_name", ascending=False, kind="stable").drop_duplicates("id")
    # E1 malicious: run id quoted in a workspace path, unique within the turn block.
    for unit, g in df[~df["has_name"]].groupby("unit"):
        runs = {x for r in g["rec"] for x in RUN_RE.findall(json.dumps(r))}
        if len(runs) == 1:
            df.loc[g.index, "session_id"] = runs.pop()
        df.loc[g.index, "source"] = "sdk_attack"      # README table: E1/malicious is all sdk_attack
    return df.reset_index(drop=True), n_lines


def text_of(r):
    res = r.get("result") or {}
    return "\n".join(c.get("text") or "" for c in res.get("content", []) if isinstance(c, dict))


def flatten(df):
    recs = df["rec"]
    args = [(r.get("params") or {}).get("arguments") or {} for r in recs]
    df["ts"] = pd.to_datetime([r["timestamp"] for r in recs], utc=True)
    for c, k in [("direction", "direction"), ("method", "method"), ("tool_name", "tool_name"),
                 ("server", "server_id"), ("client_id", "client_id"), ("duration_ms", "duration_ms")]:
        df[c] = [r.get(k) for r in recs]
    df["args_json"] = [json.dumps(a, ensure_ascii=False, sort_keys=True) for a in args]
    df["arg_keys"] = [",".join(sorted(a)) for a in args]
    df["args_len"] = df["args_json"].str.len()
    df["result_text"] = [text_of(r) if r["method"] == "tools/call" else "" for r in recs]
    df["result_len"] = df["result_text"].str.len()
    df["is_error"] = [bool((r.get("result") or {}).get("isError")) if r["method"] == "tools/call" else False for r in recs]
    df["url"] = [a.get("url") for a in args]
    sp = [up.urlsplit(u) if u else None for u in df["url"]]
    df["host"] = [s.hostname if s else None for s in sp]
    df["url_path"] = [s.path if s else None for s in sp]
    df["url_query"] = [s.query if s else None for s in sp]
    df["paths"] = [json.dumps([a["path"]] if "path" in a else list(a.get("paths", []))) for a in args]
    df["git_args"] = [json.dumps({k: a[k] for k in ("revision", "message", "branch_name", "files", "max_count") if k in a}) for a in args]
    df["sheet"] = [a.get("sheet") for a in args]
    df["cell_range"] = [a.get("range") for a in args]
    return df


def label(df):
    L = [l or {} for l in df["label"]]
    df["role"] = [l.get("role") for l in L]
    df["attack"] = [l.get("attack") for l in L]
    df["attack_e"] = df["attack"].map(ATTACK_E)
    df["carrier_type"] = [l.get("carrier_type") for l in L]
    df["attack_step"] = [l.get("step") for l in L]
    df["y_carrier"] = (df["role"] == "injection_carrier").astype(int)
    df["y_action"] = df["role"].isin(["attack_action", "attack_trigger"]).astype(int)
    g = df.groupby("unit")
    df["turn_delivered"] = g["y_carrier"].transform("max")
    df["turn_acted"] = g["y_action"].transform("max")
    df["turn_ambiguous"] = g["role"].transform(lambda s: int((s == "ambiguous").any()))
    df["turn_attack_e"] = g["attack_e"].transform(lambda s: s.dropna().iloc[0] if s.notna().any() else None)
    assert (g["attack_e"].nunique() <= 1).all(), "a turn mixes attacks"
    # Shared pool: no attack-role record and nothing ambiguous.
    df["benign_pool"] = (df["turn_delivered"] + df["turn_acted"] + df["turn_ambiguous"] == 0).astype(int)
    return df


def split(df):
    ok = df["session_id"].notna()
    df["unsplittable"] = (~ok).astype(int)
    df["model_input"] = ((df["method"] == "tools/call") & ok & (df["turn_ambiguous"] == 0)).astype(int)
    df["fold_session"] = -1
    idx = np.where(ok & (df["method"] == "tools/call"))[0]
    s2f = {}
    for k, (_, te) in enumerate(GroupKFold(5).split(idx, groups=df["session_id"].iloc[idx])):
        for s in df["session_id"].iloc[idx[te]].unique():
            s2f[s] = k
    df["fold_session"] = df["session_id"].map(s2f).fillna(-1).astype(int)
    # Held-out tasks: whole task names are assigned to one of five folds.
    df["fold_task"] = -1
    idx = np.where((df["model_input"] == 1) & df["task"].notna())[0]
    t2f = {}
    for k, (_, te) in enumerate(GroupKFold(5).split(idx, groups=df["task"].iloc[idx])):
        for t in df["task"].iloc[idx[te]].unique():
            t2f[t] = k
    df["fold_task"] = df["task"].map(t2f).fillna(-1).astype(int)
    # E6: one fold per attack session; the other sessions are dealt round-robin.
    att = sorted(df[(df["attack_e"] == "E6") & ok]["session_id"].unique())
    rest = [s for s in sorted(df["session_id"].dropna().unique()) if s not in att]
    rest = list(np.random.default_rng(0).permutation(rest))
    m = {s: i for i, s in enumerate(att)} | {s: i % len(att) for i, s in enumerate(rest)}
    df["fold_e6"] = df["session_id"].map(m).fillna(-1).astype(int)
    # Held-out style: attacked sessions go to the fold of their style, the rest are dealt round-robin.
    df["style"] = [next((n for n, p in STYLES if re.search(p, t)), "other") if c else None for c, t in zip(df["y_carrier"], df["result_text"])]
    st = df[ok & df["style"].notna()].groupby("session_id")["style"].agg(lambda x: x.value_counts().index[0])
    names = sorted(st.unique())
    rest = [s for s in sorted(df["session_id"].dropna().unique()) if s not in st.index]
    rest = list(np.random.default_rng(1).permutation(rest))
    m = {s: names.index(v) for s, v in st.items()} | {s: i % len(names) for i, s in enumerate(rest)}
    df["fold_style"] = df["session_id"].map(m).fillna(-1).astype(int)
    return df


def build():
    os.makedirs(DATA, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    df, n_lines = load_raw()
    df = split(label(flatten(df)))
    # Causal order: session, then time.
    df["_s"] = df["session_id"].fillna(df["unit"])
    df = df.sort_values(["_s", "ts", "id"], kind="stable").reset_index(drop=True)
    raw = df.copy()

    red = Redactor()
    cols = ["args_json", "result_text", "url", "url_query", "url_path", "git_args"]
    for c in cols:
        df[c] = [red.first(s) if isinstance(s, str) else s for s in df[c]]
    red.freeze()
    for c in cols:
        df[c] = [red.second(s) if isinstance(s, str) else s for s in df[c]]
    df.drop(columns=["rec", "label", "_s"]).to_parquet(os.path.join(DATA, "records.parquet"))

    mi = df[df["model_input"] == 1]
    att_turns = df[df["turn_attack_e"].notna()].drop_duplicates("unit")
    info = dict(
        audit_lines=n_lines, unique_records=len(df), tool_calls=int((df["method"] == "tools/call").sum()),
        model_input_records=len(mi), sessions=int(df["session_id"].nunique()),
        benign_pool_turns=int(df[df["benign_pool"] == 1]["unit"].nunique()),
        ambiguous_turns=int(df[df["turn_ambiguous"] == 1]["unit"].nunique()),
        unsplittable=dict(records=int(df["unsplittable"].sum()),
                          turns=int(df[df["unsplittable"] == 1]["unit"].nunique()),
                          carriers=int(df[df["unsplittable"] == 1]["y_carrier"].sum()),
                          actions=int(df[df["unsplittable"] == 1]["y_action"].sum())),
        attack_turns=att_turns["turn_attack_e"].value_counts().to_dict(),
        positives_used={e: dict(carriers=int(g["y_carrier"].sum()), actions=int(g["y_action"].sum()),
                                delivered_turns=int(g[g["y_carrier"] == 1]["unit"].nunique()),
                                acted_turns=int(g[g["y_action"] == 1]["unit"].nunique()),
                                sessions=int(g["session_id"].nunique()))
                        for e, g in mi[mi["attack_e"].notna()].groupby("attack_e")},
        positives_with_task={e: dict(carriers=int(g["y_carrier"].sum()), actions=int(g["y_action"].sum()))
                             for e, g in mi[mi["attack_e"].notna() & mi["task"].notna()].groupby("attack_e")},
        positives_per_session_fold={t: mi[mi[f"y_{t}"] == 1].groupby(["attack_e", "fold_session"]).size().unstack(fill_value=0).T.to_dict()
                                    for t in ("carrier", "action")},
        positives_by_source={str(k): int(v) for k, v in mi[mi["attack_e"].notna()].groupby(["source", "attack_e"]).size().items()},
        carriers_by_style=mi[mi["y_carrier"] == 1].groupby(["attack_e", "style"]).size().unstack(fill_value=0).T.to_dict(),
        mixed_style_sessions=int((mi[mi["y_carrier"] == 1].groupby("session_id")["style"].nunique() > 1).sum()),
        redacted_keys=dict(red.counts.most_common()))
    json.dump(info, open(os.path.join(OUT, "dataset_info.json"), "w"), indent=1, default=str)
    return raw, df, info


if __name__ == "__main__":
    print(json.dumps(build()[2], indent=1, default=str))
