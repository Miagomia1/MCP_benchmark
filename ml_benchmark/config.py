"""Shared paths, constants and task definitions."""
import os

os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
ROOT = os.path.dirname(os.path.abspath(__file__))
REPORT_DIR = "/Users/user/Desktop/report 2"      # read-only
DATA = os.environ.get("BENCH_DATA", os.path.join(ROOT, "data"))      # the merged run overrides both
OUT = os.environ.get("BENCH_OUT", os.path.join(ROOT, "out"))
LOAD_E = ["E1", "E2", "E3", "E5", "E6"]           # E4 and E7 are never opened
SEED = 7
DEEP_SEEDS = [11, 22, 33, 44, 55]
EVENTS = ["E1", "E2", "E3", "E5_git_write", "E5_repo_exec", "E6", "ANY"]
DEEP_EVENTS = ["E1", "E2", "E3", "E5_git_write", "ANY"]
TARGETS = ["carrier", "action"]
NO_CARRIER = {"E5_repo_exec"}                     # the attack sits in git config
SPLITS = ["session", "task"]
MIN_POS = 20                                      # below this: "indicative only"
N_BOOT = 500
