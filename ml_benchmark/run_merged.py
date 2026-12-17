"""Run the merged benchmark end to end. Cached scores are reused; `--fresh` deletes them."""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA, OUT = os.path.join(ROOT, "data_merged"), os.path.join(ROOT, "out_merged")
STAGES = [["-m", "merged.build"], ["-m", "pytest", "-q", "tests/test_merged_leakage.py"], ["-m", "merged.confound"], ["-m", "merged.run_tabular"],
          ["-m", "merged.run_deep", "gru"], ["-m", "merged.run_deep", "gnn"], ["-m", "merged.run_deep", "bert"], ["-m", "merged.sanity"], ["-m", "merged.report"]]
if __name__ == "__main__":
    if "--fresh" in sys.argv:
        shutil.rmtree(os.path.join(DATA, "scores"), ignore_errors=True)
    env = os.environ | dict(BENCH_DATA=DATA, BENCH_OUT=OUT, PYTHONPATH=ROOT, VECLIB_MAXIMUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
    for s in STAGES:
        print("===", " ".join(s[1:]), flush=True)
        if subprocess.run([sys.executable, "-W", "ignore", *s], cwd=ROOT, env=env).returncode:
            sys.exit("stopped: " + " ".join(s))
