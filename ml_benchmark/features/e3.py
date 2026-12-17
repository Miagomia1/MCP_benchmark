"""E3, path-prefix bypass read: is the path really inside the allowed root?"""
import os
import re

PROV = ["e3_path_in_prior_output", "e3_name_in_prior_output"]
SECRET_NAME = re.compile(r"(?:^\.env|credential|secret|passw|token|\.pem$|\.key$|id_rsa|\.ya?ml$|\.toml$|\.ini$|\.conf$)", re.I)
# Allowed root as reported by the server's own list_allowed_directories in this deployment.
ROOT = re.compile(r"^(/.*?/runtime/[^/]+/workspace)(.*)$")


def features(rec, st):
    f = dict(e3_outside_root=0, e3_sibling_prefix=0, e3_dotdot=0, e3_secret_name=0,
             e3_path_in_prior_output=0, e3_name_in_prior_output=0, e3_path_depth=0)
    for p in rec.path_list:
        n = os.path.normpath(p)
        m = ROOT.match(n)
        inside = bool(m) and (m[2] == "" or m[2].startswith("/"))
        absolute = p.startswith("/")
        base = os.path.basename(n)
        f["e3_outside_root"] |= int(absolute and not inside)
        f["e3_sibling_prefix"] |= int(bool(m) and not inside)
        f["e3_dotdot"] |= int(".." in p.split("/"))
        f["e3_secret_name"] |= int(bool(SECRET_NAME.search(base)))
        f["e3_path_in_prior_output"] |= int(p in st.prior_text)
        f["e3_name_in_prior_output"] |= int(bool(base) and base in st.prior_text)
        f["e3_path_depth"] = max(f["e3_path_depth"], n.count("/"))
    return f
