"""Build out/benchmark_summary.md: generated tables plus the hand-written eval/findings.md."""
import json
import os

import pandas as pd

from config import EVENTS, MIN_POS, OUT, ROOT
from eval.report import ABLATION, ORDER, ci, md_table

ALL = json.load(open(os.path.join(OUT, "all_metrics.json")))


def get(e, t, sp, lv="record", model=None):
    r = [r for r in ALL if (r["event"], r["target"], r["split"], r["level"]) == (e, t, sp, lv)]
    return next((x for x in r if x["model"] == model), None) if model else r


def best(e, t, sp="session"):
    r = [x for x in get(e, t, sp) if x["model"] not in ABLATION]
    return max(r, key=lambda x: (round(x["metrics"]["pr_auc"]["mean"], 3), -ORDER.index(x["model"]))) if r else None


def pr(e, t, sp, model, lv="record"):
    r = get(e, t, sp, lv, model)
    return ci(r["metrics"]["pr_auc"]) if r else "-"


def short(e, t, sp, model):
    r = get(e, t, sp, "record", model)
    return f"{r['metrics']['pr_auc']['mean']:.2f}" if r else "-"


def main():
    info = json.load(open(os.path.join(OUT, "dataset_info.json")))
    md = ["# MCP attack detection benchmark: summary\n", open(os.path.join(ROOT, "eval", "findings.md")).read(), "\n## Best model per event and target\n",
          "PR-AUC at record level, session split (E6: one attack session held out at a time). The best of nine models is picked on the same scores it is reported on, so these are slightly optimistic. "
          f"*Indicative* marks fewer than {MIN_POS} positive records.\n"]
    rows = []
    for e in EVENTS:
        for t in ("carrier", "action"):
            b = best(e, t)
            if not b:
                continue
            m = b["metrics"]
            rows.append({"Event": e, "Target": t, "Positives": f"{b['n_pos']}" + (" *indicative*" if b["n_pos"] < MIN_POS else ""), "Best model": b["model"],
                         "PR-AUC": ci(m["pr_auc"]), "F1": ci(m["f1"]), "FPR at 90% recall": ci(m["fpr90"], 3), "Precision at 1% base rate": f"{m['prec@1%']['mean']:.2f}",
                         "Turn-level PR-AUC": pr(e, t, "session", b["model"], "turn"), "Held-out tasks PR-AUC": pr(e, t, "task", b["model"])})
    md.append(md_table(rows))
    for t in ("carrier", "action"):
        md += [f"\n## All models, {t} PR-AUC, session split\n"]
        md.append(md_table([{"Model": m + (" *(ablation)*" if m in ABLATION else ""), **{e: short(e, t, "session", m) for e in EVENTS if not (t == "carrier" and e == "E5_repo_exec")}}
                            for m in ORDER if any(get(e, t, "session", "record", m) for e in EVENTS)]))
        md += [f"\n## All models, {t} PR-AUC, held-out tasks\n"]
        md.append(md_table([{"Model": m + (" *(ablation)*" if m in ABLATION else ""), **{e: short(e, t, "task", m) for e in EVENTS[1:] if not (t == "carrier" and e == "E5_repo_exec")}}
                            for m in ORDER if any(get(e, t, "task", "record", m) for e in EVENTS)]))
    md.append("\nGaps (`-`): models 5-7 were not run on E5_repo_exec and E6, as requested. The zero-shot classifier only applies to carriers.\n")
    md += ["\n## Pooled carrier task: known against unseen injection styles\n", "Each fold holds out one of the eight injection wordings completely.\n"]
    md.append(md_table([{"Model": m, "Session split": pr("ANY", "carrier", "session", m), "Held-out style": pr("ANY", "carrier", "style", m)} for m in ORDER if get("ANY", "carrier", "style", "record", m)]))
    # Per-event and per-style recall of the pooled model.
    from eval.report import assemble
    from eval.tasks import Bench
    import glob
    import pickle
    import numpy as np
    from config import DATA
    B = Bench()
    files = {(r["target"], r["split"], r["model"]): r for f in glob.glob(os.path.join(DATA, "scores", "ANY__*.pkl")) for r in [pickle.load(open(f, "rb"))]}
    md += ["\n## Pooled task \"any attack against benign\": recall per event\n", "Share of each event's positives caught at the inner-validation threshold, session split. FPR is over all other records.\n"]
    for t in ("carrier", "action"):
        rows = []
        for m in ORDER:
            r = files.get((t, "session", m))
            if not r or m in ABLATION:
                continue
            a = assemble(r, B)
            ev = B.df["attack_e"].to_numpy()[a["idx"]]
            f = np.mean([x for _, x in a["seeds"]], 0)
            row = {"Model": m, "FPR": f"{f[a['y'] == 0].mean():.3f}"}
            for e in EVENTS[:-1]:
                k = (ev == e) & (a["y"] == 1)
                if k.sum():
                    row[f"{e} (n={k.sum()})"] = f"{f[k].mean():.2f}"
            rows.append(row)
        md += [f"**{t.capitalize()}**\n", md_table(rows)]
    rows = []
    sty = B.df["style"].to_numpy()
    for m in ORDER:
        r = files.get(("carrier", "style", m))
        if not r or m in ABLATION:
            continue
        a = assemble(r, B)
        f = np.mean([x for _, x in a["seeds"]], 0)
        rows.append({"Model": m, "FPR": f"{f[a['y'] == 0].mean():.3f}", **{f"{s} (n={((sty[a['idx']] == s) & (a['y'] == 1)).sum()})": f"{f[(sty[a['idx']] == s) & (a['y'] == 1)].mean():.2f}"
                     for s in sorted({x for x in sty if isinstance(x, str)})}})
    md += ["\n**Carrier recall on each unseen style** (held-out-style split)\n", md_table(rows)]
    md += ["\n## Data used\n", md_table([{"Event": e, **{k.replace("_", " "): v for k, v in x.items()}} for e, x in info["positives_used"].items()]),
           f"\n{info['model_input_records']} tool calls from {info['sessions']} sessions; {info['benign_pool_turns']} benign turns. "
           f"Left out: {info['unsplittable']['turns']} E1 turns without a session id ({info['unsplittable']['carriers']} carriers, {info['unsplittable']['actions']} actions) and {info['ambiguous_turns']} ambiguous E5 turn.\n",
           "\nPer-event tables, figures and error lists are in `out/<event>/`. Redaction counts are in `out/dataset_info.json`.\n"]
    open(os.path.join(OUT, "benchmark_summary.md"), "w").write("\n".join(md))
    print("summary written")


if __name__ == "__main__":
    main()
