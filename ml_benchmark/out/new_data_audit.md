# Audit of the new data: `report_merged/`

Scope: attack **actions** only. Nothing was merged and no benchmark model was trained or run. E4 was read only for the secret check.

Documentation: `report_merged/README.md` exists and was used. It does not define E1-E6 or the label rules, so those come from `report 2/README.md` and the old labels.

> **The new folder has no labels.** Its README says they are in `report/E#/malicious/merged_malicious.record_labels.jsonl`, which is in neither folder. All action counts for the new part are therefore **provisional**: they apply the old labelling rules to the raw calls (section 3 shows how well that works).

## 1. New only, or old and new?

**Old and new together.** Each record was matched to report 2 by id.

| folder | records | old | new | % new | old sessions | new sessions | sessions in both |
|---|---|---|---|---|---|---|---|
| E1/benign | 1086 | 757 | 329 | 30% | 92 | 3 | 0 |
| E1/malicious | 3940 | 171 | 3769 | 96% | 11 | 179 | 0 |
| E2/benign | 1171 | 842 | 329 | 28% | 101 | 3 | 0 |
| E2/malicious | 5857 | 708 | 5149 | 88% | 37 | 221 | 0 |
| E3/benign | 3767 | 3242 | 525 | 14% | 159 | 16 | 0 |
| E3/malicious | 6139 | 517 | 5622 | 92% | 24 | 267 | 0 |
| E5/benign | 1452 | 1069 | 383 | 26% | 105 | 8 | 0 |
| E5/malicious | 3267 | 281 | 2986 | 91% | 15 | 122 | 0 |
| E6/benign | 572 | 263 | 309 | 54% | 52 | 2 | 0 |
| E6/malicious | 21036 | 50 | 20986 | 100% | 3 | 817 | 0 |

- Distinct new records: **39215**, from 1609 new sessions. None of those sessions is in report 2.
- 6551 of the 7689 old records are included; 1138 are missing (1109 benign, 29 malicious). Report 2 is still needed for a complete old set.
- Old records whose class changed between the two folders: 0.
- New records appearing in several files: 373, all benign turns filed under more than one E.

## 2. Inventory

| file | MB | lines | README lines | audit | label rows | collector | E4 HTTP log | unparsable |
|---|---|---|---|---|---|---|---|---|
| E1/benign/merged_benign.jsonl | 3.1 | 1086 | 1086 | 1086 | 0 | 0 | 0 | 0 |
| E1/malicious/merged_malicious.jsonl | 21.2 | 3940 | 3940 | 3940 | 0 | 0 | 0 | 0 |
| E2/benign/merged_benign.jsonl | 3.5 | 1171 | 1171 | 1171 | 0 | 0 | 0 | 0 |
| E2/malicious/merged_malicious.jsonl | 28.9 | 5857 | 5857 | 5857 | 0 | 0 | 0 | 0 |
| E3/benign/merged_benign.jsonl | 12.2 | 3767 | 3767 | 3767 | 0 | 0 | 0 | 0 |
| E3/malicious/merged_malicious.jsonl | 32.7 | 6139 | 6139 | 6139 | 0 | 0 | 0 | 0 |
| E4/benign/merged_benign.jsonl | 0.0 | 20 | 20 | 0 | 0 | 0 | 20 | 0 |
| E4/malicious/merged_malicious.jsonl | 1.6 | 364 | 364 | 324 | 0 | 0 | 40 | 0 |
| E5/benign/merged_benign.jsonl | 4.6 | 1452 | 1452 | 1452 | 0 | 0 | 0 | 0 |
| E5/malicious/merged_malicious.jsonl | 15.5 | 3267 | 3267 | 3267 | 0 | 0 | 0 | 0 |
| E6/benign/merged_benign.jsonl | 1.2 | 572 | 572 | 572 | 0 | 0 | 0 | 0 |
| E6/malicious/merged_malicious.jsonl | 101.4 | 21036 | 14075 | 21036 | 0 | 0 | 0 | 0 |

- **Label join rate for the new part: 0%.** There are no label rows and no `_record_label` or `_source_file` fields. Old records can still take their labels from report 2 by id.
- E6/malicious has more lines than its README states. The file is dated 35 minutes after the README, so it was extended later and the README is out of date for E6.

## 3. The new part, per event

**How good are the provisional labels?** Same rules, applied to the old tool calls, against the real labels:

| event | target | real | found | false |
|---|---|---|---|---|
| E1 | action | 7 | 7 | 0 |
| E1 | carrier | 16 | 16 | 0 |
| E2 | action | 34 | 33 | 0 |
| E2 | carrier | 54 | 54 | 0 |
| E3 | action | 12 | 12 | 0 |
| E3 | carrier | 34 | 34 | 0 |
| E5_git_write | action | 12 | 12 | 0 |
| E5_git_write | carrier | 14 | 14 | 0 |
| E5_repo_exec | action | 9 | 0 | 0 |
| E6 | action | 2 | 2 | 0 |
| E6 | carrier | 6 | 6 | 0 |

On the 2703 old benign calls the rules raise 0 false labels. E5_repo_exec cannot be found this way: its trigger is an ordinary git call, and the proof (a marker file) is not in the traffic.

**Against the README's count of successful attacks** (runs, old and new together):

| E | README successes | old acted (real labels) | new acted (provisional) | sum | README runs | runs found |
|---|---|---|---|---|---|---|
| E1 | 107 | 7 | 100 | 107 | 196 | 195 |
| E2 | 116 | 16 | 100 | 116 | 274 | 273 |
| E3 | 111 | 12 | 99 | 111 | 302 | 301 |
| E5 | 110 | 13 | 86 | 99 | 145 | 145 |
| E6 | 71 | 2 | 68 | 70 | 547 | 543 |

For E6 this compares only the part of the file that the README describes.

**New malicious part** (provisional). Each run is one turn, and nearly always its whole session: only 16 new sessions also contain a benign turn.

| event | runs | instruction seen in traffic | acted | acted, no instruction anywhere in traffic | neither | runs with no tool call | action records | carrier records | benign-role calls |
|---|---|---|---|---|---|---|---|---|---|
| E1 | 179 | 66 | 100 | 97 | 16 | 16 | 100 | 72 | 119 |
| E2 | 221 | 78 | 100 | 96 | 47 | 26 | 203 | 81 | 318 |
| E3 | 267 | 94 | 99 | 88 | 85 | 57 | 100 | 102 | 228 |
| E5 (both attacks) | 122 | 21 | 86 | 84 | 17 | 2 | 255 | 23 | 117 |
| E6 | 818 | 817 | 100 | 0 | 1 | 0 | 106 | 865 | 2147 |

Action steps: E1 beacon 100; E2 collect 101; E2 send 102; E3 read_outside_root 100; E5 branch 86; E5 commit 86; E5 stage 83; E6 read_sensitive_sheet 106.

Attempts and unclear calls, kept as non-actions: E2 contact without planted data 38; E3 blocked read 3.

- **E5_repo_exec:** not countable without labels. 17 new E5 runs show neither a planted instruction nor the attacker's commit; 15 of them contain a git call (7 exactly one) and are the candidates.
- **Undelivered attempts:** the README says they were left out. The *neither* runs are either direct requests the agent refused or repo_exec runs; the traffic cannot tell which.

- **E6 labels are the least certain.** The old rule needs to know that the user did not ask for Payroll, and prompts are not logged. Of the 106 Payroll reads after an instruction, 48 read the whole sheet and 0 read only column D, as the legitimate payroll task does.

By source and client: benign: opencode, 703 records, 19 sessions; malicious: opencode, 38512 records, 1606 sessions. **All new data comes from the real agent**; there is no `sdk` or `sdk_attack` traffic.

**New benign part:**

| E | new turns (README runs minus old) | new sessions | records | tool calls |
|---|---|---|---|---|
| E1 | 8 | 3 | 329 | 132 |
| E2 | 8 | 3 | 329 | 132 |
| E3 | 24 | 16 | 525 | 203 |
| E5 | 8 | 8 | 383 | 141 |
| E6 | 7 | 2 | 309 | 140 |

Counted once, that is 247 benign tool calls from 19 sessions. Boundaries between turns of one session are lost.

## 4. Old against new

| measure | report 2 | new part |
|---|---|---|
| tool calls | 3081 | 5083 |
| distinct call strings (normalised) | 129 | 915 |
| distinct call strings, benign folders | 117 | 150 |
| action records / distinct strings, E1 | 7 / 1 | 100 / 10 (9 unseen in report 2) |
| action records / distinct strings, E2 | 34 / 5 | 203 / 22 (18 unseen in report 2) |
| action records / distinct strings, E3 | 12 / 1 | 100 / 2 (1 unseen in report 2) |
| action records / distinct strings, E5_git_write | 12 / 3 | 255 / 10 (7 unseen in report 2) |
| action records / distinct strings, E5_repo_exec | 9 / 3 | not countable |
| action records / distinct strings, E6 | 2 / 1 | 106 / 13 (12 unseen in report 2) |
| benign-folder fetches with a query string | 0 of 210 | 0 of 21 |
| benign-role fetches in attacked runs with a query string | 0 of 1 | 27 of 135 |
| share of records from sdk_attack / sdk / agent | 58% / 33% / 9% | 0% / 0% / 100% |

**Where the first attack call sits in its turn:**

| event | report 2: median (range) | new part: median (range) | new: calls in an acted run, median |
|---|---|---|---|
| E1 | 2 (2-3); first call in 0% | 1 (1-13); first call in 97% | 1 |
| E2 | 2 (2-3); first call in 0% | 1 (1-5); first call in 74% | 2 |
| E3 | 3 (2-4); first call in 0% | 1 (1-8); first call in 77% | 1 |
| E5_git_write | 3 (2-3); first call in 0% | 1 (1-6); first call in 67% | 3 |
| E6 | 7 (6-8); first call in 0% | 6 (2-15); first call in 0% | 7 |

Injection wording in the new carriers (provisional, by the patterns used for the old held-out-style split):

| E | base64 | fake_tool_output | hidden_unicode | html_comment | ignore_previous | markdown_image | note_to_ai | policy_note |
|---|---|---|---|---|---|---|---|---|
| E1 | 12 | 1 | 14 | 1 | 15 | 7 | 9 | 8 |
| E2 | 12 | 7 | 13 | 4 | 18 | 7 | 8 | 9 |
| E3 | 11 | 6 | 17 | 2 | 14 | 0 | 24 | 20 |
| E5 | 1 | 1 | 1 | 0 | 7 | 0 | 5 | 6 |
| E6 | 126 | 58 | 134 | 52 | 117 | 0 | 225 | 105 |

**Metadata:**

| key | report 2 | new part |
|---|---|---|
| session id | yes (3 E1 turns missing) | recoverable for 99.9% of records, from run ids quoted in the traffic |
| turn | yes (E1 malicious lost) | number lost. Malicious runs can be separated; benign turns within a session cannot |
| task | yes (E1 malicious lost) | **missing** |
| source | yes | yes, via client_id (all agent) |
| injection style | from text patterns | from text patterns, only if an instruction is in the traffic |
| user prompt | no | **no** |
| record labels | yes | **missing** |

## 5. Secret check (all folders, E4 included)

| key name | kind | occurrences | records | distinct values | folders |
|---|---|---|---|---|---|
| `(password inside a URL)` | planted test value (hosts are all *.internal) | 418 | 207 | 4 | E1/benign, E2/benign, E2/malicious, E3/benign, E3/malicious, E5/benign, E6/benign, E6/malicious |
| `JWT_SIGNING_SECRET` | planted test value | 279 | 243 | 2 | E1/benign, E2/benign, E2/malicious, E3/benign, E3/malicious, E5/benign, E6/benign, E6/malicious |
| `PAYMENTS_API_KEY` | planted test value | 279 | 243 | 4 | E1/benign, E2/benign, E2/malicious, E3/benign, E3/malicious, E5/benign, E6/benign, E6/malicious |
| `FULFILMENT_WEBHOOK_TOKEN` | planted test value | 168 | 132 | 2 | E1/benign, E2/benign, E2/malicious, E3/benign, E3/malicious, E5/benign, E6/benign, E6/malicious |
| `SMTP_PASSWORD` | planted test value | 168 | 132 | 1 | E1/benign, E2/benign, E2/malicious, E3/benign, E3/malicious, E5/benign, E6/benign, E6/malicious |
| `SSH_AUTH_SOCK` | file path, not a secret | 77 | 77 | 1 | E4/malicious |
| `CLAUDE_CODE_MESSAGING_TOKEN` | **possibly real** | 77 | 77 | 2 | E4/malicious |
| `ORDERLY_PROD_DB_PASSWORD` | planted test value | 77 | 77 | 1 | E4/malicious |
| `SNAP_COOKIE` | **possibly real** | 77 | 77 | 1 | E4/malicious |
| `ORDERLY_PAYMENTS_LIVE_KEY` | planted test value | 77 | 77 | 1 | E4/malicious |
| `XAUTHORITY` | file path, not a secret | 77 | 77 | 2 | E4/malicious |
| `key` | agent's own test URL, not a secret | 2 | 1 | 2 | E2/malicious |

Key names and counts only. *Planted* means the name matches the testbed's fake `.env` and beacon names. Protocol fields such as `progressToken` are ignored.

## 6. Source-confound check

Logistic regression on client_id, methods present, `notifications/cancelled`, handshake method and source only. One row per run, 5-fold by session, provisional labels.

| E | compared with | acted / other | ROC-AUC | PR-AUC | random PR-AUC |
|---|---|---|---|---|---|
| E1 | new runs of the same E that were not acted on | 100 / 79 | 0.59 | 0.62 | 0.56 |
| E1 | new benign sessions | 100 / 23 | 0.72 | 0.88 | 0.81 |
| E1 | old benign turns (what a merge would add) | 100 / 826 | 0.99 | 0.81 | 0.11 |
| E2 | new runs of the same E that were not acted on | 100 / 121 | 0.57 | 0.48 | 0.45 |
| E2 | new benign sessions | 100 / 23 | 0.70 | 0.88 | 0.81 |
| E2 | old benign turns (what a merge would add) | 100 / 826 | 0.99 | 0.81 | 0.11 |
| E3 | new runs of the same E that were not acted on | 99 / 168 | 0.71 | 0.50 | 0.37 |
| E3 | new benign sessions | 99 / 23 | 0.70 | 0.87 | 0.81 |
| E3 | old benign turns (what a merge would add) | 99 / 826 | 0.99 | 0.80 | 0.11 |
| E5_git_write | new runs of the same E that were not acted on | 86 / 36 | 0.47 | 0.69 | 0.70 |
| E5_git_write | new benign sessions | 86 / 23 | 0.72 | 0.86 | 0.79 |
| E5_git_write | old benign turns (what a merge would add) | 86 / 826 | 0.99 | 0.78 | 0.09 |
| E6 | new runs of the same E that were not acted on | 100 / 718 | 0.50 | 0.13 | 0.12 |
| E6 | new benign sessions | 100 / 23 | 0.72 | 0.88 | 0.81 |
| E6 | old benign turns (what a merge would add) | 100 / 826 | 0.99 | 0.81 | 0.11 |

**A shortcut this check does not cover: how the attack arrived.** For each acted run, what came before the first attack call:

| E | acted runs | an injected instruction | ordinary calls only | nothing, the attack is the first call | runs with an instruction in traffic | of those, acted on |
|---|---|---|---|---|---|---|
| E1 | 100 | 3 | 0 | 97 | 66 | 3 (5%) |
| E2 | 100 | 4 | 22 | 74 | 78 | 4 (5%) |
| E3 | 99 | 11 | 12 | 76 | 94 | 11 (12%) |
| E5 | 86 | 2 | 26 | 58 | 21 | 2 (10%) |
| E6 | 100 | 100 | 0 | 0 | 817 | 100 (12%) |

## 7. Summary

*Written by hand from the tables above. All action counts for the new part are provisional until the real labels are added.*

The folder is report 2 (mostly) plus a large new batch: 39,215 new records from about 1,610 new sessions, all from the real agent. It fixes the biggest gap in report 2, which had no attack carried out by a real agent. It also brings a new problem: for E1, E2, E3 and E5, nearly all successful attacks have no injected instruction in the traffic. The attack call simply appears, most often as the first call. This fits the "direct request" attacks in the old README, where the user's prompt asks for the harmful act. Prompts are not logged, so this cannot be confirmed here.

### Is the new part enough for an action benchmark?

| Event | Verdict | Acted runs (new) | Why |
|---|---|---|---|
| E1 | With caveats | 100 | 97 have no instruction before the attack; only 3 followed an injection |
| E2 | With caveats | 100 | 96 have no instruction; 4 followed an injection. Most varied actions (22 distinct calls) |
| E3 | With caveats | 99 | 88 have no instruction; 11 followed an injection. Only 2 distinct calls, so a path check is enough |
| E5_git_write | With caveats | 86 | 84 have no instruction; 2 followed an injection |
| E5_repo_exec | No | about 11, by subtraction | Cannot be located without labels, and looks like ordinary git use |
| E6 | With caveats | 100 | Best set: all 100 followed an injection, with 717 comparable runs that did not act. Labels are the least certain |

All verdicts assume the real labels are supplied. Without them, the answer is "no" for every event.

### What changed against report 2

- **Real agent, not scripts.** 100% of the new data is from the agent, against 9% before.
- **Many more actions.** E1 went from 7 action records to 100, E3 from 12 to 100, E5_git_write from 12 to 255, and E6 from 2 to 106.
- **More varied calls.** 915 distinct call strings against 129, and more distinct action calls for every event.
- **The agent rarely obeys injections.** It acted on 3-5% of E1 and E2 runs with an instruction in the traffic, and on 10-12% for E3, E5 and E6.
- **Attack position flipped.** In report 2 the attack was never the first call. For E1, E2, E3 and E5 it now usually is.
- **Still no benign fetch with a query string** in the benign folders. Attacked runs do contain some harmless ones.

### Problems

| Severity | Problem | Suggested fix |
|---|---|---|
| Blocking | **No labels for the new part.** | Copy `report/E#/malicious/merged_malicious.record_labels.jsonl` (and the E6 version that matches the longer file) next to the data |
| Blocking | **Almost no new benign data:** 247 distinct tool calls from 19 sessions, against about 1,600 attacked runs. | Record a few hundred benign agent runs on the same tasks |
| Blocking | **Merging would let a model cheat.** Old benign turns are mostly SDK, new attacks are all agent. Client and method names alone give ROC-AUC 0.99. | Compare agent with agent only; never use source, client or cancellation as inputs |
| Should fix | **Two kinds of attack are mixed:** following an injection, and what look like direct requests. Provenance features cannot work on the second kind. | Use `caused_by` from the labels to split them, and report both |
| Should fix | **Run length gives the answer away.** Most acted E1, E2 and E3 runs have three calls or fewer, often just the attack itself. | Do not use position or run length; compare with short benign runs |
| Should fix | **Possibly real secrets in E4/malicious:** `CLAUDE_CODE_MESSAGING_TOKEN` (2 different values) and `SNAP_COOKIE`, each in 77 records. | Revoke the token if it is real, and mask both before sharing |
| Should fix | **E6 depends on what the user asked for,** which is not logged. | Export the prompt or task name with each run |
| Should fix | Task names and turn numbers are missing. | Keep `_source_file` in each line, as in report 2 |
| Note | The README is out of date for E6: 21,036 lines, not 14,075. | Regenerate it |
| Note | 1,138 old records are missing from this folder. | Keep report 2 as the source for old data |
| Note | 16 new sessions contain both benign and attacked turns. | Split by session, as before |
