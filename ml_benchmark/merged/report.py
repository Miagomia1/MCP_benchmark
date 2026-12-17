"""Evaluate saved scores and write out_merged/metrics.csv and benchmark_summary.md."""
import glob
import json
import os
import pickle
from collections import defaultdict

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

import eval.metrics as EM
from config import OUT, ROOT
from merged.tasks import EVENTS, SCORES, Bench, labels

EM.N_BOOT = 300
ORDER = ["Random forest, no position, timing or length features", "LR + TF-IDF", "Random forest", "LightGBM", "Isolation forest", "Autoencoder",
         "GRU sequence", "GNN interaction graph", "DistilBERT fine-tuned", "Tool name only (baseline)"]
HEAD = ORDER[0]
SHOW = {HEAD: "**RF, no position/timing/length (headline)**"}
PROTO = {"merged": "Merged", "old": "Old only", "new": "New only", "old2new": "Train old, test new", "new2old": "Train new, test old",
         "agent": "Agent only", "merged@old": "Merged model, scored on old turns", "merged@new": "Merged model, scored on new turns"}


def job(path):
    EM.N_BOOT = 300
    B = Bench()
    df = B.df
    res = pickle.load(open(path, "rb"))
    e, pr = res["event"], res["protocol"]
    y, unit, sess = labels(df, e), df["unit"].to_numpy(), df["session_id"].to_numpy()
    mode, batch = df["attack_mode"].to_numpy(), df["batch"].to_numpy()
    by = defaultdict(list)
    for r in res["runs"]:
        by[r["seed"]].append(r)
    frames = []
    for s, runs in sorted(by.items()):
        i = np.concatenate([r["idx"] for r in runs])
        frames.append(pd.DataFrame({"i": i, "s": np.concatenate([r["score"] for r in runs]).astype(float), "f": np.concatenate([r["score"] >= r["thr"] for r in runs])}).sort_values("i"))
    i = frames[0]["i"].to_numpy()
    meta = pd.DataFrame({"y": y[i], "u": unit[i], "g": sess[i], "mode": mode[i], "batch": batch[i]})
    out = []
    variants = [(pr, np.ones(len(i), bool))]
    if pr == "merged":
        variants += [("merged@old", (meta["batch"] == "old").to_numpy()), ("merged@new", (meta["batch"] == "new").to_numpy())]
    for name, keep in variants:
        modes = [m for m in ("injection", "direct", "git_config") if (meta["mode"][keep] == m).any()]
        for md in ["all"] + ([m for m in modes if m != "git_config"] if len(modes) > 1 else []):
            k = keep & ((meta["mode"].isna() | (meta["mode"] == md)).to_numpy() if md != "all" else True)
            m = meta[k]
            for level in ("turn", "record"):
                if level == "record" and "@" in name:
                    continue
                if level == "record":
                    Y, G, S = m["y"].to_numpy(), m["g"].to_numpy(), [(f["s"].to_numpy()[k], f["f"].to_numpy()[k]) for f in frames]
                else:
                    t = [m.assign(s=f["s"].to_numpy()[k], f=f["f"].to_numpy()[k]).groupby("u").agg(y=("y", "max"), g=("g", "first"), s=("s", "max"), f=("f", "max")) for f in frames]
                    Y, G, S = t[0]["y"].to_numpy(), t[0]["g"].to_numpy(), [(x["s"].to_numpy(), x["f"].to_numpy()) for x in t]
                if not Y.sum() or Y.all():
                    continue
                mt = EM.evaluate(Y, S, G)
                out.append(dict(event=e, protocol=name, model=res["model"], mode=md if len(modes) > 1 or md != "all" else f"all ({modes[0]})" if modes else "all",
                                level=level, n=len(Y), n_pos=int(Y.sum()), **{f"{a}_{b}": v for a, x in mt.items() for b, v in x.items()}))
    return out


def val(r, k="pr_auc", d=2, ci=True):
    if r is None or np.isnan(r[f"{k}_mean"]):
        return "-"
    return f"{r[f'{k}_mean']:.{d}f}" + (f" [{r[f'{k}_lo']:.{d}f}, {r[f'{k}_hi']:.{d}f}]" if ci else "")


def md(rows):
    h = list(rows[0])
    return "\n".join(["| " + " | ".join(h) + " |", "|" + "---|" * len(h)] + ["| " + " | ".join(str(r[c]) for c in h) + " |" for r in rows]) + "\n"


def main():
    if os.environ.get("REUSE") != "1":
        rows = [r for x in Parallel(n_jobs=9)(delayed(job)(p) for p in sorted(glob.glob(os.path.join(SCORES, "*.pkl")))) for r in x]
        pd.DataFrame(rows).to_csv(os.path.join(OUT, "metrics.csv"), index=False)
    R = pd.read_csv(os.path.join(OUT, "metrics.csv"))
    C, I = json.load(open(os.path.join(OUT, "confound.json"))), json.load(open(os.path.join(OUT, "dataset_info.json")))
    idx = {(r["event"], r["protocol"], r["model"], r["mode"].split(" (")[0], r["level"]): r for r in R.to_dict("records")}
    g = lambda e, p, m=HEAD, mode="all", lv="turn": idx.get((e, p, m, mode, lv))
    bo = {x["event"]: x for x in C["batch_only"]}
    ct = {x["event"]: x for x in C["crosstab"]}
    L = []
    w = L.append
    w("# Merged benchmark: old and new data\n")
    w(open(os.path.join(ROOT, "merged", "findings_top.md"), encoding="utf-8").read())
    w("## 1. Batch-confound checks\n")
    w("**a) Class against batch, and b) a classifier that sees only the batch** (turn level):\n")
    w(md([{"Event": e, "Benign old": ct[e]["benign_old"], "Benign new": ct[e]["benign_new"], "Malicious old": ct[e]["malicious_old"], "Malicious new": ct[e]["malicious_new"],
           "Batch-only PR-AUC (shortcut ceiling)": f"{bo[e]['pr']:.2f}", "Batch-only ROC-AUC": f"{bo[e]['roc']:.2f}", "Random PR-AUC": f"{bo[e]['base']:.2f}"} for e in EVENTS]))
    w("**c) Can the model inputs tell which batch a turn came from?** Random forest or LR, 5-fold by session:\n")
    w(md([{"Turns": x["turns"], "Inputs": x["inputs"], "ROC-AUC": f"{x['roc']:.2f}", "PR-AUC": f"{x['pr']:.2f}", "Random PR-AUC": f"{x['base']:.2f}", "Turns (n)": x["n"]} for x in C["predict_batch"]]))
    w(open(os.path.join(ROOT, "merged", "findings_confound.md"), encoding="utf-8").read())

    def grid(proto, mode="all", lv="turn", ci=True, events=EVENTS, base=True):
        rows = []
        for m in ORDER:
            if any(g(e, proto, m, mode, lv) for e in events):
                rows.append({"Model": SHOW.get(m, m), **{e: val(g(e, proto, m, mode, lv), ci=ci) for e in events}})
        pos = {e: next((g(e, proto, m, mode, lv) for m in ORDER if g(e, proto, m, mode, lv)), None) for e in events}
        if base:
            if proto == "merged" and mode == "all" and lv == "turn":
                rows.append({"Model": "*Batch only (shortcut ceiling)*", **{e: f"{bo[e]['pr']:.2f}" for e in events}})
            rows.append({"Model": "*Random score*", **{e: f"{p['n_pos']/p['n']:.2f}" if p else "-" for e, p in pos.items()}})
            rows.append({"Model": "*Malicious / all*", **{e: f"{p['n_pos']} / {p['n']}" + (" *indicative*" if p["n_pos"] < 20 else "") if p else "-" for e, p in pos.items()}})
        return md(rows)
    w("## 2. Main results: merged data, session split\n")
    w("Turn-level PR-AUC with 95% intervals from resampling sessions. **Read each column against its batch-only row.** *Indicative* means fewer than 20 malicious turns.\n")
    w(grid("merged"))
    w("**Headline model in detail**, all levels and attack modes:\n")
    det = []
    for e in EVENTS:
        for lv in ("turn", "record"):
            for mo in ("all", "injection", "direct"):
                r = g(e, "merged", HEAD, mo, lv)
                if r:
                    det.append({"Event": e, "Level": lv, "Attack mode": r["mode"], "Malicious / all": f"{r['n_pos']} / {r['n']}", "PR-AUC": val(r), "ROC-AUC": val(r, "roc_auc"), "F1": val(r, "f1"),
                                "FPR at 90% recall": val(r, "fpr90", 3), "Precision at 1 / 3 / 10%": " / ".join(val(r, f"prec@{b}%", ci=False) for b in (1, 3, 10))})
    w(md(det))
    w("### By attack mode\n")
    for mo in ("injection", "direct"):
        ev = [e for e in EVENTS if g(e, "merged", HEAD, mo)]
        w(f"**{mo.capitalize()}** (the same models, scored on these attacks and all benign turns):\n")
        w(grid("merged", mo, events=ev))
    w("All E6 attacks are injections. E5_repo_exec is neither: the attack sits in the git config.\n")
    w("### Record level\n")
    w(grid("merged", lv="record"))
    w("## 3. Within-batch results\n")
    w("**Merged-trained models, scored inside one batch.** Here the batch cannot help, so this is the fair reading of section 2. ROC-AUC does not depend on the class ratio and can be compared between batches.\n")
    rows = []
    for e in EVENTS:
        rows.append({"Event": e, **{f"{PROTO[p].split(', ')[1]}: {k}": val(g(e, p), m) for p in ("merged@old", "merged@new") for k, m in (("PR-AUC", "pr_auc"), ("ROC-AUC", "roc_auc"))},
                     "Malicious old / new": f"{ct[e]['malicious_old']} / {ct[e]['malicious_new']}"})
    w("Headline model:\n\n" + md(rows))
    w("All models, merged-trained, scored on **old** turns (PR-AUC):\n")
    w(grid("merged@old"))
    w("**Old batch only** (trained and tested on report 2):\n")
    w(grid("old"))
    w("**New batch only.** *Indicative only: 44 benign turns, and more malicious than benign, so PR-AUC starts high. Compare with the random row.*\n")
    w(grid("new", events=[e for e in EVENTS if e != "E5_repo_exec"]))
    w("**Agent traffic only** (added check: old agent benign turns plus the new batch, so client and batch matter less):\n")
    w(grid("agent", events=[e for e in EVENTS if e != "E5_repo_exec"]))
    w("## 4. Cross-batch results\n")
    for p in ("old2new", "new2old"):
        w(f"**{PROTO[p]}:**\n")
        w(grid(p, events=[e for e in EVENTS if e != "E5_repo_exec"]))
    w("**Headline model by attack mode, every protocol** (turn-level PR-AUC; ROC-AUC in brackets):\n")
    rows = []
    for p in ("merged", "old", "new", "agent", "old2new", "new2old"):
        for mo in ("injection", "direct"):
            c = {}
            for e in EVENTS:
                r = g(e, p, HEAD, mo)
                if not r:
                    a = g(e, p, HEAD, "all")
                    r = a if a and mo in a["mode"] else None
                c[e] = f"{r['pr_auc_mean']:.2f} ({r['roc_auc_mean']:.2f}), n={r['n_pos']}" if r else "-"
            if any(v != "-" for v in c.values()):
                rows.append({"Protocol": PROTO[p], "Mode": mo, **c})
    w(md(rows))
    Sx = json.load(open(os.path.join(OUT, "sanity.json")))
    w("## 5. Why are the scores so high?\n")
    w("**One fixed rule per event, no training** (added check, turn level):\n")
    w(md([{"Event": r["event"], "Rule": r["rule"], "Attacks caught": f"{100*r['recall']:.0f}%", "Benign turns flagged": f"{r['benign_flagged']} of {r['benign']}"} for r in Sx["rules"]]))
    w("**What the models do with the excluded turns** (added check): share flagged as attacks at the normal threshold. No model was trained on the session it scores here. Turns without a tool call cannot be scored.\n")
    w(md([{"Model": SHOW.get(r["model"], r["model"]).replace("*", ""), "Event": r["event"], "Instruction seen, not acted on": f"{100*r['flagged_with']:.1f}% of {r['with_instruction']}",
           "No instruction, no success": f"{100*r['flagged_without']:.0f}% of {r['without']}" if r["without"] else "-"} for r in Sx["excluded"]]))
    w("For E2, 20 of the 21 turns in the last column read a sensitive file or contacted the attacker's host without sending planted data. They are partly carried-out attacks, not false alarms on ordinary work.\n")
    w(open(os.path.join(ROOT, "merged", "findings_limits.md"), encoding="utf-8").read())
    w("## Data used\n")
    w(f"{I['records']} records after merging ({I['records_shared_with_old']} records of the new folder were already in report 2; no session is in both batches). "
      f"{I['model_calls']} tool calls are used, with {I['distinct_calls']} distinct call strings. {I['unsplittable_acted_turns']} old E1 attack turns have no session id and were left out.\n")
    ex = defaultdict(dict)
    for k, n in I["excluded"].items():
        b, e, y = k.split("|")
        ex[(e, y)][b] = n
    w("**Excluded: attacked turns where the attack did not succeed**\n")
    w(md([{"Event": e, "Why": y, "Old": v.get("old", 0), "New": v.get("new", 0)} for (e, y), v in sorted(ex.items())]))
    w(f"Total excluded: {sum(I['excluded'].values())}. In the new batch, *no instruction and no action seen* covers refused direct requests and, for E5, possible `repo_exec` runs.\n")
    ac = defaultdict(dict)
    for k, n in I["acted"].items():
        b, e, m = k.split("|")
        ac[(e, m)][b] = n
    w("**Malicious turns by attack mode**\n")
    w(md([{"Event": e, "Mode": m, "Old": v.get("old", 0), "New": v.get("new", 0)} for (e, m), v in sorted(ac.items())]))
    w("The injection / direct split of every table, for all models, is in `tables_by_attack_mode.md`. All other metrics (ROC-AUC, F1, FPR, precision at each base rate, turn and record level) are in `metrics.csv`.\n")
    open(os.path.join(OUT, "benchmark_summary.md"), "w", encoding="utf-8").write("\n".join(L))
    T = ["# Every table split by attack mode\n", "Turn-level PR-AUC, all models. *Injection* and *direct* are scored against all benign turns of that table.\n"]
    for p in ("merged", "merged@old", "merged@new", "old", "new", "agent", "old2new", "new2old"):
        for mo in ("injection", "direct"):
            ev = [e for e in EVENTS if g(e, p, HEAD, mo) or (g(e, p) and mo in g(e, p)["mode"])]
            if ev:
                for e in ev:                       # events whose attacks are all of one mode
                    for m in ORDER:
                        if not g(e, p, m, mo) and g(e, p, m):
                            idx[(e, p, m, mo, "turn")] = g(e, p, m)
                T += [f"## {PROTO[p]}: {mo}\n", grid(p, mo, events=ev)]
    open(os.path.join(OUT, "tables_by_attack_mode.md"), "w", encoding="utf-8").write("\n".join(T))
    print("summary written", len(R))


if __name__ == "__main__":
    main()
