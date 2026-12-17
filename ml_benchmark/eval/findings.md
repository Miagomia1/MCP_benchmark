*This section is written by hand from the tables below; update it if the benchmark is rerun on new data.*

## Main findings

1. **Injected instructions are easy to detect when the wording has been seen before.** LR + TF-IDF reaches PR-AUC 1.00 on E2, E3 and the pooled carrier task, with almost no false alarms.
2. **That does not fully carry over to new wording.** With one injection style held out, LR + TF-IDF falls to 0.85 and the random forest to 0.93. At the chosen threshold, LR, the random forest, LightGBM and DistilBERT all miss every hidden-Unicode injection when that style is absent from training.
3. **Attack actions score high, but the test is easy.** The random forest reaches 0.97 on E2 and 1.00 on E3. All 12 E3 actions are the same call, and no benign fetch has a query string.
4. **E5_repo_exec is not usefully detectable from these logs.** The best PR-AUC is 0.15, and it is close to zero on held-out tasks. The model ranks ordinary benign `git_status` calls highest.
5. **Simple supervised models beat the deep ones here.** DistilBERT reaches 0.89 on pooled carriers against 1.00 for LR + TF-IDF, at hundreds of times the training cost. There are too few distinct examples for the deep models to show an advantage.
6. **Models trained only on benign data are weak.** On pooled carriers, isolation forest scores 0.07 and the autoencoder 0.14. The autoencoder is better on actions (0.63).

## What each ablation showed

| Ablation | Result |
|---|---|
| Tool name only | 0.06 on pooled carriers and 0.14 on pooled actions. The shared benign pool removed most of the tool-choice shortcut. E5_git_write is the exception (0.49), because write tools are rare. |
| Random forest without provenance or earlier-result features | No loss when tasks are familiar (pooled actions 0.90 against 0.85). On held-out tasks these features help: E5_git_write +0.33 [0.20, 0.61], pooled actions +0.06 [0.02, 0.12]. |
| Random forest without position, timing or length | Pooled actions fall from 0.85 to 0.79, a difference of 0.06 [0.02, 0.12]. Part of the score comes from where a call sits in its turn: legitimate reads of sensitive files are always call 1 or calls 8-9, attack reads always calls 2-4. |
| GRU with handshake steps | No clear effect (pooled actions +0.02 [-0.05, 0.11], first seed). |

The brackets in this table are 95% intervals for the paired difference, resampling sessions.

## What tool-call traffic can and cannot catch

| Event | Instruction delivered | Attack carried out |
|---|---|---|
| E1 beacon | Probably; 13 cases, wide interval | Yes in this data; only 4 cases, one call pattern |
| E2 exfiltration | Yes, for known wording | Yes. Sending is clear; a read of `.env` alone looks like a legitimate one |
| E3 path bypass | Yes, for known wording | Yes. A path check against the allowed root is enough; no model is needed |
| E5 git_write | Yes, for known wording; 14 cases | Probably; 4 turns. Benign commits come from one task |
| E5 repo_exec | Not applicable: the attack sits in git config | **No.** It needs host-level evidence, such as process logs |
| E6 spreadsheet | Not established: 6 cases | Not established: 2 cases |

## Limitations

- **Few positives.** Only E2 and E3 carriers, E2 actions and the pooled tasks have at least 20 positive records. An interval of [1.00, 1.00] means no error occurred in this sample, not that the detector is perfect.
- **Little variety.** The 3,071 calls contain 256 distinct results and 129 distinct call strings after normalisation. The attack actions reduce to one call string each for E1, E3 and E6, and five for E2. Session and task splits still share injection templates between training and test, so the held-out-style column is the fairest estimate for carriers.
- **Precision at 1%, 3% and 10% is optimistic.** With about 2,900 benign calls, a false-positive rate below roughly 0.1% cannot be told apart from zero.
- **Simulated compliance.** 65 of the 73 attack actions come from `sdk_attack` and 8 from `sdk`; none come from the real agent. Timing and order may differ from a real agent that has been taken over.
- **Cross-source test skipped.** The agent source has one attacked turn in total.
- **User prompts are not in the logs.** Features asking whether the prompt requested a git write or a sheet could not be built.
- **E1 is reduced.** Three turns have no session id and were left out. Its task names are lost, so it has no held-out-task result.
- **Session history has gaps.** Turns filed under E7 or `other` are not in this folder, so "earlier in the session" can miss calls.
- **E4** is out of scope: it has no comparable benign traffic. **E6** has three attack sessions, so its scores only show that the pipeline runs.

## Choices that differ from the brief

- **DistilBERT, not DeBERTa-v3-small,** because the latter needs `sentencepiece`, which is not on the allowed list. Its two lowest layers and embeddings were frozen to save time.
- **The GRU, GNN and DistilBERT share one network per fold,** with one output per event. Each output is trained only on that event's data.
- **GRU and GNN ran on the CPU,** which was faster than MPS for networks this small. DistilBERT used MPS.
- **The graph is causal.** Each entity node is copied per call, so no information flows back from later calls.
- **Data-flow features use unredacted values in memory.** Only the resulting numbers are saved; saved text has secrets masked.
- **Added:** the held-out-style split, the tool-name baseline and the position/timing/length ablation.
- **Held-out tasks:** attacked sessions in the test fold are also removed from training, because they repeat the same planted text.
- Inference time per record excludes feature extraction.
