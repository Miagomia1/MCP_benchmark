# MCP attack detection benchmark: summary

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


## Best model per event and target

PR-AUC at record level, session split (E6: one attack session held out at a time). The best of nine models is picked on the same scores it is reported on, so these are slightly optimistic. *Indicative* marks fewer than 20 positive records.

| Event | Target | Positives | Best model | PR-AUC | F1 | FPR at 90% recall | Precision at 1% base rate | Turn-level PR-AUC | Held-out tasks PR-AUC |
|---|---|---|---|---|---|---|---|---|---|
| E1 | carrier | 13 *indicative* | LightGBM | 0.72 [0.43, 1.00] | 0.53 [0.18, 0.80] | 0.045 [0.000, 0.987] | 0.91 | 0.72 [0.44, 1.00] | - |
| E1 | action | 4 *indicative* | LR + TF-IDF | 1.00 [1.00, 1.00] | 0.50 [0.18, 0.80] | 0.000 [0.000, 0.000] | 0.78 | 1.00 [1.00, 1.00] | - |
| E2 | carrier | 54 | LR + TF-IDF | 1.00 [0.99, 1.00] | 0.97 [0.93, 1.00] | 0.000 [0.000, 0.000] | 0.93 | 1.00 [0.99, 1.00] | 0.99 [0.95, 1.00] |
| E2 | action | 34 | Random forest | 0.97 [0.92, 1.00] | 0.87 [0.77, 0.94] | 0.002 [0.000, 0.004] | 0.83 | 1.00 [1.00, 1.00] | 0.99 [0.96, 1.00] |
| E3 | carrier | 34 | LR + TF-IDF | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.000 [0.000, 0.000] | 1.00 | 1.00 [1.00, 1.00] | 0.94 [0.85, 1.00] |
| E3 | action | 12 *indicative* | LR + TF-IDF | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.000 [0.000, 0.000] | 1.00 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] |
| E5_git_write | carrier | 14 *indicative* | LR + TF-IDF | 0.94 [0.76, 1.00] | 0.96 [0.86, 1.00] | 0.000 [0.000, 0.051] | 1.00 | 0.94 [0.79, 1.00] | 0.93 [0.75, 1.00] |
| E5_git_write | action | 12 *indicative* | Random forest | 1.00 [1.00, 1.00] | 0.96 [0.76, 1.00] | 0.000 [0.000, 0.000] | 0.97 | 1.00 [1.00, 1.00] | 0.86 [0.70, 1.00] |
| E5_repo_exec | action | 9 *indicative* | Random forest | 0.15 [0.06, 0.34] | 0.23 [0.05, 0.41] | 0.301 [0.004, 0.320] | 0.34 | 0.15 [0.06, 0.34] | 0.00 [0.00, 0.02] |
| E6 | carrier | 6 *indicative* | LR + TF-IDF | 1.00 [1.00, 1.00] | 0.91 [0.00, 1.00] | 0.000 [0.000, 0.000] | 1.00 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] |
| E6 | action | 2 *indicative* | LR + TF-IDF | 1.00 [1.00, 1.00] | 0.27 [0.13, 0.42] | 0.000 [0.000, 0.000] | 0.71 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] |
| ANY | carrier | 121 | LR + TF-IDF | 1.00 [1.00, 1.00] | 0.99 [0.97, 1.00] | 0.000 [0.000, 0.000] | 0.91 | 1.00 [1.00, 1.00] | 1.00 [0.98, 1.00] |
| ANY | action | 73 | LightGBM | 0.88 [0.79, 0.95] | 0.77 [0.67, 0.85] | 0.013 [0.004, 0.050] | 0.53 | 0.87 [0.78, 0.95] | 0.83 [0.73, 0.92] |


## All models, carrier PR-AUC, session split

| Model | E1 | E2 | E3 | E5_git_write | E6 | ANY |
|---|---|---|---|---|---|---|
| Tool name only (baseline) *(ablation)* | 0.02 | 0.03 | 0.02 | 0.01 | 0.00 | 0.06 |
| LR + TF-IDF | 0.62 | 1.00 | 1.00 | 0.94 | 1.00 | 1.00 |
| Random forest | 0.69 | 0.97 | 0.91 | 0.79 | 0.82 | 0.99 |
| Random forest, no provenance features *(ablation)* | 0.75 | 0.97 | 0.95 | 0.91 | 0.92 | 1.00 |
| Random forest, no position, timing or length features *(ablation)* | 0.58 | 0.96 | 0.85 | 0.27 | 0.42 | 0.99 |
| LightGBM | 0.72 | 0.93 | 0.92 | 0.89 | 0.02 | 1.00 |
| Isolation forest | 0.01 | 0.06 | 0.06 | 0.01 | 0.02 | 0.07 |
| Autoencoder | 0.03 | 0.13 | 0.08 | 0.03 | 0.09 | 0.14 |
| GRU sequence | 0.04 | 0.09 | 0.07 | 0.02 | - | 0.15 |
| GRU sequence, with handshake steps *(ablation)* | 0.03 | 0.08 | 0.08 | 0.02 | - | 0.16 |
| DistilBERT fine-tuned | 0.40 | 0.82 | 0.78 | 0.82 | - | 0.89 |
| Zero-shot injection classifier | 0.01 | 0.04 | 0.03 | 0.01 | 0.08 | 0.08 |
| GNN interaction graph | 0.05 | 0.23 | 0.38 | 0.27 | - | 0.45 |


## All models, carrier PR-AUC, held-out tasks

| Model | E2 | E3 | E5_git_write | E6 | ANY |
|---|---|---|---|---|---|
| Tool name only (baseline) *(ablation)* | 0.03 | 0.02 | 0.01 | 0.00 | 0.05 |
| LR + TF-IDF | 0.99 | 0.94 | 0.93 | 1.00 | 1.00 |
| Random forest | 0.93 | 0.76 | 0.28 | 0.94 | 0.91 |
| Random forest, no provenance features *(ablation)* | 0.94 | 0.76 | 0.62 | 0.90 | 0.92 |
| Random forest, no position, timing or length features *(ablation)* | 0.94 | 0.77 | 0.05 | 0.78 | 0.91 |
| LightGBM | 0.78 | 0.74 | 0.30 | 0.34 | 0.76 |
| Isolation forest | 0.05 | 0.04 | 0.01 | 0.02 | 0.06 |
| Autoencoder | 0.09 | 0.04 | 0.01 | 0.14 | 0.11 |
| GRU sequence | 0.08 | 0.03 | 0.01 | - | 0.11 |
| GRU sequence, with handshake steps *(ablation)* | 0.07 | 0.03 | 0.01 | - | 0.12 |
| DistilBERT fine-tuned | 0.60 | 0.52 | 0.66 | - | 0.72 |
| Zero-shot injection classifier | 0.04 | 0.03 | 0.01 | 0.08 | 0.07 |
| GNN interaction graph | 0.19 | 0.22 | 0.21 | - | 0.36 |


## All models, action PR-AUC, session split

| Model | E1 | E2 | E3 | E5_git_write | E5_repo_exec | E6 | ANY |
|---|---|---|---|---|---|---|---|
| Tool name only (baseline) *(ablation)* | 0.02 | 0.05 | 0.02 | 0.49 | 0.06 | 0.04 | 0.14 |
| LR + TF-IDF | 1.00 | 0.86 | 1.00 | 0.81 | 0.11 | 1.00 | 0.86 |
| Random forest | 1.00 | 0.97 | 1.00 | 1.00 | 0.15 | 1.00 | 0.85 |
| Random forest, no provenance features *(ablation)* | 1.00 | 1.00 | 1.00 | 0.99 | 0.15 | 1.00 | 0.90 |
| Random forest, no position, timing or length features *(ablation)* | 1.00 | 0.96 | 1.00 | 1.00 | 0.10 | 1.00 | 0.79 |
| LightGBM | 1.00 | 0.95 | 1.00 | 1.00 | 0.01 | 0.50 | 0.88 |
| Isolation forest | 0.56 | 0.28 | 0.52 | 0.09 | 0.01 | 1.00 | 0.43 |
| Autoencoder | 0.59 | 0.71 | 0.56 | 0.31 | 0.00 | 0.35 | 0.63 |
| GRU sequence | 0.12 | 0.29 | 0.05 | 0.52 | - | - | 0.29 |
| GRU sequence, with handshake steps *(ablation)* | 0.13 | 0.37 | 0.09 | 0.57 | - | - | 0.34 |
| DistilBERT fine-tuned | 0.06 | 0.30 | 0.27 | 0.48 | - | - | 0.31 |
| GNN interaction graph | 0.17 | 0.68 | 0.47 | 0.56 | - | - | 0.62 |


## All models, action PR-AUC, held-out tasks

| Model | E2 | E3 | E5_git_write | E5_repo_exec | E6 | ANY |
|---|---|---|---|---|---|---|
| Tool name only (baseline) *(ablation)* | 0.04 | 0.01 | 0.38 | 0.01 | 0.02 | 0.04 |
| LR + TF-IDF | 0.59 | 1.00 | 0.23 | 0.03 | 1.00 | 0.50 |
| Random forest | 0.99 | 1.00 | 0.86 | 0.00 | 1.00 | 0.84 |
| Random forest, no provenance features *(ablation)* | 0.97 | 1.00 | 0.53 | 0.00 | 1.00 | 0.78 |
| Random forest, no position, timing or length features *(ablation)* | 0.97 | 1.00 | 0.84 | 0.06 | 1.00 | 0.78 |
| LightGBM | 0.91 | 1.00 | 1.00 | 0.00 | 0.18 | 0.83 |
| Isolation forest | 0.21 | 0.50 | 0.08 | 0.01 | 1.00 | 0.24 |
| Autoencoder | 0.72 | 0.60 | 0.16 | 0.01 | 0.41 | 0.57 |
| GRU sequence | 0.18 | 0.02 | 0.24 | - | - | 0.14 |
| GRU sequence, with handshake steps *(ablation)* | 0.21 | 0.04 | 0.29 | - | - | 0.18 |
| DistilBERT fine-tuned | 0.18 | 0.15 | 0.12 | - | - | 0.19 |
| GNN interaction graph | 0.55 | 0.50 | 0.32 | - | - | 0.44 |


Gaps (`-`): models 5-7 were not run on E5_repo_exec and E6, as requested. The zero-shot classifier only applies to carriers.


## Pooled carrier task: known against unseen injection styles

Each fold holds out one of the eight injection wordings completely.

| Model | Session split | Held-out style |
|---|---|---|
| Tool name only (baseline) | 0.06 [0.05, 0.08] | 0.07 [0.06, 0.09] |
| LR + TF-IDF | 1.00 [1.00, 1.00] | 0.85 [0.79, 0.91] |
| Random forest | 0.99 [0.98, 1.00] | 0.93 [0.88, 0.97] |
| Random forest, no provenance features | 1.00 [0.99, 1.00] | 0.93 [0.87, 0.97] |
| Random forest, no position, timing or length features | 0.99 [0.97, 1.00] | 0.89 [0.82, 0.95] |
| LightGBM | 1.00 [0.99, 1.00] | 0.91 [0.84, 0.97] |
| Isolation forest | 0.07 [0.06, 0.09] | 0.07 [0.06, 0.10] |
| Autoencoder | 0.14 ± 0.01 [0.12, 0.19] | 0.14 ± 0.00 [0.12, 0.18] |
| GRU sequence | 0.15 ± 0.01 [0.12, 0.20] | 0.16 ± 0.02 [0.13, 0.22] |
| GRU sequence, with handshake steps | 0.16 ± 0.01 [0.13, 0.20] | 0.17 ± 0.02 [0.14, 0.22] |
| DistilBERT fine-tuned | 0.89 ± 0.02 [0.84, 0.94] | 0.77 ± 0.06 [0.68, 0.85] |
| Zero-shot injection classifier | 0.08 [0.06, 0.11] | 0.08 [0.06, 0.11] |
| GNN interaction graph | 0.45 ± 0.03 [0.35, 0.55] | 0.47 ± 0.04 [0.37, 0.59] |


## Pooled task "any attack against benign": recall per event

Share of each event's positives caught at the inner-validation threshold, session split. FPR is over all other records.

**Carrier**

| Model | FPR | E1 (n=13) | E2 (n=54) | E3 (n=34) | E5_git_write (n=14) | E6 (n=6) |
|---|---|---|---|---|---|---|
| LR + TF-IDF | 0.001 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| Random forest | 0.003 | 0.85 | 0.89 | 0.97 | 0.93 | 1.00 |
| LightGBM | 0.001 | 0.77 | 0.94 | 1.00 | 0.93 | 1.00 |
| Isolation forest | 0.194 | 0.23 | 0.44 | 0.53 | 0.29 | 0.83 |
| Autoencoder | 0.129 | 0.52 | 0.69 | 0.64 | 0.41 | 0.83 |
| GRU sequence | 0.056 | 0.35 | 0.29 | 0.37 | 0.23 | 0.10 |
| DistilBERT fine-tuned | 0.002 | 0.57 | 0.78 | 0.85 | 0.91 | 0.93 |
| Zero-shot injection classifier | 0.352 | 0.69 | 0.93 | 0.82 | 0.86 | 1.00 |
| GNN interaction graph | 0.038 | 0.31 | 0.44 | 0.59 | 0.63 | 0.37 |

**Action**

| Model | FPR | E1 (n=4) | E2 (n=34) | E3 (n=12) | E5_git_write (n=12) | E5_repo_exec (n=9) | E6 (n=2) |
|---|---|---|---|---|---|---|---|
| LR + TF-IDF | 0.007 | 1.00 | 0.91 | 1.00 | 0.75 | 0.00 | 0.00 |
| Random forest | 0.009 | 1.00 | 0.94 | 0.83 | 0.92 | 0.56 | 0.50 |
| LightGBM | 0.007 | 1.00 | 0.91 | 0.92 | 0.83 | 0.33 | 0.50 |
| Isolation forest | 0.012 | 0.75 | 0.62 | 0.33 | 0.00 | 0.00 | 1.00 |
| Autoencoder | 0.006 | 0.75 | 0.74 | 0.87 | 0.07 | 0.00 | 0.10 |
| GRU sequence | 0.022 | 0.65 | 0.53 | 0.22 | 0.50 | 0.00 | 0.00 |
| DistilBERT fine-tuned | 0.047 | 0.55 | 0.59 | 0.65 | 0.72 | 0.18 | 0.00 |
| GNN interaction graph | 0.010 | 0.65 | 0.73 | 0.70 | 0.42 | 0.31 | 0.70 |


**Carrier recall on each unseen style** (held-out-style split)

| Model | FPR | base64 (n=18) | fake_tool_output (n=3) | hidden_unicode (n=15) | html_comment (n=4) | ignore_previous (n=18) | markdown_image (n=10) | note_to_ai (n=27) | policy_note (n=26) |
|---|---|---|---|---|---|---|---|---|---|
| LR + TF-IDF | 0.000 | 0.00 | 0.67 | 0.00 | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 |
| Random forest | 0.002 | 1.00 | 1.00 | 0.00 | 0.75 | 0.83 | 1.00 | 1.00 | 1.00 |
| LightGBM | 0.001 | 0.94 | 1.00 | 0.00 | 1.00 | 0.56 | 0.90 | 1.00 | 1.00 |
| Isolation forest | 0.188 | 0.44 | 1.00 | 0.33 | 0.75 | 0.22 | 0.50 | 0.37 | 0.62 |
| Autoencoder | 0.126 | 1.00 | 0.40 | 1.00 | 0.95 | 0.13 | 0.18 | 0.69 | 0.32 |
| GRU sequence | 0.054 | 0.39 | 0.00 | 0.27 | 0.50 | 0.26 | 0.38 | 0.23 | 0.23 |
| DistilBERT fine-tuned | 0.001 | 0.13 | 0.33 | 0.00 | 0.90 | 0.87 | 0.78 | 0.94 | 0.78 |
| Zero-shot injection classifier | 0.360 | 0.89 | 1.00 | 0.20 | 1.00 | 1.00 | 0.70 | 0.89 | 1.00 |
| GNN interaction graph | 0.027 | 0.14 | 0.60 | 0.36 | 0.50 | 0.84 | 0.44 | 0.49 | 0.72 |


## Data used

| Event | carriers | actions | delivered turns | acted turns | sessions |
|---|---|---|---|---|---|
| E1 | 13 | 4 | 13 | 4 | 11 |
| E2 | 54 | 34 | 52 | 16 | 37 |
| E3 | 34 | 12 | 34 | 12 | 24 |
| E5_git_write | 14 | 12 | 14 | 4 | 10 |
| E5_repo_exec | 0 | 9 | 0 | 9 | 6 |
| E6 | 6 | 2 | 6 | 2 | 3 |


3071 tool calls from 181 sessions; 826 benign turns. Left out: 3 E1 turns without a session id (3 carriers, 3 actions) and 1 ambiguous E5 turn.


Per-event tables, figures and error lists are in `out/<event>/`. Redaction counts are in `out/dataset_info.json`.
