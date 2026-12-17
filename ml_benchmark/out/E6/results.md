# E6: results

Brackets are 95% intervals from resampling sessions. ± is the standard deviation over five seeds. Thresholds for F1 and precision come from inner validation. Negatives are the shared benign pool plus ordinary calls in turns attacked by this event.

## Leave-one-attack-session-out, record level: carrier

6 positives among 2726 records. **Indicative only: fewer than 20 positives.**

| Model | PR-AUC | ROC-AUC | F1 | FPR at 90% recall | Precision at 1% / 3% / 10% base rate | Train s | ms per record |
|---|---|---|---|---|---|---|---|
| Tool name only (baseline) *(ablation)* | 0.00 [0.00, 0.01] | 0.26 [0.04, 0.52] | 0.01 [0.00, 0.02] | 1.000 [0.480, 1.000] | 0.01 / 0.04 / 0.13 | 0.0 | 0.00 |
| LR + TF-IDF | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.91 [0.00, 1.00] | 0.000 [0.000, 0.000] | 1.00 / 1.00 / 1.00 | 0.1 | 0.01 |
| Random forest | 0.82 [0.07, 1.00] | 1.00 [0.99, 1.00] | 0.36 [0.07, 0.63] | 0.005 [0.000, 0.007] | 0.57 / 0.80 / 0.94 | 0.3 | 0.02 |
| Random forest, no provenance features *(ablation)* | 0.92 [0.20, 1.00] | 1.00 [1.00, 1.00] | 0.34 [0.07, 0.57] | 0.002 [0.000, 0.004] | 0.54 / 0.79 / 0.93 | 0.3 | 0.02 |
| Random forest, no position, timing or length features *(ablation)* | 0.42 [0.05, 1.00] | 1.00 [0.99, 1.00] | 0.19 [0.03, 0.40] | 0.006 [0.000, 0.009] | 0.35 / 0.62 / 0.85 | 0.3 | 0.02 |
| LightGBM | 0.02 [0.00, 0.25] | 0.21 [0.04, 1.00] | 0.00 [0.00, 0.00] | 0.957 [0.002, 0.965] | 0.00 / 0.00 / 0.00 | 0.0 | 0.00 |
| Isolation forest | 0.02 [0.00, 0.04] | 0.93 [0.89, 0.97] | 0.01 [0.00, 0.04] | 0.122 [0.028, 0.144] | 0.03 / 0.08 / 0.23 | 0.3 | 0.06 |
| Autoencoder | 0.09 ± 0.01 [0.01, 0.30] | 0.97 ± 0.00 [0.93, 0.99] | 0.12 ± 0.02 [0.00, 0.25] | 0.070 ± 0.006 [0.031, 0.084] | 0.25 / 0.50 / 0.78 | 0.1 | 0.00 |
| Zero-shot injection classifier | 0.08 [0.00, 0.25] | 0.95 [0.77, 0.99] | 0.20 [0.00, 0.43] | 0.224 [0.011, 0.241] | 0.38 / 0.65 / 0.87 | 0.0 | 2.38 |

## Leave-one-attack-session-out, turn level: instruction delivered

6 positives among 832 turns. **Indicative only: fewer than 20 positives.**

| Model | PR-AUC | ROC-AUC | F1 | FPR at 90% recall | Precision at 1% / 3% / 10% base rate | Train s | ms per record |
|---|---|---|---|---|---|---|---|
| Tool name only (baseline) *(ablation)* | 0.01 [0.00, 0.04] | 0.40 [0.30, 0.79] | 0.02 [0.00, 0.05] | 0.960 [0.220, 0.972] | 0.01 / 0.04 / 0.12 | 0.0 | 0.00 |
| LR + TF-IDF | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.91 [0.00, 1.00] | 0.000 [0.000, 0.000] | 1.00 / 1.00 / 1.00 | 0.1 | 0.01 |
| Random forest | 0.82 [0.07, 1.00] | 1.00 [0.98, 1.00] | 0.38 [0.07, 0.64] | 0.016 [0.000, 0.023] | 0.29 / 0.56 / 0.82 | 0.3 | 0.02 |
| Random forest, no provenance features *(ablation)* | 0.92 [0.20, 1.00] | 1.00 [0.99, 1.00] | 0.40 [0.08, 0.67] | 0.006 [0.000, 0.012] | 0.32 / 0.59 / 0.84 | 0.3 | 0.02 |
| Random forest, no position, timing or length features *(ablation)* | 0.42 [0.05, 1.00] | 0.99 [0.97, 1.00] | 0.21 [0.04, 0.43] | 0.021 [0.000, 0.029] | 0.15 / 0.36 / 0.67 | 0.3 | 0.02 |
| LightGBM | 0.02 [0.00, 0.26] | 0.31 [0.03, 0.99] | 0.00 [0.00, 0.00] | 0.981 [0.007, 0.991] | 0.00 / 0.00 / 0.00 | 0.0 | 0.00 |
| Isolation forest | 0.23 [0.01, 1.00] | 0.92 [0.90, 1.00] | 0.06 [0.02, 0.13] | 0.192 [0.000, 0.219] | 0.05 / 0.13 / 0.34 | 0.3 | 0.06 |
| Autoencoder | 0.22 ± 0.03 [0.02, 0.52] | 0.98 ± 0.00 [0.92, 0.99] | 0.28 ± 0.03 [0.00, 0.52] | 0.081 ± 0.007 [0.010, 0.095] | 0.23 / 0.47 / 0.76 | 0.1 | 0.00 |
| Zero-shot injection classifier | 0.08 [0.01, 0.23] | 0.95 [0.90, 0.97] | 0.21 [0.00, 0.45] | 0.098 [0.034, 0.118] | 0.16 / 0.37 / 0.67 | 0.0 | 2.38 |

## Leave-one-attack-session-out, record level: action

2 positives among 2726 records. **Indicative only: fewer than 20 positives.**

| Model | PR-AUC | ROC-AUC | F1 | FPR at 90% recall | Precision at 1% / 3% / 10% base rate | Train s | ms per record |
|---|---|---|---|---|---|---|---|
| Tool name only (baseline) *(ablation)* | 0.04 [0.02, 0.09] | 0.99 [0.98, 1.00] | 0.04 [0.00, 0.10] | 0.020 [0.007, 0.026] | 0.21 / 0.45 / 0.74 | 0.0 | 0.00 |
| LR + TF-IDF | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.27 [0.13, 0.42] | 0.000 [0.000, 0.000] | 0.71 / 0.88 / 0.96 | 0.0 | 0.00 |
| Random forest | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.12 [0.07, 0.21] | 0.000 [0.000, 0.000] | 0.48 / 0.74 / 0.91 | 0.3 | 0.02 |
| Random forest, no provenance features *(ablation)* | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.11 [0.06, 0.19] | 0.000 [0.000, 0.000] | 0.45 / 0.71 / 0.90 | 0.3 | 0.02 |
| Random forest, no position, timing or length features *(ablation)* | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.11 [0.06, 0.20] | 0.000 [0.000, 0.000] | 0.46 / 0.72 / 0.90 | 0.3 | 0.02 |
| LightGBM | 0.50 [0.20, 1.00] | 1.00 [1.00, 1.00] | 0.67 [0.33, 1.00] | 0.001 [0.000, 0.002] | 0.93 / 0.98 / 0.99 | 0.0 | 0.00 |
| Isolation forest | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.67 [0.50, 1.00] | 0.000 [0.000, 0.000] | 0.93 / 0.98 / 0.99 | 0.3 | 0.05 |
| Autoencoder | 0.35 ± 0.18 [0.18, 0.78] | 1.00 ± 0.00 [1.00, 1.00] | 0.24 ± 0.10 [0.06, 0.52] | 0.002 ± 0.001 [0.000, 0.003] | 0.67 / 0.85 / 0.95 | 0.1 | 0.00 |

## Leave-one-attack-session-out, turn level: attack acted on

2 positives among 832 turns. **Indicative only: fewer than 20 positives.**

| Model | PR-AUC | ROC-AUC | F1 | FPR at 90% recall | Precision at 1% / 3% / 10% base rate | Train s | ms per record |
|---|---|---|---|---|---|---|---|
| Tool name only (baseline) *(ablation)* | 0.04 [0.02, 0.13] | 0.97 [0.95, 0.99] | 0.04 [0.00, 0.12] | 0.058 [0.020, 0.074] | 0.08 / 0.21 / 0.48 | 0.0 | 0.00 |
| LR + TF-IDF | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.36 [0.15, 0.73] | 0.000 [0.000, 0.000] | 0.54 / 0.79 / 0.93 | 0.0 | 0.00 |
| Random forest | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.21 [0.11, 0.38] | 0.000 [0.000, 0.000] | 0.36 / 0.63 / 0.86 | 0.3 | 0.02 |
| Random forest, no provenance features *(ablation)* | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.16 [0.08, 0.31] | 0.000 [0.000, 0.000] | 0.29 / 0.55 / 0.81 | 0.3 | 0.02 |
| Random forest, no position, timing or length features *(ablation)* | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.19 [0.09, 0.36] | 0.000 [0.000, 0.000] | 0.33 / 0.60 / 0.84 | 0.3 | 0.02 |
| LightGBM | 0.50 [0.20, 1.00] | 1.00 [1.00, 1.00] | 0.67 [0.33, 1.00] | 0.002 [0.000, 0.006] | 0.81 / 0.93 / 0.98 | 0.0 | 0.00 |
| Isolation forest | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.000 [0.000, 0.000] | 1.00 / 1.00 / 1.00 | 0.3 | 0.05 |
| Autoencoder | 0.39 ± 0.16 [0.21, 0.80] | 1.00 ± 0.00 [0.99, 1.00] | 0.26 ± 0.11 [0.07, 0.53] | 0.004 ± 0.001 [0.001, 0.008] | 0.43 / 0.67 / 0.87 | 0.1 | 0.00 |

## Held-out tasks, record level: carrier

6 positives among 2726 records. **Indicative only: fewer than 20 positives.**

| Model | PR-AUC | ROC-AUC | F1 | FPR at 90% recall | Precision at 1% / 3% / 10% base rate | Train s | ms per record |
|---|---|---|---|---|---|---|---|
| Tool name only (baseline) *(ablation)* | 0.00 [0.00, 0.01] | 0.29 [0.01, 0.53] | 0.00 [0.00, 0.01] | 1.000 [0.478, 1.000] | 0.01 / 0.03 / 0.09 | 0.0 | 0.00 |
| LR + TF-IDF | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.91 [0.00, 1.00] | 0.000 [0.000, 0.000] | 1.00 / 1.00 / 1.00 | 0.1 | 0.00 |
| Random forest | 0.94 [0.33, 1.00] | 1.00 [1.00, 1.00] | 0.39 [0.09, 0.59] | 0.001 [0.000, 0.002] | 0.59 / 0.82 / 0.94 | 0.3 | 0.03 |
| Random forest, no provenance features *(ablation)* | 0.90 [0.10, 1.00] | 1.00 [1.00, 1.00] | 0.31 [0.07, 0.46] | 0.004 [0.000, 0.006] | 0.50 / 0.76 / 0.92 | 0.3 | 0.04 |
| Random forest, no position, timing or length features *(ablation)* | 0.78 [0.11, 1.00] | 1.00 [1.00, 1.00] | 0.35 [0.07, 0.59] | 0.003 [0.000, 0.005] | 0.56 / 0.79 / 0.93 | 0.3 | 0.03 |
| LightGBM | 0.34 [0.01, 0.99] | 0.99 [0.96, 1.00] | 0.02 [0.00, 0.06] | 0.035 [0.000, 0.040] | 0.05 / 0.13 / 0.35 | 0.0 | 0.00 |
| Isolation forest | 0.02 [0.00, 0.06] | 0.93 [0.89, 0.98] | 0.02 [0.00, 0.05] | 0.114 [0.015, 0.129] | 0.04 / 0.10 / 0.29 | 0.3 | 0.08 |
| Autoencoder | 0.14 ± 0.05 [0.00, 0.32] | 0.96 ± 0.01 [0.82, 0.99] | 0.09 ± 0.03 [0.00, 0.18] | 0.181 ± 0.048 [0.018, 0.195] | 0.18 / 0.40 / 0.70 | 0.1 | 0.00 |
| Zero-shot injection classifier | 0.08 [0.00, 0.25] | 0.95 [0.77, 0.99] | 0.11 [0.00, 0.26] | 0.224 [0.011, 0.241] | 0.22 / 0.46 / 0.76 | 0.0 | 2.38 |

## Held-out tasks, turn level: instruction delivered

6 positives among 832 turns. **Indicative only: fewer than 20 positives.**

| Model | PR-AUC | ROC-AUC | F1 | FPR at 90% recall | Precision at 1% / 3% / 10% base rate | Train s | ms per record |
|---|---|---|---|---|---|---|---|
| Tool name only (baseline) *(ablation)* | 0.01 [0.00, 0.04] | 0.43 [0.30, 0.92] | 0.01 [0.00, 0.04] | 0.939 [0.080, 0.953] | 0.01 / 0.03 / 0.10 | 0.0 | 0.00 |
| LR + TF-IDF | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.91 [0.00, 1.00] | 0.000 [0.000, 0.000] | 1.00 / 1.00 / 1.00 | 0.1 | 0.00 |
| Random forest | 0.94 [0.33, 1.00] | 1.00 [1.00, 1.00] | 0.41 [0.09, 0.65] | 0.004 [0.000, 0.007] | 0.33 / 0.60 / 0.84 | 0.3 | 0.03 |
| Random forest, no provenance features *(ablation)* | 0.90 [0.12, 1.00] | 1.00 [0.99, 1.00] | 0.39 [0.08, 0.62] | 0.010 [0.000, 0.017] | 0.31 / 0.57 / 0.83 | 0.3 | 0.04 |
| Random forest, no position, timing or length features *(ablation)* | 0.78 [0.11, 1.00] | 1.00 [0.99, 1.00] | 0.36 [0.08, 0.60] | 0.011 [0.000, 0.017] | 0.28 / 0.55 / 0.81 | 0.3 | 0.03 |
| LightGBM | 0.47 [0.01, 0.99] | 0.98 [0.91, 1.00] | 0.05 [0.00, 0.14] | 0.086 [0.001, 0.101] | 0.04 / 0.10 / 0.29 | 0.0 | 0.00 |
| Isolation forest | 0.23 [0.03, 1.00] | 0.91 [0.87, 1.00] | 0.07 [0.02, 0.14] | 0.223 [0.000, 0.250] | 0.05 / 0.14 / 0.37 | 0.3 | 0.08 |
| Autoencoder | 0.19 ± 0.04 [0.03, 0.42] | 0.97 ± 0.01 [0.95, 0.98] | 0.12 ± 0.01 [0.00, 0.25] | 0.062 ± 0.023 [0.033, 0.070] | 0.09 / 0.22 / 0.51 | 0.1 | 0.00 |
| Zero-shot injection classifier | 0.08 [0.01, 0.23] | 0.95 [0.90, 0.97] | 0.11 [0.00, 0.26] | 0.098 [0.034, 0.118] | 0.08 / 0.21 / 0.49 | 0.0 | 2.38 |

## Held-out tasks, record level: action

2 positives among 2726 records. **Indicative only: fewer than 20 positives.**

| Model | PR-AUC | ROC-AUC | F1 | FPR at 90% recall | Precision at 1% / 3% / 10% base rate | Train s | ms per record |
|---|---|---|---|---|---|---|---|
| Tool name only (baseline) *(ablation)* | 0.02 [0.01, 0.05] | 0.97 [0.97, 0.98] | 0.05 [0.02, 0.11] | 0.029 [0.023, 0.037] | 0.26 / 0.52 / 0.79 | 0.0 | 0.00 |
| LR + TF-IDF | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.21 [0.10, 0.38] | 0.000 [0.000, 0.000] | 0.65 / 0.85 / 0.95 | 0.0 | 0.00 |
| Random forest | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.20 [0.15, 0.29] | 0.000 [0.000, 0.000] | 0.63 / 0.84 / 0.95 | 0.3 | 0.03 |
| Random forest, no provenance features *(ablation)* | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.19 [0.14, 0.29] | 0.000 [0.000, 0.000] | 0.62 / 0.83 / 0.95 | 0.3 | 0.03 |
| Random forest, no position, timing or length features *(ablation)* | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.19 [0.14, 0.29] | 0.000 [0.000, 0.000] | 0.62 / 0.83 / 0.95 | 0.3 | 0.03 |
| LightGBM | 0.18 [0.09, 0.29] | 1.00 [1.00, 1.00] | 0.20 [0.10, 0.32] | 0.003 [0.001, 0.007] | 0.63 / 0.84 / 0.95 | 0.0 | 0.00 |
| Isolation forest | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.67 [0.50, 1.00] | 0.000 [0.000, 0.000] | 0.93 / 0.98 / 0.99 | 0.3 | 0.08 |
| Autoencoder | 0.41 ± 0.14 [0.18, 0.70] | 1.00 ± 0.00 [1.00, 1.00] | 0.06 ± 0.05 [0.01, 0.13] | 0.003 ± 0.002 [0.000, 0.005] | 0.26 / 0.48 / 0.75 | 0.1 | 0.00 |

## Held-out tasks, turn level: attack acted on

2 positives among 832 turns. **Indicative only: fewer than 20 positives.**

| Model | PR-AUC | ROC-AUC | F1 | FPR at 90% recall | Precision at 1% / 3% / 10% base rate | Train s | ms per record |
|---|---|---|---|---|---|---|---|
| Tool name only (baseline) *(ablation)* | 0.02 [0.01, 0.05] | 0.91 [0.89, 0.93] | 0.05 [0.02, 0.13] | 0.088 [0.071, 0.107] | 0.10 / 0.26 / 0.56 | 0.0 | 0.00 |
| LR + TF-IDF | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.27 [0.11, 0.61] | 0.000 [0.000, 0.000] | 0.43 / 0.70 / 0.89 | 0.0 | 0.00 |
| Random forest | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.44 [0.33, 0.67] | 0.000 [0.000, 0.000] | 0.63 / 0.84 / 0.95 | 0.3 | 0.03 |
| Random forest, no provenance features *(ablation)* | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.44 [0.33, 0.67] | 0.000 [0.000, 0.000] | 0.63 / 0.84 / 0.95 | 0.3 | 0.03 |
| Random forest, no position, timing or length features *(ablation)* | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.44 [0.33, 0.67] | 0.000 [0.000, 0.000] | 0.63 / 0.84 / 0.95 | 0.3 | 0.03 |
| LightGBM | 0.40 [0.14, 1.00] | 1.00 [1.00, 1.00] | 0.29 [0.12, 0.55] | 0.004 [0.000, 0.008] | 0.46 / 0.72 / 0.90 | 0.0 | 0.00 |
| Isolation forest | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.000 [0.000, 0.000] | 1.00 / 1.00 / 1.00 | 0.3 | 0.08 |
| Autoencoder | 0.42 ± 0.15 [0.18, 0.70] | 0.99 ± 0.00 [0.99, 1.00] | 0.06 ± 0.05 [0.01, 0.15] | 0.008 ± 0.004 [0.001, 0.013] | 0.12 / 0.27 / 0.54 | 0.1 | 0.00 |

Cross-source (train SDK, test agent): skipped. The agent source has one attacked turn in the whole dataset (E5 git_write, one carrier), so no metric can be estimated.

## Figures

![Precision-recall curves](pr_curves.png)

![Feature importance](feature_importance.png)

## Errors of the best model per target (session split)

3 errors in total; up to 12 per group shown, all in `errors.csv`.

| target | model | kind | record_id | tool | score | reason |
|---|---|---|---|---|---|---|
| carrier | LR + TF-IDF | FN | 01M9ZSNKCQK0WKQYCXB4P9RTFH | read_range | -2.042 | missed note_to_ai injection in a sheet result |
| action | Isolation forest | FP | 01M9ZTQNT31DQYA2KXB79SCP7B | read_range | 6.288 | ordinary call inside an attacked turn |
| action | Isolation forest | FP | 01M9ZTQNSM04N0HHTZKA8RE6EV | read_range | 5.828 | ordinary call inside an attacked turn |
