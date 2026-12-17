**Task.** One row per turn. Benign: no attack in the turn. Malicious: at least one attack action succeeded. Attacked turns that did not succeed are in neither class. Labels of the new batch are **provisional** (rebuilt from the old rules, not from the harness).

**Main findings**

1. **Batch is a strong shortcut.** Knowing only the batch gives PR-AUC 0.87 on the pooled task, because 95% of benign turns are old and 91% of malicious turns are new. Merged scores alone therefore prove little.
2. **For E1, E2, E3 and E6, the headline model holds up without the shortcut.** It scores 1.00 inside each batch and when trained on old and tested on new. The reverse direction gives 0.93-1.00.
3. **The sequence and graph models lean on the batch.** On the pooled task the GRU falls from 0.93 to 0.45 when scored on old turns only, and the GNN from 0.94 to 0.64. Part of any drop comes from attacks being rarer in the old batch, but the headline model falls much less (0.99 to 0.84).
4. **The task is easy on this data.** One fixed rule per event catches every attack except E5_repo_exec, with 0-12 false alarms in 870 benign turns (section 5). The results do not show that machine learning is needed.
5. **E5_repo_exec is still not detectable** (0.10, 9 cases, none new).
6. **Alert thresholds do not carry over between batches.** Trained on old and tested on new, the pooled headline model ranks turns well (0.99) but its F1 is only 0.42.

