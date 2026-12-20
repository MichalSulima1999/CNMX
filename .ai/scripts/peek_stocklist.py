#!/usr/bin/env python3
"""Sprawdza indeks wpisu `logicstock 67` w liscie house_type (CN.PLMOD houses.ini)."""
import re
from pathlib import Path

p = Path(r"G:\Games\CnMod 1.2\CN.PLMOD\types\houses.ini")
t = p.read_bytes().decode("cp1250", errors="replace")
blocks = re.split(r"(?=\[logichousetype\])", t)
for b in blocks:
    m = re.search(r"(?m)^\s*logictype\s+(\d+)", b)
    if not m:
        continue
    lt = int(m.group(1))
    if lt not in (7, 8, 9, 10, 13, 26):
        continue
    nm = re.search(r'(?m)^\s*debugname\s+"([^"]*)"', b)
    stocks = re.findall(r"(?m)^\s*logicstock\s+(\d+)\s+(\d+)\s+(\d+)", b)
    idx67 = [i for i, (g, q, f) in enumerate(stocks) if g == "67"]
    prods = re.findall(r"(?m)^\s*logicproduction\s+(.+)$", b)
    print(f"logictype {lt} ({nm.group(1) if nm else '?'}): logicstock x{len(stocks)}, "
          f"indeks 67 = {idx67}, produkcja={len(prods)}")
