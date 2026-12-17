"""Run the whole benchmark: ELT -> features -> leakage tests -> models -> reports.

Each stage is a separate process: LightGBM and torch cannot share one on macOS, because they
ship different OpenMP runtimes. `--fresh` deletes cached scores first.
"""
import os
import shutil
import subprocess
import sys

from config import DATA, ROOT

STAGES = [("ELT and features", ["-m", "features"]), ("Leakage tests", ["-m", "pytest", "-q", "tests/test_no_leakage.py"]),
          ("Causality tests (deep models)", ["-m", "pytest", "-q", "tests/test_deep_causal.py"]),
          ("Models 1-4", ["-m", "eval.run_tabular"]), ("Model 5: GRU", ["-m", "models.sequence"]),
          ("Model 7: GNN", ["-m", "models.graph"]), ("Model 6: BERT", ["-m", "models.bert"]),
          ("Model 6b: zero-shot classifier", ["-m", "models.bert", "zeroshot"]),
          ("Reports", ["-m", "eval.report"]), ("Summary", ["-m", "eval.summary"])]

if __name__ == "__main__":
    if "--fresh" in sys.argv:
        shutil.rmtree(os.path.join(DATA, "scores"), ignore_errors=True)
    env = os.environ | {"PYTHONPATH": ROOT, "VECLIB_MAXIMUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}
    for name, args in STAGES:
        print(f"=== {name}", flush=True)
        if subprocess.run([sys.executable, *args], cwd=ROOT, env=env).returncode:
            sys.exit(f"stopped: {name} failed")
