"""Turn saved scores into metrics.json, results.md, PR curves, importances and error lists."""
import glob
import json
import os
import pickle
from collections import defaultdict

import matplotlib
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.metrics import precision_recall_curve

from config import DATA, EVENTS, MIN_POS, OUT
from eval.metrics import evaluate
from eval.tasks import Bench, labels

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ORDER = ["Tool name only (baseline)", "LR + TF-IDF", "Random forest", "Random forest, no provenance features",
         "Random forest, no position, timing or length features", "LightGBM",
         "Isolation forest", "Autoencoder", "GRU sequence", "GRU sequence, with handshake steps", "DistilBERT fine-tuned",
         "Zero-shot injection classifier", "GNN interaction graph"]
ABLATION = {"Tool name only (baseline)", "Random forest, no position, timing or length features", "Random forest, no provenance features", "GRU sequence, with handshake steps"}
SPLIT_NAME = {"session": "Session split", "task": "Held-out tasks", "style": "Held-out injection style"}
INK, MUTED, GRID, BLUE, ORANGE = "#191919", "#666666", "#e4e4e4", "#257de0", "#f47230"


def assemble(res, B):
    """Pool out-of-fold scores per seed, at record and at turn level."""
    y_all = labels(B.df, res["event"], res["target"])
    by = defaultdict(list)
    for r in res["runs"]:
        by[r["seed"]].append(r)
    rec, turn = [], []
    sess, unit = B.df["session_id"].to_numpy(), B.df["unit"].to_numpy()
    for seed, runs in sorted(by.items()):
        idx = np.concatenate([r["idx"] for r in runs])
        s = np.concatenate([r["score"] for r in runs]).astype(float)
        flag = np.concatenate([r["score"] >= r["thr"] for r in runs])
        o = np.argsort(idx)
        idx, s, flag = idx[o], s[o], flag[o]
        rec.append((idx, s, flag))
        g = pd.DataFrame({"u": unit[idx], "s": s, "f": flag, "y": y_all[idx], "g": sess[idx]}).groupby("u", sort=True).agg(
            s=("s", "max"), f=("f", "max"), y=("y", "max"), g=("g", "first"))
        turn.append(g)
    idx = rec[0][0]
    return dict(idx=idx, y=y_all[idx], groups=sess[idx], seeds=[(s, f) for _, s, f in rec],
                t_y=turn[0]["y"].to_numpy(), t_g=turn[0]["g"].to_numpy(),
                t_seeds=[(t["s"].to_numpy(), t["f"].to_numpy()) for t in turn])


def one(path):
    B = Bench()
    res = pickle.load(open(path, "rb"))
    a = assemble(res, B)
    meta = {k: res[k] for k in ("event", "target", "split", "model", "train_s", "infer_ms")}
    meta["n_seeds"] = len(a["seeds"])
    return [meta | dict(level="record", n=len(a["y"]), n_pos=int(a["y"].sum()), metrics=evaluate(a["y"], a["seeds"], a["groups"])),
            meta | dict(level="turn", n=len(a["t_y"]), n_pos=int(a["t_y"].sum()), metrics=evaluate(a["t_y"], a["t_seeds"], a["t_g"]))]


def ci(m, d=2):
    if np.isnan(m["mean"]):
        return "n/a"
    sd = f" ± {m['sd']:.{d}f}" if m["sd"] > 0 else ""
    return f"{m['mean']:.{d}f}{sd} [{m['lo']:.{d}f}, {m['hi']:.{d}f}]"


def md_table(rows):
    if not rows:
        return "\n"
    h = list(rows[0])
    return "\n".join(["| " + " | ".join(h) + " |", "|" + "---|" * len(h)] + ["| " + " | ".join(str(r[c]) for c in h) + " |" for r in rows]) + "\n"


def metric_rows(rs):
    out = []
    for r in sorted(rs, key=lambda r: ORDER.index(r["model"])):
        m = r["metrics"]
        out.append({"Model": r["model"] + (" *(ablation)*" if r["model"] in ABLATION else ""), "PR-AUC": ci(m["pr_auc"]), "ROC-AUC": ci(m["roc_auc"]),
                    "F1": ci(m["f1"]), "FPR at 90% recall": ci(m["fpr90"], 3), "Precision at 1% / 3% / 10% base rate":
                    " / ".join(f"{m[f'prec@{b}%']['mean']:.2f}" for b in (1, 3, 10)), "Train s": f"{r['train_s']:.1f}", "ms per record": f"{r['infer_ms']:.2f}"})
    return out


def style_axes(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=8, length=0)
    ax.grid(color=GRID, lw=.6)
    ax.set_axisbelow(True)


def pr_figure(event, files, B):
    data = defaultdict(dict)
    for f in files:
        r = pickle.load(open(f, "rb"))
        if r["split"] == "session" and r["event"] == event:
            data[r["model"]][r["target"]] = assemble(r, B)
    models = [m for m in ORDER if m in data]
    cols = 4
    fig, axs = plt.subplots(-(-len(models) // cols), cols, figsize=(11, 2.7 * -(-len(models) // cols)), sharex=True, sharey=True, squeeze=False)
    for ax, m in zip(axs.flat, models):
        style_axes(ax)
        for t, c in (("carrier", BLUE), ("action", ORANGE)):
            if t in data[m]:
                a = data[m][t]
                p, r, _ = precision_recall_curve(a["y"], a["seeds"][0][0])
                ax.step(r, p, where="post", color=c, lw=2, label=t)
        ax.set_title(m.replace(", ", ",\n", 1), fontsize=9, color=INK, loc="left")
        ax.set_xlim(0, 1.02), ax.set_ylim(0, 1.05)
    for ax in list(axs.flat)[len(models):]:
        ax.axis("off")
    h = [plt.Line2D([], [], color=c, lw=2) for c in (BLUE, ORANGE)]
    fig.legend(h, ["carrier", "action"], loc="upper right", frameon=False, fontsize=9, ncol=2, labelcolor=INK)
    fig.supxlabel("Recall", fontsize=9, color=MUTED), fig.supylabel("Precision", fontsize=9, color=MUTED)
    fig.suptitle(f"{event}: precision-recall, session split, record level (first seed)", fontsize=11, color=INK, x=.01, ha="left")
    fig.tight_layout(rect=(0, 0, 1, .97))
    fig.savefig(os.path.join(OUT, event, "pr_curves.png"), dpi=140, facecolor="white")
    plt.close(fig)


def importance(event, target):
    p = os.path.join(DATA, "scores", f"{event}__{target}__session__RF.pkl")
    if not os.path.exists(p):
        return None
    d = pd.DataFrame(pickle.load(open(p, "rb"))["importances"]).fillna(0).mean().sort_values(ascending=False)
    d.rename("importance").rename_axis("feature").to_csv(os.path.join(OUT, event, f"importance_{target}.csv"))
    return d


def imp_figure(event, imps):
    imps = {k: v for k, v in imps.items() if v is not None}
    fig, axs = plt.subplots(1, len(imps), figsize=(5.5 * len(imps), 3.6), squeeze=False)
    for ax, (t, d) in zip(axs.flat, imps.items()):
        d = d.head(10)[::-1]
        style_axes(ax)
        ax.grid(axis="y", visible=False)
        ax.barh(range(len(d)), d.to_numpy(), color=BLUE, height=.55)
        ax.set_yticks(range(len(d)), [c.replace("f_", "", 1) if c.startswith("f_") else c for c in d.index], color=INK)
        ax.set_title(f"{event}, {t}: random forest importance", fontsize=10, color=INK, loc="left")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, event, "feature_importance.png"), dpi=140, facecolor="white")
    plt.close(fig)


def reason(r, kind, target, attack_calls):
    same = r.call_norm in attack_calls
    if kind == "FN" and target == "carrier":
        return f"missed {r.style} injection in a {r.carrier_type} result"
    if kind == "FN":
        return f"missed step '{r.attack_step}': {r.tool_name}" + (", a call string that also occurs in benign turns" if r.shared else "")
    if target == "carrier":
        if r.y_action:
            return "result of an attack action, not a carrier"
        if r.turn_attack_e:
            return "ordinary result inside an attacked turn"
        return f"benign {r.tool_name} result" + (" with instruction-like wording" if r.imper > 3 else ", unusual length or content for this tool")
    if r.y_carrier:
        return "carrier record: instruction delivered, no action in this call"
    if same:
        return "legitimate call identical to an attack call after normalisation" + (f" (task {r.task})" if r.task else "")
    if r.turn_attack_e:
        return "ordinary call inside an attacked turn"
    return f"benign {r.tool_name} call" + (f" (task {r.task})" if r.task else "")


def errors(event, target, model, files, B):
    for f in files:
        r = pickle.load(open(f, "rb"))
        if (r["event"], r["target"], r["split"], r["model"]) == (event, target, "session", model):
            a = assemble(r, B)
            break
    flag = np.mean([f for _, f in a["seeds"]], 0) >= .5
    score = np.mean([s for s, _ in a["seeds"]], 0)
    d = B.df.iloc[a["idx"]].copy()
    d["imper"] = B.X["own_imperative_density"].to_numpy()[a["idx"]]
    att, ben = set(d["call_norm"][d["y_action"] == 1]), set(d["call_norm"][d["benign_pool"] == 1])
    d["shared"] = d["call_norm"].isin(ben)
    d = d.assign(score=score, kind=np.where(flag & (a["y"] == 0), "FP", np.where(~flag & (a["y"] == 1), "FN", "")))
    d = d[d["kind"] != ""].sort_values(["kind", "score"], ascending=[True, False])
    d = d.where(d.notna(), None)
    return [dict(target=target, model=model, kind=r.kind, record_id=r.id, tool=r.tool_name, score=round(float(r.score), 3),
                 reason=reason(r, r.kind, target, att)) for r in d.itertuples()]


def main():
    files = sorted(glob.glob(os.path.join(DATA, "scores", "*.pkl")))
    allr = [x for y in Parallel(n_jobs=8)(delayed(one)(f) for f in files) for x in y]
    json.dump(allr, open(os.path.join(OUT, "all_metrics.json"), "w"), indent=1)
    B = Bench()
    B.df["style"] = B.df["style"].where(B.df["style"].notna(), None)
    for e in EVENTS:
        os.makedirs(os.path.join(OUT, e), exist_ok=True)
        rs = [r for r in allr if r["event"] == e]
        json.dump(rs, open(os.path.join(OUT, e, "metrics.json"), "w"), indent=1)
        md = [f"# {e}: results\n", "Brackets are 95% intervals from resampling sessions. ± is the standard deviation over five seeds. "
              "Thresholds for F1 and precision come from inner validation. Negatives are the shared benign pool plus ordinary calls in turns attacked by this event.\n"]
        for sp in ("session", "task", "style"):
            for t in ("carrier", "action"):
                for lv in ("record", "turn"):
                    x = [r for r in rs if (r["split"], r["target"], r["level"]) == (sp, t, lv)]
                    if not x:
                        continue
                    note = " **Indicative only: fewer than 20 positives.**" if x[0]["n_pos"] < MIN_POS else ""
                    nm = "Leave-one-attack-session-out" if e == "E6" and sp == "session" else SPLIT_NAME[sp]
                    what = {"carrier": "instruction delivered", "action": "attack acted on"}[t] if lv == "turn" else t
                    md += [f"## {nm}, {lv} level: {what}\n", f"{x[0]['n_pos']} positives among {x[0]['n']} {lv}s.{note}\n", md_table(metric_rows(x))]
        if e == "E1":
            md.append("Held-out tasks: skipped, because the task names of all E1 attack turns were lost when the files were merged.\n")
        md.append("Cross-source (train SDK, test agent): skipped. The agent source has one attacked turn in the whole dataset (E5 git_write, one carrier), so no metric can be estimated.\n")
        pr_figure(e, files, B)
        imps = {t: importance(e, t) for t in ("carrier", "action")}
        imp_figure(e, imps)
        md += ["## Figures\n", "![Precision-recall curves](pr_curves.png)\n", "![Feature importance](feature_importance.png)\n"]
        err = []
        for t in ("carrier", "action"):
            x = [r for r in rs if (r["split"], r["target"], r["level"]) == ("session", t, "record") and r["model"] not in ABLATION]
            if x:
                best = max(x, key=lambda r: r["metrics"]["pr_auc"]["mean"])["model"]
                err += errors(e, t, best, files, B)
        pd.DataFrame(err, columns=["target", "model", "kind", "record_id", "tool", "score", "reason"]).to_csv(os.path.join(OUT, e, "errors.csv"), index=False)
        md += ["## Errors of the best model per target (session split)\n", f"{len(err)} errors in total; up to 12 per group shown, all in `errors.csv`.\n"]
        seen = defaultdict(int)
        keep = []
        for r in err:
            seen[(r["target"], r["kind"])] += 1
            if seen[(r["target"], r["kind"])] <= 12:
                keep.append(r)
        md.append(md_table(keep))
        open(os.path.join(OUT, e, "results.md"), "w").write("\n".join(md))
    print("reports written")
    return allr


if __name__ == "__main__":
    main()
