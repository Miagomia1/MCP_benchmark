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
