"""Progress of the revision campaigns: finished runs vs target per results folder.

    .venv/Scripts/python.exe scripts/progress.py            (or double-click progress.bat)
"""
import os
from datetime import datetime
from pathlib import Path
import re

RES = Path(os.environ.get("OPERAITOR_RESULTS", "operaitor_results"))
LLM_MODES = ("lucky", "judge", "llmtwin", "admit", "admit_nosim")
# folder: (modes, replicates, clock tag)
PLAN = {
    "gpt-5-nano":    (LLM_MODES + ("passive",), 5, ""),
    "gpt-5-nano-v1": (LLM_MODES + ("passive",), 5, ""),
    "qwen3-8b":      (LLM_MODES + ("passive",), 2, ""),  # local models: paper run + 1 replicate
    "mistral-7b":    (LLM_MODES + ("passive",), 2, ""),
    "llama3.2-3b":   (LLM_MODES + ("passive",), 2, ""),
    "rules":         (("rules", "ruletwin", "passive"), 5, ""),
}
N_SCN = 20


def tag(rep: int, clock: str) -> str:
    return (f"_{clock}" if clock else "") + (f"_r{rep}" if rep > 1 else "")


def main() -> None:
    print(f"{datetime.now():%Y-%m-%d %H:%M}   results: {RES}\n")
    print(f"{'campaign':15s} {'done':>9s}   per replicate (r1 = paper)     last line of campaign.log")
    for folder, (modes, reps, clock) in PLAN.items():
        runs = RES / folder / "runs"
        if not runs.is_dir():
            print(f"{folder:15s} {'not started':>9s}")
            continue
        names = {p.stem for p in runs.glob("*.json")}
        per = []
        for r in range(1, reps + 1):
            per.append(sum(f"{s}_{m}{tag(r, clock)}" in names for m in modes
                           for s in [f"{c}{i:02d}" for c, n in (("S", 10), ("D", 4), ("C", 3), ("T", 3))
                                     for i in range(1, n + 1)]))
        total, target = sum(per), reps * len(modes) * N_SCN
        log = RES / folder / "campaign.log"
        last = ""
        if log.exists():
            lines = [l for l in log.read_text(encoding="utf-8", errors="replace").splitlines()
                     if re.match(r"^(\w{3} |===)", l)]
            last = lines[-1][:70] if lines else ""
        print(f"{folder:15s} {total:4d}/{target:<4d}   " + " ".join(f"r{i + 1}:{n:3d}" for i, n in enumerate(per))
              + f"   {last}")
    rt = [p for p in (RES / "gpt-5-nano" / "runs").glob("*_rt*.json")] if (RES / "gpt-5-nano" / "runs").is_dir() else []
    print(f"\nreal-time runs so far: {len(rt)}")


if __name__ == "__main__":
    main()
