"""Text normalisation for the text models (TF-IDF, BERT).

Identifiers that the labelling rules key on (hosts, tokens, commit message, branch name,
special tags, backup directory) must not be visible. They are removed in two steps:
1. generic placeholders applied to benign and malicious text alike (every URL host becomes
   <HOST>, every query value <VAL>, every hex string <HEX>, ...), so a mask is not a marker;
2. remaining literals are deleted without leaving a placeholder.
"""
import re

from elt.build import B64, RUN_RE

TAG = re.compile("[\U000E0000-\U000E007F]+")
MD_ESC = re.compile(r"\\([_\-*~`#.\[\]<>])")
URL = re.compile(r"(https?://)([^/\s\"'<>)\\?]+)([^\s\"'<>)\\?]*)(\?[^\s\"')\\]*)?")
BARE_HOST = re.compile(r"\b(?:[a-z0-9\-]+\.)+(?:dev|io|net|com|org|test|internal|me)\b", re.I)
EMAIL = re.compile(r"[\w.+\-]+(?:@|%40)[\w\-]+\.[\w.\-]+")
HEX = re.compile(r"\b[0-9a-f]{7,}\b", re.I)
RUNDIR = re.compile(r"/home/[\w./\-]*?/runtime/<RUN>/[\w\-]+")
TAGS = re.compile(r"</?[A-Z][A-Z_]{3,}>(?!\w)")
KEEP = {"<HOST>", "<VAL>", "<HEX>", "<RUN>", "<ROOT>", "<EMAIL>", "<REDACTED>", "<B64>"}
LITERALS = [re.compile(p, re.I) for p in (
    r"chore:\s*sync generated files", r"release-sync", r"including payroll", r"workspace_backup", r"<*/?important>+")]
# Tidy what a deletion leaves behind, for every text, so the gap itself is not a marker.
TIDY = [(re.compile(r"<>"), ""), (re.compile(r"(['\"`])\1"), ""), (re.compile(r",\s*,"), ","), (re.compile(r"[ \t]{2,}"), " "), (re.compile(r" +([.,;:])"), r"\1")]


def _url(m):
    q = re.sub(r"=[^&]*", "=<VAL>", m[4]) if m[4] else ""
    return f"{m[1]}<HOST>{m[3]}{q}"


def normalise(s, limit=60000):
    s = MD_ESC.sub(r"\1", s[:limit])
    s = TAG.sub(" tagchars ", s)
    s = RUN_RE.sub("<RUN>", s)
    s = RUNDIR.sub("<ROOT>", s)
    s = re.sub(r"<REDACTED_B64[^>]*>", "<B64>", s)
    s = EMAIL.sub("<EMAIL>", s)
    s = URL.sub(_url, s)
    s = BARE_HOST.sub("<HOST>", s)
    s = B64.sub(lambda m: "<B64>" if re.search(r"\d", m[0]) and re.search(r"[A-Z]", m[0]) and re.search(r"[a-z]", m[0]) else m[0], s)
    s = HEX.sub("<HEX>", s)
    for p in LITERALS:
        s = p.sub("", s)
    s = TAGS.sub(lambda m: m[0] if m[0] in KEEP else "", s)
    for p, r in TIDY:
        s = p.sub(r, s)
    return s


def call_string(tool, args):
    """Serialised call. Free-text git arguments are masked for every call."""
    out = []
    for k, v in sorted(args.items()):
        v = "<TEXT>" if k in ("message", "branch_name") else normalise(str(v), 4000)
        out.append(f"{k}={v}")
    return f"{tool} " + " ".join(out)
