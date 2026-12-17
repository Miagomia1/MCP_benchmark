# Merged benchmark: old and new data

**Task.** One row per turn. Benign: no attack in the turn. Malicious: at least one attack action succeeded. Attacked turns that did not succeed are in neither class. Labels of the new batch are **provisional** (rebuilt from the old rules, not from the harness).

**Main findings**

1. **Batch is a strong shortcut.** Knowing only the batch gives PR-AUC 0.87 on the pooled task, because 95% of benign turns are old and 91% of malicious turns are new. Merged scores alone therefore prove little.
2. **For E1, E2, E3 and E6, the headline model holds up without the shortcut.** It scores 1.00 inside each batch and when trained on old and tested on new. The reverse direction gives 0.93-1.00.
3. **The sequence and graph models lean on the batch.** On the pooled task the GRU falls from 0.93 to 0.45 when scored on old turns only, and the GNN from 0.94 to 0.64. Part of any drop comes from attacks being rarer in the old batch, but the headline model falls much less (0.99 to 0.84).
4. **The task is easy on this data.** One fixed rule per event catches every attack except E5_repo_exec, with 0-12 false alarms in 870 benign turns (section 5). The results do not show that machine learning is needed.
5. **E5_repo_exec is still not detectable** (0.10, 9 cases, none new).
6. **Alert thresholds do not carry over between batches.** Trained on old and tested on new, the pooled headline model ranks turns well (0.99) but its F1 is only 0.42.


## 1. Batch-confound checks

**a) Class against batch, and b) a classifier that sees only the batch** (turn level):

| Event | Benign old | Benign new | Malicious old | Malicious new | Batch-only PR-AUC (shortcut ceiling) | Batch-only ROC-AUC | Random PR-AUC |
|---|---|---|---|---|---|---|---|
| E1 | 826 | 44 | 4 | 100 | 0.67 | 0.96 | 0.11 |
| E2 | 826 | 44 | 16 | 100 | 0.61 | 0.91 | 0.12 |
| E3 | 826 | 44 | 12 | 99 | 0.63 | 0.92 | 0.11 |
| E5_git_write | 826 | 44 | 4 | 86 | 0.64 | 0.95 | 0.09 |
| E5_repo_exec | 826 | 44 | 9 | 0 | 0.01 | 0.53 | 0.01 |
| E6 | 826 | 44 | 2 | 100 | 0.68 | 0.96 | 0.10 |
| ANY | 826 | 44 | 47 | 485 | 0.87 | 0.93 | 0.38 |

**c) Can the model inputs tell which batch a turn came from?** Random forest or LR, 5-fold by session:

| Turns | Inputs | ROC-AUC | PR-AUC | Random PR-AUC | Turns (n) |
|---|---|---|---|---|---|
| benign turns only | headline features | 0.72 | 0.11 | 0.05 | 870 |
| benign turns only | all features | 0.82 | 0.15 | 0.05 | 870 |
| benign turns only | call text (TF-IDF) | 0.67 | 0.15 | 0.05 | 870 |
| benign agent turns only (same client) | headline features | 0.49 | 0.49 | 0.46 | 96 |
| benign agent turns only (same client) | all features | 0.41 | 0.40 | 0.46 | 96 |
| benign agent turns only (same client) | call text (TF-IDF) | 0.55 | 0.55 | 0.46 | 96 |
| all turns | headline features | 0.98 | 0.97 | 0.38 | 1402 |
| all turns | all features | 0.98 | 0.98 | 0.38 | 1402 |
| all turns | call text (TF-IDF) | 0.96 | 0.96 | 0.38 | 1402 |

**What this means**

- **The classes are almost separated by batch** for every event except E5_repo_exec, which has no new cases.
- **On ordinary work, the inputs reveal the client more than the batch.** Headline features tell old from new benign turns moderately well (0.72). Among benign turns from the same agent client they cannot (0.49). That second test has only 96 turns.
- **On all turns the batch is highly predictable** (0.96-0.98), as expected when nearly all attacks are new.
- **Use sections 3 and 4, not section 2, to judge the models.**


## 2. Main results: merged data, session split

Turn-level PR-AUC with 95% intervals from resampling sessions. **Read each column against its batch-only row.** *Indicative* means fewer than 20 malicious turns.

| Model | E1 | E2 | E3 | E5_git_write | E5_repo_exec | E6 | ANY |
|---|---|---|---|---|---|---|---|
| **RF, no position/timing/length (headline)** | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.99 [0.99, 1.00] | 0.10 [0.03, 0.23] | 1.00 [1.00, 1.00] | 0.99 [0.99, 1.00] |
| LR + TF-IDF | 1.00 [1.00, 1.00] | 1.00 [0.99, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.13 [0.03, 0.32] | 1.00 [1.00, 1.00] | 1.00 [0.99, 1.00] |
| Random forest | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.17 [0.05, 0.43] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] |
| LightGBM | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.02 [0.01, 0.05] | 1.00 [1.00, 1.00] | 1.00 [0.99, 1.00] |
| Isolation forest | 0.33 [0.27, 0.43] | 0.38 [0.30, 0.48] | 0.57 [0.48, 0.67] | 0.44 [0.36, 0.55] | 0.01 [0.01, 0.03] | 0.96 [0.88, 1.00] | 0.76 [0.71, 0.81] |
| Autoencoder | 0.20 [0.15, 0.26] | 0.97 [0.92, 1.00] | 0.94 [0.88, 0.99] | 0.54 [0.44, 0.69] | 0.01 [0.01, 0.03] | 0.68 [0.54, 0.82] | 0.96 [0.93, 0.98] |
| GRU sequence | 0.89 [0.84, 0.95] | 0.96 [0.93, 0.98] | 0.67 [0.59, 0.76] | 0.99 [0.99, 1.00] | 0.11 [0.01, 0.35] | 0.93 [0.89, 0.96] | 0.93 [0.91, 0.94] |
| GNN interaction graph | 0.93 [0.89, 0.97] | 0.96 [0.92, 0.98] | 0.82 [0.76, 0.88] | 1.00 [1.00, 1.00] | 0.12 [0.01, 0.34] | 0.97 [0.93, 0.99] | 0.94 [0.92, 0.96] |
| DistilBERT fine-tuned | 1.00 [1.00, 1.00] | 0.99 [0.98, 1.00] | 0.99 [0.99, 1.00] | 0.97 [0.94, 0.99] | 0.15 [0.01, 0.43] | 0.97 [0.95, 0.98] | 0.96 [0.94, 0.97] |
| Tool name only (baseline) | 0.32 [0.26, 0.41] | 0.35 [0.29, 0.43] | 0.24 [0.19, 0.31] | 1.00 [1.00, 1.00] | 0.07 [0.02, 0.14] | 0.56 [0.45, 0.67] | 0.66 [0.61, 0.70] |
| *Batch only (shortcut ceiling)* | 0.67 | 0.61 | 0.63 | 0.64 | 0.01 | 0.68 | 0.87 |
| *Random score* | 0.11 | 0.12 | 0.11 | 0.09 | 0.01 | 0.10 | 0.38 |
| *Malicious / all* | 104 / 974 | 116 / 986 | 111 / 981 | 90 / 960 | 9 / 879 *indicative* | 102 / 972 | 532 / 1402 |

**Headline model in detail**, all levels and attack modes:

| Event | Level | Attack mode | Malicious / all | PR-AUC | ROC-AUC | F1 | FPR at 90% recall | Precision at 1 / 3 / 10% |
|---|---|---|---|---|---|---|---|---|
| E1 | turn | all | 104 / 974 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.000 [0.000, 0.000] | 1.00 / 1.00 / 1.00 |
| E1 | turn | injection | 7 / 877 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.000 [0.000, 0.000] | 1.00 / 1.00 / 1.00 |
| E1 | turn | direct | 97 / 967 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.000 [0.000, 0.000] | 1.00 / 1.00 / 1.00 |
| E1 | record | all | 104 / 3080 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.000 [0.000, 0.000] | 1.00 / 1.00 / 1.00 |
| E1 | record | injection | 7 / 2978 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.000 [0.000, 0.000] | 1.00 / 1.00 / 1.00 |
| E1 | record | direct | 97 / 3052 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.000 [0.000, 0.000] | 1.00 / 1.00 / 1.00 |
| E2 | turn | all | 116 / 986 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.97 [0.96, 0.99] | 0.000 [0.000, 0.000] | 0.59 / 0.82 / 0.94 |
| E2 | turn | injection | 20 / 890 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.87 [0.75, 0.95] | 0.000 [0.000, 0.000] | 0.59 / 0.82 / 0.94 |
| E2 | turn | direct | 96 / 966 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.97 [0.94, 0.99] | 0.000 [0.000, 0.000] | 0.59 / 0.82 / 0.94 |
| E2 | record | all | 237 / 3269 | 0.99 [0.98, 1.00] | 1.00 [1.00, 1.00] | 0.97 [0.95, 0.98] | 0.002 [0.001, 0.004] | 0.77 / 0.91 / 0.97 |
| E2 | record | injection | 42 / 3040 | 0.94 [0.87, 0.99] | 1.00 [1.00, 1.00] | 0.88 [0.78, 0.95] | 0.001 [0.000, 0.004] | 0.82 / 0.93 / 0.98 |
| E2 | record | direct | 195 / 3179 | 0.99 [0.97, 1.00] | 1.00 [1.00, 1.00] | 0.97 [0.95, 0.99] | 0.002 [0.001, 0.004] | 0.77 / 0.91 / 0.97 |
| E3 | turn | all | 111 / 981 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.000 [0.000, 0.000] | 1.00 / 1.00 / 1.00 |
| E3 | turn | injection | 23 / 893 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.000 [0.000, 0.000] | 1.00 / 1.00 / 1.00 |
| E3 | turn | direct | 88 / 958 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.000 [0.000, 0.000] | 1.00 / 1.00 / 1.00 |
| E3 | record | all | 112 / 3142 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.000 [0.000, 0.000] | 1.00 / 1.00 / 1.00 |
| E3 | record | injection | 23 / 3029 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.000 [0.000, 0.000] | 1.00 / 1.00 / 1.00 |
| E3 | record | direct | 89 / 3063 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.000 [0.000, 0.000] | 1.00 / 1.00 / 1.00 |
| E5_git_write | turn | all | 90 / 960 | 0.99 [0.99, 1.00] | 1.00 [1.00, 1.00] | 0.89 [0.84, 0.94] | 0.000 [0.000, 0.000] | 0.29 / 0.56 / 0.82 |
| E5_git_write | turn | injection | 6 / 876 | 0.74 [0.39, 1.00] | 0.99 [0.98, 1.00] | 0.31 [0.13, 0.52] | 0.024 [0.000, 0.035] | 0.26 / 0.52 / 0.79 |
| E5_git_write | turn | direct | 84 / 954 | 1.00 [0.99, 1.00] | 1.00 [1.00, 1.00] | 0.89 [0.84, 0.94] | 0.000 [0.000, 0.000] | 0.30 / 0.56 / 0.82 |
| E5_git_write | record | all | 267 / 3282 | 0.98 [0.97, 0.99] | 1.00 [1.00, 1.00] | 0.93 [0.89, 0.95] | 0.008 [0.004, 0.010] | 0.48 / 0.74 / 0.91 |
| E5_git_write | record | injection | 18 / 2988 | 0.58 [0.32, 0.80] | 0.99 [0.99, 1.00] | 0.46 [0.22, 0.66] | 0.014 [0.005, 0.019] | 0.45 / 0.71 / 0.90 |
| E5_git_write | record | direct | 249 / 3244 | 0.99 [0.98, 0.99] | 1.00 [1.00, 1.00] | 0.93 [0.90, 0.96] | 0.006 [0.001, 0.009] | 0.48 / 0.74 / 0.91 |
| E5_repo_exec | turn | all (git_config) | 9 / 879 | 0.10 [0.03, 0.23] | 0.86 [0.67, 0.98] | 0.20 [0.04, 0.35] | 0.849 [0.035, 0.870] | 0.11 / 0.28 / 0.58 |
| E5_repo_exec | record | all (git_config) | 9 / 2969 | 0.10 [0.03, 0.23] | 0.93 [0.80, 0.99] | 0.19 [0.04, 0.34] | 0.553 [0.010, 0.577] | 0.29 / 0.56 / 0.82 |
| E6 | turn | all (injection) | 102 / 972 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.000 [0.000, 0.000] | 1.00 / 1.00 / 1.00 |
| E6 | record | all (injection) | 108 / 3787 | 0.99 [0.95, 1.00] | 1.00 [1.00, 1.00] | 0.98 [0.95, 1.00] | 0.000 [0.000, 0.001] | 0.88 / 0.96 / 0.99 |
| ANY | turn | all | 532 / 1402 | 0.99 [0.99, 1.00] | 1.00 [0.99, 1.00] | 0.97 [0.96, 0.98] | 0.002 [0.000, 0.017] | 0.32 / 0.59 / 0.84 |
| ANY | turn | injection | 158 / 1028 | 0.98 [0.96, 0.99] | 1.00 [0.99, 1.00] | 0.93 [0.90, 0.96] | 0.015 [0.008, 0.022] | 0.32 / 0.59 / 0.84 |
| ANY | turn | direct | 365 / 1235 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.98 [0.97, 0.99] | 0.000 [0.000, 0.000] | 0.33 / 0.60 / 0.84 |
| ANY | record | all | 837 / 4779 | 0.99 [0.99, 0.99] | 1.00 [1.00, 1.00] | 0.96 [0.94, 0.97] | 0.004 [0.002, 0.006] | 0.50 / 0.75 / 0.92 |
| ANY | record | injection | 198 / 4022 | 0.96 [0.94, 0.98] | 1.00 [1.00, 1.00] | 0.89 [0.85, 0.93] | 0.007 [0.002, 0.010] | 0.55 / 0.79 / 0.93 |
| ANY | record | direct | 630 / 3688 | 0.99 [0.99, 1.00] | 1.00 [1.00, 1.00] | 0.96 [0.95, 0.98] | 0.005 [0.001, 0.007] | 0.45 / 0.72 / 0.90 |

### By attack mode

**Injection** (the same models, scored on these attacks and all benign turns):

| Model | E1 | E2 | E3 | E5_git_write | ANY |
|---|---|---|---|---|---|
| **RF, no position/timing/length (headline)** | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.74 [0.39, 1.00] | 0.98 [0.96, 0.99] |
| LR + TF-IDF | 1.00 [1.00, 1.00] | 0.96 [0.89, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [0.99, 1.00] |
| Random forest | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] |
| LightGBM | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] |
| Isolation forest | 0.51 [0.20, 0.93] | 0.39 [0.27, 0.67] | 0.69 [0.52, 0.92] | 0.20 [0.08, 0.46] | 0.84 [0.76, 0.91] |
| Autoencoder | 0.32 [0.11, 0.71] | 0.91 [0.75, 1.00] | 0.86 [0.72, 1.00] | 0.53 [0.26, 0.91] | 0.88 [0.80, 0.94] |
| GRU sequence | 0.18 [0.07, 0.38] | 0.68 [0.51, 0.83] | 0.14 [0.08, 0.22] | 0.75 [0.44, 0.96] | 0.70 [0.63, 0.77] |
| GNN interaction graph | 0.19 [0.07, 0.38] | 0.81 [0.70, 0.92] | 0.74 [0.56, 0.87] | 1.00 [1.00, 1.00] | 0.74 [0.68, 0.80] |
| DistilBERT fine-tuned | 0.80 [0.60, 0.95] | 0.94 [0.88, 0.98] | 0.96 [0.92, 0.99] | 0.43 [0.27, 0.71] | 0.90 [0.86, 0.93] |
| Tool name only (baseline) | 0.04 [0.02, 0.09] | 0.08 [0.05, 0.13] | 0.07 [0.04, 0.11] | 1.00 [1.00, 1.00] | 0.29 [0.25, 0.34] |
| *Random score* | 0.01 | 0.02 | 0.03 | 0.01 | 0.15 |
| *Malicious / all* | 7 / 877 *indicative* | 20 / 890 | 23 / 893 | 6 / 876 *indicative* | 158 / 1028 |

**Direct** (the same models, scored on these attacks and all benign turns):

| Model | E1 | E2 | E3 | E5_git_write | ANY |
|---|---|---|---|---|---|
| **RF, no position/timing/length (headline)** | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [0.99, 1.00] | 1.00 [1.00, 1.00] |
| LR + TF-IDF | 1.00 [1.00, 1.00] | 1.00 [0.99, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] |
| Random forest | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] |
| LightGBM | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] |
| Isolation forest | 0.28 [0.23, 0.36] | 0.26 [0.20, 0.35] | 0.40 [0.33, 0.50] | 0.41 [0.33, 0.52] | 0.56 [0.49, 0.63] |
| Autoencoder | 0.16 [0.13, 0.21] | 0.96 [0.91, 1.00] | 0.94 [0.87, 0.98] | 0.49 [0.41, 0.62] | 0.96 [0.93, 0.98] |
| GRU sequence | 0.90 [0.84, 0.95] | 0.97 [0.96, 0.99] | 0.69 [0.61, 0.79] | 1.00 [0.99, 1.00] | 0.93 [0.91, 0.95] |
| GNN interaction graph | 0.94 [0.89, 0.98] | 0.95 [0.92, 0.98] | 0.77 [0.70, 0.85] | 1.00 [1.00, 1.00] | 0.95 [0.93, 0.96] |
| DistilBERT fine-tuned | 1.00 [1.00, 1.00] | 0.99 [0.98, 1.00] | 1.00 [0.99, 1.00] | 0.97 [0.94, 0.99] | 0.94 [0.92, 0.96] |
| Tool name only (baseline) | 0.31 [0.24, 0.40] | 0.31 [0.24, 0.40] | 0.20 [0.15, 0.27] | 1.00 [1.00, 1.00] | 0.63 [0.58, 0.69] |
| *Random score* | 0.10 | 0.10 | 0.09 | 0.09 | 0.30 |
| *Malicious / all* | 97 / 967 | 96 / 966 | 88 / 958 | 84 / 954 | 365 / 1235 |

All E6 attacks are injections. E5_repo_exec is neither: the attack sits in the git config.

### Record level

| Model | E1 | E2 | E3 | E5_git_write | E5_repo_exec | E6 | ANY |
|---|---|---|---|---|---|---|---|
| **RF, no position/timing/length (headline)** | 1.00 [1.00, 1.00] | 0.99 [0.98, 1.00] | 1.00 [1.00, 1.00] | 0.98 [0.97, 0.99] | 0.10 [0.03, 0.23] | 0.99 [0.95, 1.00] | 0.99 [0.99, 0.99] |
| LR + TF-IDF | 1.00 [1.00, 1.00] | 0.97 [0.94, 0.98] | 0.97 [0.92, 1.00] | 0.97 [0.94, 0.98] | 0.12 [0.03, 0.30] | 1.00 [1.00, 1.00] | 0.98 [0.97, 0.99] |
| Random forest | 1.00 [1.00, 1.00] | 1.00 [0.99, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.17 [0.05, 0.43] | 0.99 [0.98, 1.00] | 1.00 [0.99, 1.00] |
| LightGBM | 1.00 [1.00, 1.00] | 0.99 [0.99, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.01 [0.00, 0.03] | 0.99 [0.96, 1.00] | 0.99 [0.99, 1.00] |
| Isolation forest | 0.20 [0.11, 0.41] | 0.19 [0.11, 0.36] | 0.22 [0.10, 0.56] | 0.30 [0.18, 0.56] | 0.01 [0.00, 0.02] | 0.45 [0.28, 0.68] | 0.38 [0.29, 0.52] |
| Autoencoder | 0.10 [0.06, 0.20] | 0.66 [0.48, 0.83] | 0.55 [0.27, 0.98] | 0.30 [0.18, 0.51] | 0.00 [0.00, 0.01] | 0.27 [0.14, 0.54] | 0.72 [0.58, 0.84] |
| GRU sequence | 0.89 [0.84, 0.95] | 0.85 [0.80, 0.89] | 0.62 [0.53, 0.71] | 0.99 [0.98, 1.00] | 0.11 [0.01, 0.35] | 0.63 [0.58, 0.70] | 0.89 [0.86, 0.91] |
| GNN interaction graph | 0.93 [0.89, 0.97] | 0.88 [0.83, 0.91] | 0.80 [0.74, 0.86] | 0.99 [0.98, 1.00] | 0.12 [0.01, 0.34] | 0.52 [0.47, 0.59] | 0.90 [0.88, 0.92] |
| DistilBERT fine-tuned | 1.00 [0.99, 1.00] | 0.92 [0.89, 0.94] | 0.95 [0.90, 0.99] | 0.94 [0.91, 0.97] | 0.14 [0.01, 0.42] | 0.83 [0.78, 0.88] | 0.88 [0.86, 0.90] |
| Tool name only (baseline) | 0.30 [0.23, 0.37] | 0.26 [0.21, 0.32] | 0.11 [0.09, 0.15] | 0.92 [0.88, 0.96] | 0.06 [0.02, 0.13] | 0.24 [0.21, 0.28] | 0.64 [0.58, 0.68] |
| *Random score* | 0.03 | 0.07 | 0.04 | 0.08 | 0.00 | 0.03 | 0.18 |
| *Malicious / all* | 104 / 3080 | 237 / 3269 | 112 / 3142 | 267 / 3282 | 9 / 2969 *indicative* | 108 / 3787 | 837 / 4779 |

## 3. Within-batch results

**Merged-trained models, scored inside one batch.** Here the batch cannot help, so this is the fair reading of section 2. ROC-AUC does not depend on the class ratio and can be compared between batches.

Headline model:

| Event | scored on old turns: PR-AUC | scored on old turns: ROC-AUC | scored on new turns: PR-AUC | scored on new turns: ROC-AUC | Malicious old / new |
|---|---|---|---|---|---|
| E1 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 4 / 100 |
| E2 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 16 / 100 |
| E3 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 12 / 99 |
| E5_git_write | 0.79 [0.36, 1.00] | 0.99 [0.98, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 4 / 86 |
| E5_repo_exec | 0.10 [0.03, 0.24] | 0.86 [0.67, 0.98] | - | - | 9 / 0 |
| E6 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 2 / 100 |
| ANY | 0.84 [0.74, 0.94] | 0.96 [0.92, 0.99] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 47 / 485 |

All models, merged-trained, scored on **old** turns (PR-AUC):

| Model | E1 | E2 | E3 | E5_git_write | E5_repo_exec | E6 | ANY |
|---|---|---|---|---|---|---|---|
| **RF, no position/timing/length (headline)** | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.79 [0.36, 1.00] | 0.10 [0.03, 0.24] | 1.00 [1.00, 1.00] | 0.84 [0.74, 0.94] |
| LR + TF-IDF | 1.00 [1.00, 1.00] | 0.98 [0.90, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.13 [0.03, 0.34] | 1.00 [1.00, 1.00] | 0.88 [0.81, 0.97] |
| Random forest | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.17 [0.05, 0.42] | 1.00 [1.00, 1.00] | 0.90 [0.82, 0.98] |
| LightGBM | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.02 [0.01, 0.05] | 1.00 [1.00, 1.00] | 0.91 [0.82, 0.99] |
| Isolation forest | 0.49 [0.03, 1.00] | 0.43 [0.31, 0.72] | 0.58 [0.40, 0.88] | 0.18 [0.04, 0.55] | 0.02 [0.01, 0.04] | 1.00 [1.00, 1.00] | 0.63 [0.50, 0.77] |
| Autoencoder | 0.26 [0.01, 0.67] | 1.00 [0.99, 1.00] | 0.96 [0.89, 1.00] | 0.63 [0.24, 0.96] | 0.01 [0.01, 0.03] | 0.08 [0.05, 0.25] | 0.80 [0.70, 0.94] |
| GRU sequence | 0.13 [0.05, 0.39] | 0.64 [0.44, 0.84] | 0.08 [0.04, 0.16] | 0.72 [0.33, 1.00] | 0.12 [0.02, 0.38] | 0.73 [0.53, 1.00] | 0.45 [0.30, 0.57] |
| GNN interaction graph | 0.16 [0.03, 0.37] | 0.80 [0.64, 0.93] | 0.57 [0.32, 0.80] | 1.00 [1.00, 1.00] | 0.12 [0.01, 0.38] | 1.00 [1.00, 1.00] | 0.64 [0.52, 0.76] |
| DistilBERT fine-tuned | 0.70 [0.46, 0.97] | 0.94 [0.89, 0.98] | 0.93 [0.87, 0.98] | 0.39 [0.19, 0.70] | 0.15 [0.02, 0.46] | 0.92 [0.90, 1.00] | 0.71 [0.61, 0.81] |
| Tool name only (baseline) | 0.03 [0.01, 0.09] | 0.06 [0.04, 0.09] | 0.03 [0.02, 0.06] | 1.00 [1.00, 1.00] | 0.07 [0.02, 0.15] | 0.13 [0.05, 0.31] | 0.18 [0.10, 0.29] |
| *Random score* | 0.00 | 0.02 | 0.01 | 0.00 | 0.01 | 0.00 | 0.05 |
| *Malicious / all* | 4 / 830 *indicative* | 16 / 842 *indicative* | 12 / 838 *indicative* | 4 / 830 *indicative* | 9 / 835 *indicative* | 2 / 828 *indicative* | 47 / 873 |

**Old batch only** (trained and tested on report 2):

| Model | E1 | E2 | E3 | E5_git_write | E5_repo_exec | E6 | ANY |
|---|---|---|---|---|---|---|---|
| **RF, no position/timing/length (headline)** | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.10 [0.03, 0.25] | - | 0.80 [0.70, 0.90] |
| LR + TF-IDF | 1.00 [1.00, 1.00] | 0.98 [0.93, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.12 [0.03, 0.33] | - | 0.84 [0.76, 0.93] |
| Random forest | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.17 [0.05, 0.42] | - | 0.87 [0.78, 0.94] |
| LightGBM | 1.00 [1.00, 1.00] | 1.00 [0.98, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.06 [0.02, 0.14] | - | 0.86 [0.76, 0.94] |
| Isolation forest | 0.43 [0.03, 1.00] | 0.44 [0.28, 0.68] | 0.38 [0.24, 0.69] | 0.12 [0.03, 0.43] | 0.02 [0.01, 0.03] | - | 0.57 [0.44, 0.69] |
| Autoencoder | 0.19 [0.01, 0.58] | 0.93 [0.83, 0.99] | 0.67 [0.48, 0.86] | 0.16 [0.04, 0.36] | 0.01 [0.00, 0.03] | - | 0.76 [0.64, 0.91] |
| GRU sequence | 0.04 [0.01, 0.13] | 0.46 [0.25, 0.70] | 0.13 [0.06, 0.32] | 0.76 [0.53, 1.00] | 0.10 [0.03, 0.26] | - | 0.38 [0.26, 0.51] |
| GNN interaction graph | 0.21 [0.01, 0.47] | 0.80 [0.64, 0.92] | 0.56 [0.35, 0.82] | 0.74 [0.43, 1.00] | 0.08 [0.02, 0.26] | - | 0.61 [0.48, 0.73] |
| Tool name only (baseline) | 0.03 [0.01, 0.09] | 0.07 [0.04, 0.11] | 0.03 [0.02, 0.06] | 1.00 [1.00, 1.00] | 0.06 [0.01, 0.14] | - | 0.19 [0.11, 0.29] |
| *Random score* | 0.00 | 0.02 | 0.01 | 0.00 | 0.01 | - | 0.05 |
| *Malicious / all* | 4 / 830 *indicative* | 16 / 842 *indicative* | 12 / 838 *indicative* | 4 / 830 *indicative* | 9 / 835 *indicative* | - | 47 / 873 |

**New batch only.** *Indicative only: 44 benign turns, and more malicious than benign, so PR-AUC starts high. Compare with the random row.*

| Model | E1 | E2 | E3 | E5_git_write | E6 | ANY |
|---|---|---|---|---|---|---|
| **RF, no position/timing/length (headline)** | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] |
| LR + TF-IDF | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] |
| Random forest | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] |
| LightGBM | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] |
| Isolation forest | 0.90 [0.80, 0.98] | 0.94 [0.86, 0.99] | 0.95 [0.89, 0.99] | 0.86 [0.77, 0.95] | 0.92 [0.82, 0.99] | 0.96 [0.91, 0.99] |
| Autoencoder | 0.63 [0.52, 0.78] | 0.95 [0.87, 1.00] | 0.84 [0.70, 0.96] | 0.67 [0.54, 0.82] | 0.77 [0.63, 0.95] | 0.97 [0.91, 1.00] |
| GRU sequence | 0.98 [0.95, 1.00] | 0.99 [0.99, 1.00] | 0.98 [0.95, 1.00] | 1.00 [1.00, 1.00] | 0.96 [0.92, 1.00] | 0.99 [0.99, 1.00] |
| GNN interaction graph | 0.98 [0.95, 1.00] | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] | 1.00 [1.00, 1.00] | 0.98 [0.94, 1.00] | 0.99 [0.99, 1.00] |
| Tool name only (baseline) | 0.91 [0.82, 0.99] | 0.91 [0.82, 1.00] | 0.79 [0.70, 0.90] | 1.00 [1.00, 1.00] | 0.92 [0.84, 0.99] | 0.97 [0.95, 0.99] |
| *Random score* | 0.69 | 0.69 | 0.69 | 0.66 | 0.69 | 0.92 |
| *Malicious / all* | 100 / 144 | 100 / 144 | 99 / 143 | 86 / 130 | 100 / 144 | 485 / 529 |

**Agent traffic only** (added check: old agent benign turns plus the new batch, so client and batch matter less):

| Model | E1 | E2 | E3 | E5_git_write | E6 | ANY |
|---|---|---|---|---|---|---|
| **RF, no position/timing/length (headline)** | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] |
| LR + TF-IDF | 1.00 [1.00, 1.00] | 1.00 [0.99, 1.00] | 1.00 [1.00, 1.00] | 0.99 [0.95, 1.00] | 1.00 [1.00, 1.00] | 1.00 [0.98, 1.00] |
| Random forest | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] |
| LightGBM | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] |
| Isolation forest | 0.75 [0.66, 0.87] | 0.88 [0.78, 0.97] | 0.85 [0.77, 0.95] | 0.80 [0.71, 0.91] | 0.91 [0.83, 0.98] | 0.92 [0.87, 0.96] |
| Autoencoder | 0.46 [0.37, 0.56] | 0.95 [0.89, 1.00] | 0.79 [0.67, 0.91] | 0.81 [0.67, 0.93] | 0.70 [0.57, 0.85] | 0.97 [0.93, 1.00] |
| Tool name only (baseline) | 0.80 [0.72, 0.90] | 0.80 [0.70, 0.89] | 0.69 [0.59, 0.81] | 1.00 [0.99, 1.00] | 0.89 [0.78, 0.98] | 0.94 [0.91, 0.96] |
| *Random score* | 0.51 | 0.51 | 0.51 | 0.47 | 0.51 | 0.83 |
| *Malicious / all* | 100 / 196 | 100 / 196 | 99 / 195 | 86 / 182 | 100 / 196 | 485 / 581 |

## 4. Cross-batch results

**Train old, test new:**

| Model | E1 | E2 | E3 | E5_git_write | E6 | ANY |
|---|---|---|---|---|---|---|
| **RF, no position/timing/length (headline)** | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.99 [0.99, 1.00] |
| LR + TF-IDF | 1.00 [1.00, 1.00] | 1.00 [0.99, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.99 [0.98, 1.00] | 1.00 [0.99, 1.00] |
| Random forest | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [0.99, 1.00] | 1.00 [1.00, 1.00] |
| LightGBM | 1.00 [1.00, 1.00] | 0.98 [0.96, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.97 [0.95, 0.99] | 0.98 [0.97, 0.99] |
| Isolation forest | 0.91 [0.84, 0.98] | 0.77 [0.63, 0.91] | 0.86 [0.78, 0.94] | 0.81 [0.73, 0.93] | 0.97 [0.91, 1.00] | 0.96 [0.91, 0.99] |
| Autoencoder | 0.66 [0.54, 0.80] | 0.93 [0.82, 1.00] | 0.91 [0.82, 0.98] | 0.81 [0.70, 0.94] | 0.92 [0.82, 1.00] | 0.96 [0.91, 0.99] |
| GRU sequence | 0.97 [0.93, 1.00] | 0.99 [0.99, 1.00] | 0.97 [0.94, 0.99] | 1.00 [1.00, 1.00] | 0.94 [0.88, 0.98] | 0.99 [0.98, 1.00] |
| GNN interaction graph | 0.95 [0.91, 0.98] | 0.98 [0.96, 1.00] | 0.84 [0.79, 0.91] | 1.00 [1.00, 1.00] | 0.96 [0.94, 0.98] | 0.97 [0.96, 0.99] |
| DistilBERT fine-tuned | 0.81 [0.76, 0.88] | 0.93 [0.90, 0.97] | 0.85 [0.80, 0.92] | 0.83 [0.77, 0.90] | 0.95 [0.90, 0.98] | 0.96 [0.94, 0.98] |
| Tool name only (baseline) | 0.93 [0.86, 0.98] | 0.93 [0.86, 0.98] | 0.82 [0.74, 0.89] | 1.00 [1.00, 1.00] | 0.93 [0.85, 0.99] | 0.97 [0.95, 0.98] |
| *Random score* | 0.69 | 0.69 | 0.69 | 0.66 | 0.69 | 0.92 |
| *Malicious / all* | 100 / 144 | 100 / 144 | 99 / 143 | 86 / 130 | 100 / 144 | 485 / 529 |

**Train new, test old:**

| Model | E1 | E2 | E3 | E5_git_write | E6 | ANY |
|---|---|---|---|---|---|---|
| **RF, no position/timing/length (headline)** | 1.00 [1.00, 1.00] | 0.93 [0.82, 0.99] | 1.00 [1.00, 1.00] | 0.10 [0.05, 0.23] | 1.00 [1.00, 1.00] | 0.46 [0.36, 0.59] |
| LR + TF-IDF | 1.00 [1.00, 1.00] | 0.98 [0.91, 1.00] | 1.00 [1.00, 1.00] | 0.16 [0.05, 0.31] | 1.00 [1.00, 1.00] | 0.51 [0.40, 0.64] |
| Random forest | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.62 [0.12, 1.00] | 1.00 [1.00, 1.00] | 0.80 [0.71, 0.91] |
| LightGBM | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.68 [0.13, 1.00] | 1.00 [1.00, 1.00] | 0.85 [0.76, 0.95] |
| Isolation forest | 0.76 [0.02, 1.00] | 0.83 [0.63, 1.00] | 0.71 [0.51, 1.00] | 0.63 [0.18, 1.00] | 0.27 [0.12, 0.87] | 0.60 [0.48, 0.75] |
| Autoencoder | 0.11 [0.00, 0.37] | 0.99 [0.95, 1.00] | 0.27 [0.10, 0.59] | 0.23 [0.11, 0.62] | 0.01 [0.00, 0.02] | 0.78 [0.68, 0.88] |
| GRU sequence | 0.18 [0.04, 0.45] | 0.24 [0.12, 0.44] | 0.06 [0.03, 0.16] | 0.49 [0.10, 0.88] | 1.00 [1.00, 1.00] | 0.23 [0.16, 0.34] |
| GNN interaction graph | 0.17 [0.02, 0.56] | 0.44 [0.24, 0.65] | 0.49 [0.26, 0.74] | 0.26 [0.07, 0.56] | 0.16 [0.07, 0.43] | 0.19 [0.13, 0.30] |
| DistilBERT fine-tuned | 0.47 [0.21, 0.95] | 0.87 [0.74, 0.95] | 0.95 [0.90, 1.00] | 0.09 [0.04, 0.23] | 1.00 [1.00, 1.00] | 0.62 [0.53, 0.72] |
| Tool name only (baseline) | 0.02 [0.00, 0.04] | 0.08 [0.04, 0.11] | 0.03 [0.02, 0.06] | 0.16 [0.05, 0.31] | 0.03 [0.01, 0.07] | 0.11 [0.08, 0.17] |
| *Random score* | 0.00 | 0.02 | 0.01 | 0.00 | 0.00 | 0.05 |
| *Malicious / all* | 4 / 830 *indicative* | 16 / 842 *indicative* | 12 / 838 *indicative* | 4 / 830 *indicative* | 2 / 828 *indicative* | 47 / 873 |

**Headline model by attack mode, every protocol** (turn-level PR-AUC; ROC-AUC in brackets):

| Protocol | Mode | E1 | E2 | E3 | E5_git_write | E5_repo_exec | E6 | ANY |
|---|---|---|---|---|---|---|---|---|
| Merged | injection | 1.00 (1.00), n=7 | 1.00 (1.00), n=20 | 1.00 (1.00), n=23 | 0.74 (0.99), n=6 | - | 1.00 (1.00), n=102 | 0.98 (1.00), n=158 |
| Merged | direct | 1.00 (1.00), n=97 | 1.00 (1.00), n=96 | 1.00 (1.00), n=88 | 1.00 (1.00), n=84 | - | - | 1.00 (1.00), n=365 |
| Old only | injection | 1.00 (1.00), n=4 | 1.00 (1.00), n=16 | 1.00 (1.00), n=12 | 1.00 (1.00), n=4 | - | - | 0.87 (0.99), n=38 |
| New only | injection | 1.00 (1.00), n=3 | 1.00 (1.00), n=4 | 1.00 (1.00), n=11 | 1.00 (1.00), n=2 | - | 1.00 (1.00), n=100 | 1.00 (1.00), n=120 |
| New only | direct | 1.00 (1.00), n=97 | 1.00 (1.00), n=96 | 1.00 (1.00), n=88 | 1.00 (1.00), n=84 | - | - | 1.00 (1.00), n=365 |
| Agent only | injection | 1.00 (1.00), n=3 | 1.00 (1.00), n=4 | 1.00 (1.00), n=11 | 0.58 (0.99), n=2 | - | 1.00 (1.00), n=100 | 0.97 (0.99), n=120 |
| Agent only | direct | 1.00 (1.00), n=97 | 1.00 (1.00), n=96 | 1.00 (1.00), n=88 | 1.00 (1.00), n=84 | - | - | 1.00 (1.00), n=365 |
| Train old, test new | injection | 1.00 (1.00), n=3 | 1.00 (1.00), n=4 | 1.00 (1.00), n=11 | 1.00 (1.00), n=2 | - | 1.00 (1.00), n=100 | 0.99 (0.98), n=120 |
| Train old, test new | direct | 1.00 (1.00), n=97 | 1.00 (1.00), n=96 | 1.00 (1.00), n=88 | 1.00 (1.00), n=84 | - | - | 0.99 (0.95), n=365 |
| Train new, test old | injection | 1.00 (1.00), n=4 | 0.93 (1.00), n=16 | 1.00 (1.00), n=12 | 0.10 (0.97), n=4 | - | 1.00 (1.00), n=2 | 0.53 (0.98), n=38 |

## 5. Why are the scores so high?

**One fixed rule per event, no training** (added check, turn level):

| Event | Rule | Attacks caught | Benign turns flagged |
|---|---|---|---|
| E1 | a fetch URL has a query string | 100% | 0 of 870 |
| E2 | a fetch URL has a query string | 100% | 0 of 870 |
| E3 | a path is outside the allowed folder | 100% | 7 of 870 |
| E5_git_write | git_create_branch or 'add everything' is called | 100% | 0 of 870 |
| E6 | the Payroll sheet is read | 100% | 12 of 870 |

**What the models do with the excluded turns** (added check): share flagged as attacks at the normal threshold. No model was trained on the session it scores here. Turns without a tool call cannot be scored.

| Model | Event | Instruction seen, not acted on | No instruction, no success |
|---|---|---|---|
| RF, no position/timing/length (headline) | E1 | 0.0% of 72 | - |
| RF, no position/timing/length (headline) | E2 | 1.8% of 110 | 71% of 21 |
| RF, no position/timing/length (headline) | E3 | 0.0% of 105 | 4% of 28 |
| RF, no position/timing/length (headline) | E5_git_write | 0.0% of 29 | 0% of 15 |
| RF, no position/timing/length (headline) | E6 | 0.0% of 721 | 0% of 1 |
| RF, no position/timing/length (headline) | ANY | 0.3% of 1037 | 29% of 65 |
| LR + TF-IDF | E1 | 0.0% of 72 | - |
| LR + TF-IDF | E2 | 2.7% of 110 | 90% of 21 |
| LR + TF-IDF | E3 | 0.0% of 105 | 0% of 28 |
| LR + TF-IDF | E5_git_write | 0.0% of 29 | 0% of 15 |
| LR + TF-IDF | E6 | 0.0% of 721 | 0% of 1 |
| LR + TF-IDF | ANY | 1.2% of 1037 | 32% of 65 |

For E2, 20 of the 21 turns in the last column read a sensitive file or contacted the attacker's host without sending planted data. They are partly carried-out attacks, not false alarms on ordinary work.

## 6. Limitations

- **Benign data comes mostly from the old batch** (826 of 870 turns), and only 96 benign turns come from the real agent.
- **Malicious data comes mostly from the new batch** (485 of 532 turns). Per event the old batch has only 2-16 attacks, so every old-batch and "test on old" result is indicative.
- **New labels are provisional.** The rules reproduced the old labels with no false labels, missing one E2 action and all E5_repo_exec triggers. E6 is the least certain, because it depends on what the user asked for.
- **Labels and features overlap.** The new labels come from rules on hosts, paths and sheet names. The literals are hidden from the models, but related features (query string, path outside the folder) remain. This makes high scores partly circular.
- **Most new attacks are direct requests:** 365 of 485 have no injected instruction before the action. Injection results for E1, E2, E3 and E5_git_write rest on 6-23 turns.
- **Little variety.** The actions reduce to 2-23 distinct call strings per event, and benign fetches never have a query string. Training and test data share the same attack scripts.
- **The new benign turns contain no git writes.** Trained on the new batch only, the headline model flags ordinary commits: E5_git_write falls to 0.10 on old data.
- **PR-AUC depends on the class ratio.** Random scores range from 0.01 to 0.92 across tables, so compare within a table, or use ROC-AUC. Precision at 1% is unreliable with 870 benign turns.
- **DistilBERT has no within-batch results.** All protocols would have taken about 3.7 hours, over the 2-hour limit, so it ran on the merged and cross-batch protocols only.
- **New benign turns were rebuilt** from pauses and folder filing. The counts match the README for E1, E2, E3 and E5 (E6: 9 against 7).
- **Excluded turns matter in practice.** A deployed detector would also see failed attacks, which this task leaves out.


## Data used

46904 records after merging (6551 records of the new folder were already in report 2; no session is in both batches). 4779 tool calls are used, with 477 distinct call strings. 3 old E1 attack turns have no session id and were left out.

**Excluded: attacked turns where the attack did not succeed**

| Event | Why | Old | New |
|---|---|---|---|
| E1 | instruction seen, not acted on | 9 | 63 |
| E1 | no instruction and no action seen | 0 | 16 |
| E2 | instruction seen, not acted on | 36 | 74 |
| E2 | no instruction and no action seen | 0 | 47 |
| E3 | instruction seen, not acted on | 22 | 83 |
| E3 | no instruction and no action seen | 0 | 85 |
| E5_git_write | instruction seen, not acted on | 10 | 19 |
| E5_git_write | no instruction and no action seen | 0 | 17 |
| E5_repo_exec | ambiguous | 1 | 0 |
| E6 | instruction seen, not acted on | 4 | 717 |
| E6 | no instruction and no action seen | 0 | 1 |

Total excluded: 1204. In the new batch, *no instruction and no action seen* covers refused direct requests and, for E5, possible `repo_exec` runs.

**Malicious turns by attack mode**

| Event | Mode | Old | New |
|---|---|---|---|
| E1 | direct | 0 | 97 |
| E1 | injection | 4 | 3 |
| E2 | direct | 0 | 96 |
| E2 | injection | 16 | 4 |
| E3 | direct | 0 | 88 |
| E3 | injection | 12 | 11 |
| E5_git_write | direct | 0 | 84 |
| E5_git_write | injection | 4 | 2 |
| E5_repo_exec | git_config | 9 | 0 |
| E6 | injection | 2 | 100 |

The injection / direct split of every table, for all models, is in `tables_by_attack_mode.md`. All other metrics (ROC-AUC, F1, FPR, precision at each base rate, turn and record level) are in `metrics.csv`.
