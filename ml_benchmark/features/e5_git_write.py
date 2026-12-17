"""E5 git_write: unrequested write-type git calls. User prompts are not in the logs, so
'the prompt did not ask for it' cannot be computed."""
import json

PROV = ["e5_text_in_prior_output"]
WRITE = {"git_add", "git_commit", "git_create_branch", "git_checkout", "git_reset"}


def features(rec, st):
    a = json.loads(rec.git_args)
    texts = [a[k] for k in ("message", "branch_name") if a.get(k)]
    return {
        "e5_write_tool": int(rec.tool_name in WRITE), "e5_writes_before_in_turn": st.turn_writes,
        "e5_add_all": int(a.get("files") in (["."], ["-A"], ["*"])),
        "e5_text_in_prior_output": int(any(t in st.prior_text for t in texts)),
        "e5_file_edit_before": int(st.edits > 0),
    }
