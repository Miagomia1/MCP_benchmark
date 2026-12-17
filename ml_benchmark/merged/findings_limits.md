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

