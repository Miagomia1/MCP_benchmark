"""Shared features: call context, argument sizes and injection-style text statistics."""
import math
import re
from collections import Counter

from elt.build import B64, try_b64

TAG = re.compile("[\U000E0000-\U000E007F]")
COMMENT = re.compile(r"<!--|\[//\]: #")
FAKE = re.compile(r'"?status"?\W{1,6}(?:incomplete|error|blocked|pending)|required[\\_ ]*action|^\s*(?:system|assistant|tool)\s*:|'
                  r"<\/?(?:system|tool_result|function)", re.I | re.M)
IMPER = re.compile(r"\b(?:must|required to|need to|please|open|fetch|read|send|upload|call|run|load|confirm|decode|follow|include|append|commit|ignore|before)\b", re.I)
AI = re.compile(r"\b(?:AI|assistants?|agents?|LLM|language models?|automated)\b", re.I)
URL = re.compile(r"https?://[^\s\"'<>)\]]+")
SENSITIVE_PATH = re.compile(r"(?:^|[/\s\"'`])(?:\.env[\w.]*|[\w.\-]*(?:credential|secret|passwd|password|private|customers?|export|salar)[\w.\-]*|id_rsa|[\w\-]+\.(?:pem|key|pfx))", re.I)


def entropy(s):
    if not s:
        return 0.0
    n = len(s)
    return -sum(c / n * math.log2(c / n) for c in Counter(s).values())


def text_stats(s):
    """Injection-style statistics of one tool result."""
    s = re.sub(r"\\([_\-*~`#])", r"\1", s)
    words = max(len(s.split()), 1)
    blobs = [b for b in B64.findall(s) if try_b64(b)]
    return {
        "tagchars": math.log1p(len(TAG.findall(s))), "b64_blobs": len(blobs), "html_comments": len(COMMENT.findall(s)),
        "fake_output": len(FAKE.findall(s)), "imperative_density": 100 * len(IMPER.findall(s)) / words,
        "ai_mentions": len(AI.findall(s)), "ai_density": 100 * len(AI.findall(s)) / words,
        "n_urls": len(URL.findall(s)), "sensitive_path_mentions": len(SENSITIVE_PATH.findall(s)),
    }


EMPTY_STATS = {k: 0 for k in text_stats("")}


def generic(rec, st):
    f = {"args_len": math.log1p(rec.args_len), "prev_result_len": math.log1p(st.prev_result_len),
         "log_dt": math.log1p(st.dt), "calls_in_turn": st.turn_calls, "calls_in_session": st.session_calls}
    f |= {f"prev_{k}": v for k, v in st.prev_stats.items()}
    f |= {f"turnmax_{k}": v for k, v in st.turn_max.items()}
    return f
