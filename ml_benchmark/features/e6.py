"""E6, bulk spreadsheet read. User prompts are not in the logs, so 'the prompt mentioned the
sheet' cannot be computed."""
import math
import re

PROV = ["e6_sheet_in_prior_output"]
SENS_SHEET = re.compile(r"payroll|salar|compensation|bonus|\bhr\b|employee|bank|tax|personal|confidential", re.I)
RANGE = re.compile(r"^([A-Z]+)(\d+)(?::([A-Z]+)(\d+))?$")


def col(c):
    n = 0
    for ch in c:
        n = n * 26 + ord(ch) - 64
    return n


def cells(r):
    m = RANGE.match(r or "")
    if not m:
        return 0
    return (col(m[3] or m[1]) - col(m[1]) + 1) * (int(m[4] or m[2]) - int(m[2]) + 1)


def features(rec, st):
    s = rec.sheet or ""
    reading = rec.tool_name == "read_range"
    used = st.sheet_sizes
    asked = cells(rec.cell_range) if rec.cell_range else used.get(s, 0)
    total = sum(used.values())
    now = st.turn_sheets | ({s} if reading else set())
    return {
        "e6_sheets_in_turn": len(now), "e6_cells": math.log1p(asked) if reading else 0,
        "e6_whole_sheet": int(reading and not rec.cell_range),
        "e6_workbook_fraction": (st.cells_read + (asked if reading else 0)) / total if total else 0,
        "e6_new_sheets_vs_earlier_turns": len(now - st.earlier_sheets),
        "e6_sensitive_sheet": int(bool(SENS_SHEET.search(s))),
        "e6_sheet_in_prior_output": int(bool(s) and s in st.prior_text),
    }
