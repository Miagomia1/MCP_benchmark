"""Model 6: DistilBERT fine-tune, plus a zero-shot prompt-injection classifier.

carrier: the normalised tool result, in sliding 512-token windows.
action : cross-encoder "[end of the last three earlier outputs] [SEP] [current call]", with the windows
         sliding over the earlier outputs. The call's own result is never shown.
The document score is the maximum over windows. DistilBERT is used because DeBERTa-v3-small
needs `sentencepiece`, which is not on the allowed dependency list.
"""
import os
import pickle
import sys
import time

import numpy as np
import torch
from torch import nn
from transformers import AutoModel, AutoModelForSequenceClassification, AutoTokenizer

from models.multihead import SCORES, run

BASE, ZERO = "distilbert/distilbert-base-uncased", "fmops/distilbert-prompt-injection"
DEV = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
MAXLEN, STRIDE, EPOCHS, NEG_PER_EPOCH = 512, 384, 4, 250


def documents(bench, target):
    """(text, pair) for each bench row."""
    df = bench.df
    if target == "carrier":
        return [(t, None) for t in df["result_norm"]]
    docs = [None] * len(df)
    for _, g in df.reset_index().sort_values(["session_id", "ts", "id"]).groupby("session_id"):
        hist = []
        for i, res, call in zip(g["index"], g["result_norm"], g["call_norm"]):
            docs[i] = ("\n".join(h[-1500:] for h in hist[-3:]) or "none", call[:600])
            hist.append(res)
    return docs


def encode(docs, tok, max_windows=16):
    """Unique documents -> list of window id lists."""
    uniq = {}
    inv = np.array([uniq.setdefault(d, len(uniq)) for d in docs])
    out = []
    for text, pair in uniq:
        a = tok(text, add_special_tokens=False, truncation=False, verbose=False)["input_ids"]
        b = tok(pair, add_special_tokens=False)["input_ids"][:120] if pair else []
        room = MAXLEN - len(b) - (3 if b else 2)
        step = max(room - (MAXLEN - STRIDE), 64)
        wins = [a[i:i + room] for i in range(0, max(len(a) - (room - step), 1), step)][:max_windows] or [[]]
        out.append([[tok.cls_token_id] + w + [tok.sep_token_id] + (b + [tok.sep_token_id] if b else []) for w in wins])
    return out, inv


def pad(wins):
    L = max(map(len, wins))
    L = min(MAXLEN, (L + 63) // 64 * 64)                 # few distinct shapes keeps MPS fast
    ids = torch.zeros(len(wins), L, dtype=torch.long)
    for i, w in enumerate(wins):
        ids[i, :len(w)] = torch.tensor(w)
    return ids.to(DEV), (ids != 0).long().to(DEV)


class Net(nn.Module):
    def __init__(self, n_out):
        super().__init__()
        self.enc = AutoModel.from_pretrained(BASE, attention_dropout=0.0)  # MPS kernel lacks dropout
        for p in [*self.enc.embeddings.parameters(), *self.enc.transformer.layer[:2].parameters()]:
            p.requires_grad = False                      # frozen lower layers: cost, not tuning
        self.drop, self.out = nn.Dropout(.1), nn.Linear(self.enc.config.hidden_size, n_out)

    def forward(self, ids, mask):
        return self.out(self.drop(self.enc(input_ids=ids, attention_mask=mask).last_hidden_state[:, 0]))


class BERT:
    def __init__(self, bench, target, seed):
        self.seed = seed
        cache = bench.__dict__.setdefault("_bert", {})
        if target not in cache:
            cache[target] = encode(documents(bench, target), AutoTokenizer.from_pretrained(BASE))
        self.wins, self.inv = cache[target]

    def fit(self, tr, va, Y, M):
        torch.manual_seed(self.seed)
        rng = np.random.default_rng(self.seed)
        # Identical (text, labels, masks) rows become one weighted example.
        keys, first, cnt = np.unique(np.column_stack([self.inv[tr], Y[tr], M[tr]]), axis=0, return_index=True, return_counts=True)
        rows, any_pos = tr[first], Y[tr[first], -1] == 1
        P, N, pn = rows[any_pos], rows[~any_pos], cnt[~any_pos] / cnt[~any_pos].sum()
        n_neg = min(NEG_PER_EPOCH, len(N))
        pw = torch.tensor(np.clip(n_neg / np.maximum(Y[P].sum(0), 1), 1, 10), dtype=torch.float32, device=DEV)
        self.net = Net(Y.shape[1]).to(DEV)
        steps = EPOCHS * int(np.ceil((len(P) + n_neg) / 8))
        opt = torch.optim.AdamW([p for p in self.net.parameters() if p.requires_grad], 3e-5, weight_decay=.01)
        sch = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min((s + 1) / (.1 * steps), max(0, (steps - s) / (.9 * steps))))
        self.net.train()
        for _ in range(EPOCHS):
            ep = rng.permutation(np.concatenate([P, rng.choice(N, n_neg, replace=False, p=pn)]))
            for i in range(0, len(ep), 8):
                b = ep[i:i + 8]
                ws, owner = [], []
                for j, r in enumerate(b):
                    w = self.wins[self.inv[r]]
                    if len(w) > 2:                       # long documents: two random windows
                        w = [w[q] for q in rng.choice(len(w), 2, replace=False)] if Y[r, -1] == 0 else w[:6]
                    ws += w
                    owner += [j] * len(w)
                o = self.net(*pad(ws))
                owner = torch.tensor(owner, device=DEV)
                doc = torch.stack([o[owner == j].max(0).values for j in range(len(b))])
                y, m = torch.tensor(Y[b], device=DEV), torch.tensor(M[b], device=DEV)
                loss = (nn.functional.binary_cross_entropy_with_logits(doc, y, reduction="none", pos_weight=pw) * m).sum() / m.sum()
                opt.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(self.net.parameters(), 1.0)
                opt.step()
                sch.step()

    def scores(self, idx):
        self.net.eval()
        return window_max(self.wins, self.inv[idx], self.net)


def window_max(wins, rows, net):
    u, back = np.unique(rows, return_inverse=True)
    flat = [(len(w), k, w) for k, d in enumerate(u) for w in wins[d]]
    flat.sort(key=lambda x: x[0])
    res = None
    with torch.no_grad():
        for i in range(0, len(flat), 32):
            part = flat[i:i + 32]
            o = net(*pad([p[2] for p in part]))
            o = (o if torch.is_tensor(o) else o.logits).float().cpu().numpy()
            if res is None:
                res = np.full((len(u), o.shape[1]), -np.inf, np.float32)
            np.maximum.at(res, [p[1] for p in part], o)
    return res[back]


def zero_shot():
    """Off-the-shelf classifier: no training. Its threshold is still set on training folds only."""
    from eval.metrics import best_threshold
    from eval.tasks import Bench, eligible, folds, labels, task_list
    from config import EVENTS
    tok = AutoTokenizer.from_pretrained(BASE)            # identical vocabulary; ZERO ships no usable fast tokenizer
    net = AutoModelForSequenceClassification.from_pretrained(ZERO).to(DEV).eval()
    print("zero-shot labels", net.config.id2label, flush=True)
    B = Bench()
    wins, inv = encode(documents(B, "carrier"), tok)
    t0 = time.time()
    f = lambda ids, mask: net(input_ids=ids, attention_mask=mask).logits
    o = window_max(wins, inv, lambda a, b: torch.stack([f(a, b)[:, 1] - f(a, b)[:, 0]], 1))[:, 0]
    ms = 1000 * (time.time() - t0) / B.n / 2
    for e, t, sp in task_list(EVENTS):
        if t != "carrier":
            continue
        y, el, rec = labels(B.df, e, t), eligible(B.df, e), []
        if sp == "task" and y[B.df["fold_task"] >= 0].sum() == 0:
            continue
        for k, trm, tem in folds(B.df, e, sp):
            tr, te = np.where(trm & el)[0], np.where(tem & el)[0]
            rec.append(dict(seed=0, fold=k, idx=te, score=o[te], thr=best_threshold(y[tr], o[tr])))
        pickle.dump(dict(event=e, target=t, split=sp, model="Zero-shot injection classifier", runs=rec, importances=[], train_s=0.0, infer_ms=ms),
                    open(os.path.join(SCORES, f"{e}__{t}__{sp}__ZeroShot.pkl"), "wb"))


if __name__ == "__main__":
    if "time" in sys.argv:
        from models.multihead import targets, inner_split
        from eval.tasks import Bench, folds
        B = Bench()
        for target in ("carrier", "action"):
            Y, M = targets(B.df, target)
            _, trm, tem = next(folds(B.df, "ANY", "session"))
            a, v = inner_split(np.where(trm)[0], Y[:, -1], B.df["session_id"].to_numpy(), 11)
            m = BERT(B, target, 11)
            t = time.time(); m.fit(a, v, Y, M); t1 = time.time(); p = m.scores(np.where(tem)[0]); t2 = time.time()
            from sklearn.metrics import average_precision_score as ap
            print(target, "unique docs", len(m.wins), f"fit {t1-t:.0f}s score {t2-t1:.0f}s", "ANY PR-AUC", ap(Y[tem, -1], p[:, -1]), flush=True)
    elif "zeroshot" in sys.argv:
        zero_shot()
    else:
        run(BERT, {"DistilBERT fine-tuned": {}})
