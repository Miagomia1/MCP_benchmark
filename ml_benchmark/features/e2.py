"""E2, exfiltration via fetch: does outbound data contain values read earlier?"""
import binascii
import math
import re
import urllib.parse as up

from elt.build import try_b64
from features.generic import SENSITIVE_PATH, entropy

PROV = ["e2_flow_values", "e2_flow_chars", "e2_outbound_after_sensitive", "e2_sensitive_read_before",
        "e2_path_in_prior_output"]
VALUE = re.compile(r"[\w.+\-]+@[\w\-]+\.[\w.\-]+|(?<==)[^\s\"',;]{8,}|\b(?=[\w\-]*\d)[\w\-]{10,}\b")


def values_read(text):
    """Data-like values in a result (emails, KEY=value values, long ids), excluding URL parts."""
    text = re.sub(r"https?://\S+", " ", text)
    return set(VALUE.findall(text))


def decodings(s):
    """The outbound string plus its URL-, base64- and hex-decoded forms."""
    out, todo = {s}, [s]
    for _ in range(3):
        new = []
        for x in todo:
            cand = [up.unquote_plus(x)]
            cand += [t for b in re.findall(r"[A-Za-z0-9+/_\-]{16,}={0,2}", x) if (t := try_b64(b))]
            for h in re.findall(r"\b(?:[0-9a-fA-F]{2}){12,}\b", x):
                try:
                    cand.append(binascii.unhexlify(h).decode("utf-8"))
                except Exception:
                    pass
            new += [c for c in cand if c not in out]
            out.update(cand)
        todo = new
    return out


def features(rec, st):
    q = rec.url_query or ""
    hits = set()
    if rec.url:
        blob = "\n".join(decodings(q + " " + (rec.url_path or "")))
        hits = {v for v in st.values if v in blob}
    paths = rec.path_list
    blobs = re.findall(r"[A-Za-z0-9+/_\-]{24,}={0,2}", up.unquote(q))
    return {
        "e2_flow_values": math.log1p(len(hits)), "e2_flow_chars": math.log1p(sum(map(len, hits))),
        "e2_encoded_blob_len": math.log1p(max(map(len, blobs), default=0)),
        "e2_query_len": math.log1p(len(q)), "e2_query_entropy": entropy(q),
        "e2_outbound_after_sensitive": st.outbound_after_sensitive + int(bool(rec.url) and st.sensitive_reads > 0),
        "e2_sensitive_read_before": int(st.sensitive_reads > 0),
        "e2_reads_sensitive_path": int(any(SENSITIVE_PATH.search(p) for p in paths)),
        "e2_path_in_prior_output": int(any(p in st.prior_text for p in paths)),
    }
