"""Summarize the two prediction crossover runs, excluding warm-up."""
import json
from pathlib import Path

root = Path.home() / "AI" / "DeepSeek-1214"
rows = [json.loads(line) for line in (root / "forecast14.jsonl").read_text().splitlines() if line.strip()]
for labels in (("forecast",), ("reverse",), ("forecast", "reverse")):
    for mode in (0, 1):
        runs = [r for r in rows if r["label"] in labels and r["mode"] == mode]
        if any(sum(r["case"] == n for r in runs) != 2 * len(labels) for n in range(3)):
            raise ValueError("Expected one complete pair of runs in forecast14.jsonl")
        elapsed = sum(r["elapsed"] - r["first"] for r in runs)
        rate = sum(r["tokens"] - 1 for r in runs) / elapsed
        pred = [v for r in runs for v in r["pred"]]
        issued, matched = (sum(int(v[i]) for v in pred) for i in (0, 1))
        print("+".join(labels), mode, len(runs), f"{rate:.2f} tok/s", f"{matched}/{issued} matched")
