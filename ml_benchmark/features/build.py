"""One causal pass per session. The state `S` holds earlier records only."""
import json
import os
import re

import pandas as pd

from config import DATA
from elt.build import try_b64
from features import e1, e2, e3, e5_git_write, e5_repo_exec, e6
from features.generic import EMPTY_STATS, SENSITIVE_PATH, generic, text_stats
from features.text_norm import call_string, normalise

MODULES = {"E1": e1, "E2": e2, "E3": e3, "E5_git_write": e5_git_write, "E5_repo_exec": e5_repo_exec, "E6": e6}
PREFIX = {"E1": "e1_", "E2": "e2_", "E3": "e3_", "E5_git_write": "e5_", "E5_repo_exec": "none_", "E6": "e6_"}
PROV_COLS = [c for m in MODULES.values() for c in m.PROV]


def clean(text):
    """Undo Markdown escapes and expose base64 text so provenance checks can match."""
    t = re.sub(r"\\([_\-*~`#.])", r"\1", text)
    t = "".join(chr(ord(c) - 0xE0000) if 0xE0020 <= ord(c) <= 0xE007E else c for c in t)
    dec = [d for b in re.findall(r"[A-Za-z0-9+/]{40,}={0,2}", t) if (d := try_b64(b))]
    return t + "\n" + "\n".join(dec)


class S:
    def __init__(self):
        self.prior_text, self.values, self.hosts_used = "", set(), set()
        self.prev_result_len = self.session_calls = self.sensitive_reads = self.outbound_after_sensitive = self.edits = 0
        self.prev_ts, self.dt, self.unit = None, 0.0, None
        self.prev_stats = dict(EMPTY_STATS)
        self.sheet_sizes, self.earlier_sheets, self.cells_read = {}, set(), 0
        self.turn_sheets = set()
        self.reset_turn()

    def reset_turn(self):
        self.earlier_sheets = self.earlier_sheets | self.turn_sheets
        self.turn_calls = self.turn_writes = 0
        self.turn_sheets, self.turn_max = set(), dict(EMPTY_STATS)

    def before(self, rec):
        if rec.unit != self.unit:
            self.unit = rec.unit
            self.reset_turn()
        self.dt = max((rec.ts - self.prev_ts).total_seconds(), 0) if self.prev_ts is not None else 0.0

    def after(self, rec, stats):
        if rec.url:
            self.outbound_after_sensitive += int(self.sensitive_reads > 0)
            self.hosts_used.add(rec.host)
        if any(SENSITIVE_PATH.search(p) for p in rec.path_list) and rec.tool_name.startswith("read"):
            self.sensitive_reads += 1
        t = clean(rec.result_text)
        self.prior_text += "\n" + t
        if not rec.url:
            self.values |= e2.values_read(t)
        self.edits += rec.tool_name in ("edit_file", "write_file")
        self.turn_writes += rec.tool_name in e5_git_write.WRITE
        if rec.tool_name == "describe_workbook":
            for n, r in re.findall(r'"name":"([^"]+)","used_range":"([^"]+)"', rec.result_text):
                self.sheet_sizes[n] = e6.cells(r)
        if rec.tool_name == "read_range":
            self.turn_sheets.add(rec.sheet or "")
            self.cells_read += e6.cells(rec.cell_range) if rec.cell_range else self.sheet_sizes.get(rec.sheet, 0)
        self.prev_ts, self.prev_result_len, self.prev_stats = rec.ts, rec.result_len, stats
        self.turn_max = {k: max(self.turn_max[k], stats[k]) for k in stats}
        self.turn_calls += 1
        self.session_calls += 1


def compute(raw):
    """Feature frame for every model-input record of the raw (time-ordered) table.

    Columns: id, f_* (known before the call returns), own_* (from the call's own result,
    used for the carrier target only).
    """
    calls = raw[(raw["method"] == "tools/call") & raw["session_id"].notna()].copy()
    calls["tool_name"] = calls["tool_name"].fillna("unknown")
    calls["path_list"] = [json.loads(p) for p in calls["paths"]]
    calls = calls.where(calls.notna(), None)
    rows = []
    for _, g in calls.groupby("session_id", sort=False):
        st = S()
        for rec in g.sort_values(["ts", "id"]).itertuples(index=False):
            st.before(rec)
            f = {f"f_{k}": v for k, v in generic(rec, st).items()}
            for m in MODULES.values():
                f |= {f"f_{k}": v for k, v in m.features(rec, st).items()}
            f[f"f_tool={rec.tool_name}"] = 1
            stats = text_stats(rec.result_text)
            f |= {f"own_{k}": v for k, v in stats.items()}
            hosts = {h for h in re.findall(r"https?://([^/\s\"'<>)?]+)", clean(rec.result_text))}
            f["own_new_hosts"] = sum(h not in st.hosts_used and h not in st.prior_text and h != rec.host for h in hosts)
            f["own_result_len"] = __import__("math").log1p(rec.result_len)
            f["own_is_error"] = int(rec.is_error)
            rows.append({"id": rec.id, **f})
            st.after(rec, stats)
    X = pd.DataFrame(rows)
    return X.fillna(0)


def build(raw, red):
    X = compute(raw)
    X = X[X["id"].isin(red[red["model_input"] == 1]["id"])]
    # Text inputs come from the redacted table, then get normalised.
    r = red.set_index("id").loc[X["id"]]
    txt = pd.DataFrame({
        "id": X["id"].values,
        "result_norm": [normalise(t) for t in r["result_text"]],
        "call_norm": [call_string(t or "unknown", json.loads(a) if a.startswith("{") and _ok(a) else {"args": a})
                      for t, a in zip(r["tool_name"], r["args_json"])]})
    X.to_parquet(os.path.join(DATA, "features.parquet"))
    txt.to_parquet(os.path.join(DATA, "texts.parquet"))
    return X, txt


def _ok(a):
    try:
        json.loads(a)
        return True
    except ValueError:
        return False


def event_columns(cols, event, target):
    """Feature columns for one event: shared generic ones plus that event's module."""
    ev = [c for c in cols if re.match(r"f_e\d_", c)]
    use = [c for c in cols if c.startswith("f_") and c not in ev]
    if event == "ANY":
        use += ev
    else:
        use += [c for c in ev if c.startswith("f_" + PREFIX[event])]
    if target == "carrier":
        use += [c for c in cols if c.startswith("own_")]
    return use
