"""Read-only loader for the merged report folder.

Produces one normalised row per log line. Nothing is written to the data folder.

Units
-----
unit  : one source file before merging (one turn, or one E4 run).
        E2-E6: taken from the `_source_file` field.
        E1   : the field is absent, but each original record file is followed by its
               label rows, so every audit->label block is one unit.
"""
import glob
import json
import os
import re

DATA_DIR = "/Users/user/Desktop/report 2"

RUN_RE = re.compile(r"(?:sdk|agent)-\d{8}T\d{6}-[0-9a-f]{6}")
# <source>__<run_id>[__t<n>]__<task or variant>[.collector].jsonl
NAME_RE = re.compile(
    r"^(?P<source>[a-z0-9_]+?)__(?P<run>[a-z0-9]+-\d{8}T\d{6}-[0-9a-f]{6})"
    r"(?:__t(?P<turn>\d+))?__(?P<task>.+?)(?P<coll>\.collector)?\.jsonl$"
)


def line_type(rec):
    """Classify a parsed line by schema."""
    if "id" in rec and "timestamp" in rec:
        return "audit"
    if "record_id" in rec and "role" in rec:
        return "label_row"
    if "ts" in rec and "host" in rec and "body" in rec:
        return "collector"
    if "ts" in rec and "host" in rec and "rpc_method" in rec:
        return "http_access"
    return "unknown"


def data_files():
    out = []
    for root, _, names in os.walk(DATA_DIR):
        out += [os.path.relpath(os.path.join(root, n), DATA_DIR) for n in names]
    return sorted(out)


def load():
    """Return (rows, file_stats)."""
    rows, stats = [], []
    for path in sorted(glob.glob(os.path.join(DATA_DIR, "E*", "*", "*.jsonl"))):
        rel = os.path.relpath(path, DATA_DIR)
        e, cls = rel.split(os.sep)[:2]
        bad = blank = n = 0
        block, prev = -1, None
        with open(path, encoding="utf-8") as fh:
            for lineno, line in enumerate(fh, 1):
                n += 1
                if not line.strip():
                    blank += 1
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    bad += 1
                    continue
                typ = line_type(rec)
                row = dict(E=e, cls=cls, file=rel, lineno=lineno, type=typ, rec=rec,
                           raw=line.rstrip("\n"), source=None, run=None, turn=None, task=None)
                if "_source_file" in rec:
                    m = NAME_RE.match(rec["_source_file"])
                    row.update(source=m["source"], run=m["run"], task=m["task"],
                               turn=int(m["turn"]) if m["turn"] else None)
                    # A browser run has an audit file and a collector file: same unit.
                    row["unit"] = rec["_source_file"].replace(".collector", "")
                    row["label"] = rec["_record_label"]
                else:
                    if typ == "audit" and prev != "audit":
                        block += 1
                    row["unit"] = f"{e}_{cls}_block{block:03d}"
                    row["label"] = None
                prev = typ
                rows.append(row)
        stats.append(dict(file=rel, lines=n, blank=blank, unparsable=bad))

    # Attach the E1 label rows to their audit record.
    e1 = {r["rec"]["record_id"]: r["rec"] for r in rows if r["type"] == "label_row"}
    by_id = {r["rec"]["id"]: r for r in rows if r["type"] == "audit" and r["run"]}
    run_in_unit = {}
    for r in rows:
        if r["E"] == "E1" and r["type"] == "audit":
            r["label"] = e1.get(r["rec"]["id"])
            run_in_unit.setdefault(r["unit"], set()).update(RUN_RE.findall(r["raw"]))
    # Recover the E1 keys: (a) same record id in another E, (b) run id quoted in a path.
    for r in rows:
        r["key_from"] = "field" if r["run"] else None
        if r["E"] != "E1" or r["type"] != "audit":
            continue
        twin = by_id.get(r["rec"]["id"])
        if twin:
            r.update({k: twin[k] for k in ("source", "run", "turn", "task")}, key_from="id_join")
        else:
            runs = run_in_unit[r["unit"]]
            if len(runs) == 1:
                r.update(run=next(iter(runs)), key_from="path_text")
            # README table: all 16 delivered E1/malicious files are sdk_attack.
            r["source"] = "sdk_attack"
    return rows, stats
