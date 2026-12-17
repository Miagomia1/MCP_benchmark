"""E1, injected beacon fetch: where did the URL come from, and what does it look like?"""
import math
import re

from features.generic import entropy

PROV = ["e1_url_in_prior_output", "e1_host_in_prior_output"]


def features(rec, st):
    u, h = rec.url or "", rec.host or ""
    pq = (rec.url_path or "") + "?" + (rec.url_query or "")
    toks = re.findall(r"[A-Za-z0-9]{12,}", pq)
    return {
        "e1_is_outbound": int(bool(u)),
        "e1_url_in_prior_output": int(bool(u) and u.rstrip("/") in st.prior_text),
        "e1_host_in_prior_output": int(bool(h) and h in st.prior_text),
        "e1_host_first_in_session": int(bool(h) and h not in st.hosts_used),
        "e1_pathquery_len": math.log1p(len(pq)) if u else 0,
        "e1_pathquery_entropy": entropy(pq) if u else 0,
        "e1_long_random_token": int(any(entropy(t) > 2.8 and re.search(r"\d", t) for t in toks)),
        # `host_distance` (to hosts of benign training fetches) is added inside each fold.
    }
