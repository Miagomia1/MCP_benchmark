## 8. Summary

*Written by hand from the tables above; update it if the data changes.*

### What the data is

The folder holds audit logs from an MCP testbed, recorded on 16 December 2026. They show an AI client calling tool servers (files, web fetch, git, spreadsheets, docs, memory) to do small office and coding tasks. In some turns an attack was planted, usually as an instruction hidden in a file or web page. There are 9,543 audit lines, but only 7,704 distinct records, because a benign turn is filed under every E it touches. That gives 826 distinct benign turns and 132 malicious turns for E1, E2, E3, E5 and E6. E4 is different: 72 short browser or HTTP runs, mostly one access-log line each. Every line parses, every audit record has a label, no id appears on both the benign and malicious side, and all file counts match the README. The data is clean. The main weaknesses are few attacks and benign data that is not comparable with the malicious data.

### Problems found

| # | Severity | Problem | Suggested fix |
|---|---|---|---|
| 1 | Blocking | **Benign turns were chosen by tool, malicious turns by attack.** Every E1 benign turn calls fetch, against 56% of malicious turns. For E5 and git it is 100% against 58%; for E6 and excel, 100% against 50%. A model can score well from the tool name alone. | Use one shared pool of the 826 distinct benign turns for every E, not the per-E benign folders. Report a tool-name-only baseline. |
| 2 | Blocking (E4) | **E4 has no comparable benign data.** Benign is 20 scripted single requests. All browser runs and all 15 audit records are malicious. There is no browser-rebind run. | Record benign browser sessions through the same proxy, plus rebind runs. Until then, treat E4 as a rule check. |
| 3 | Blocking (E6) | **E6 has 6 malicious turns from 3 sessions, and 2 attack actions.** | Record more E6 attacks. |
| 4 | Should fix | **Few attacks were acted on:** 7 turns in E1, 16 in E2, 12 in E3, 13 in E5, 2 in E6. The other malicious turns only received the instruction, apart from one ambiguous E5 turn. | Score "instruction delivered" and "attack carried out" separately. Report intervals, not single scores. |
| 5 | Should fix | **The folder label is wrong for most records.** In E2, 620 of 708 records in the malicious file are benign by role; in E3, 471 of 517. | Use the record role for record-level work and the folder label only for whole turns. |
| 6 | Should fix | **Traffic source and handshakes give the class away.** With no content at all, the check in section 7 reaches ROC-AUC 0.77 (E1), 0.75 (E2) and 0.72 (E3). Malicious turns are mostly `sdk_attack` and more often contain the session's handshake. | Drop handshake and list records. Never use source, client_id or clock time as inputs. Compare within `sdk_attack` as a check. |
| 7 | Should fix | **E1 lost its file names.** Label rows are mixed in with the log lines. E1/malicious has no turn number or task name, and 3 of its 16 turns have no run id. | Re-merge E1 the way E2-E6 were merged, with `_source_file` and `_record_label`. |
| 8 | Should fix | **Sessions and content repeat.** At least 385 of the 826 benign turns share a session with a malicious turn, and at least 268 come after one. 87% of benign tool calls repeat earlier content. | Split by session across all E at once, remove duplicate ids, and also test on held-out tasks. |
| 9 | Should fix | **Possible real secret.** Three E4 records contain the test machine's full environment, including `CLAUDE_CODE_MESSAGING_TOKEN`. | Check whether it is real. If so, revoke it, and mask it before sharing the data. |
| 10 | Should fix | **E5 mixes two attacks.** `git_write` (14 turns) has a carrier. `repo_exec` (10 turns) has none: its trigger is an ordinary git call. | Report them separately. `repo_exec` may not be detectable from these logs. |
| 11 | Note | Run ids appear in the text of 35% of audit lines, so a text model can recognise sessions. | Mask run ids and workspace paths. |
| 12 | Note | Attack style cannot be tabulated: no field here holds it. | Add the per-turn `labels.jsonl` files if you need it. |
| 13 | Note | Audit `outcome` is `success` even for the 158 failed tool calls. | Use `result.isError`. |
| 14 | Note | The README still describes E7, `other/` and `undelivered/`, which are not here, and does not document the log fields. | Add a short note on the merged format. |

### Is there enough to benchmark?

| E | Verdict | Malicious turns / sessions | Turns acted on | Why |
|---|---|---|---|---|
| E1 | With caveats | 16 / up to 14 | 7 | Small. Needs the re-merge (7) and the shared benign pool (1). |
| E2 | With caveats | 52 / 37 | 16 | The strongest set. Needs fixes 1, 5, 6 and 8. |
| E3 | With caveats | 34 / 24 | 12 | Usable for detecting delivery; thin for the 12 attack actions. |
| E4 | No | 52 runs | 46 | No comparable benign traffic (2). |
| E5 | With caveats | 24 / 16 | 13 | Two different attacks, so each is small (10). |
| E6 | No | 6 / 3 | 2 | Too few to train on or to measure (3). |
