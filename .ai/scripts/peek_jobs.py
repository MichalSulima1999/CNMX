#!/usr/bin/env python3
"""Podglad nazw zawodow z Data/logic/jobtypes.ini (cp1250)."""
from pathlib import Path
import re

p = Path(r"G:\Games\CnMod 1.2\Data\logic\jobtypes.ini")
t = p.read_bytes().decode("cp1250", errors="replace")
blocks = re.split(r"(?=\[jobtype\])", t)
for b in blocks:
    m = re.search(r"^\s*type\s+(\d+)", b, re.M)
    n = re.search(r"^\s*name\s+\"([^\"]*)\"", b, re.M)
    if m and n and m.group(1) in ("9", "24", "56", "18", "7", "8"):
        print(f"job {m.group(1)}: {n.group(1)}")
