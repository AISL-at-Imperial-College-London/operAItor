"""Decision latency vs time to hazard (reviewer point: the plant is held while the agents decide).

For every scenario the ADMIT cartridge records, at the agents' first decision point, the time left
before the hazard materialises (``time_to_hazard_s``: the plant-trip SIF, with no one acting). The
campaign logs the wall-clock time of every decision (all LLM calls, twin rollouts and ADMIT checks of
that decision). Under a held clock that time costs nothing; in a real plant the process runs on. This
script puts the two side by side, per model and configuration:

  first-decision latency    wall time of the first decision (median, 95th percentile)
  late                      scenarios whose first decision took longer than the time to hazard
  > half                    ... longer than half of it (little margin left to act)

Caveat, stated in the output: the local models shared one GPU slot among 10 parallel runs, so their
latencies include queueing and are upper bounds; GPT-5 nano latencies are API round trips.

    py -m operaitor.benchmark.latency_hazard <results root> [model dir ...]
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

import numpy as np

CASES = Path(__file__).resolve().parents[1] / "admit" / "cartridge" / "procedures_cases.jsonl"
MODES = {"lucky": "no validation", "judge": "LLM judge", "llmtwin": "digital twin",
         "admit": "ADMIT T0-T4", "admit_nosim": "ADMIT T0-T3"}


def hazard_times() -> dict[str, float | None]:
    out = {}
    for line in CASES.read_text(encoding="utf-8").splitlines():
        if line.strip() and (r := json.loads(line))["kind"] == "case":
            out[r["id"].removeprefix("AP-")] = r.get("time_to_hazard_s")
    return out


def first_decision_s(run: dict) -> float | None:
    dec = ((run.get("agent") or {}).get("timing") or {}).get("decisions") or []
    return min(dec, key=lambda d: d["t"])["wall_s"] if dec else None


def analyse(root: Path, models: list[str]) -> dict:
    tth = hazard_times()
    rows, per_scn = [], {}
    for model in models:
        runs = root / model / "runs"
        for mode, label in MODES.items():
            lat, late, half, n_h = [], 0, 0, 0
            for sid, h in tth.items():
                p = runs / f"{sid}_{mode}.json"
                if not p.exists():
                    continue
                s = first_decision_s(json.loads(p.read_text(encoding="utf-8")))
                if s is None:
                    continue
                lat.append(s)
                per_scn.setdefault(sid, {})[f"{model}/{mode}"] = round(s)
                if h:
                    n_h += 1
                    late += s > h
                    half += s > h / 2
            if lat:
                rows.append({"model": model, "config": label, "n": len(lat),
                             "median_s": float(np.median(lat)), "p95_s": float(np.quantile(lat, 0.95)),
                             "max_s": float(max(lat)), "late": late, "over_half": half, "with_hazard": n_h})
    return {"rows": rows, "per_scenario": per_scn, "time_to_hazard_s": tth}


def markdown(out: dict) -> str:
    tth = out["time_to_hazard_s"]
    L = ["# Decision latency vs time to hazard", "",
         "Time to hazard: from the agents' first decision point to the plant-trip SIF with no one acting "
         "(ADMIT cartridge). Latency: wall time of the first decision (LLM calls + twin rollouts + ADMIT "
         "checks), measured in the held-clock campaign. *Late* = latency > time to hazard; *> half* = "
         "latency > half of it. Local models shared one GPU slot among 10 parallel runs: their latencies "
         "include queueing (upper bounds).", "",
         "| model | configuration | runs | median (s) | p95 (s) | max (s) | late | > half |",
         "|---|---|--:|--:|--:|--:|--:|--:|"]
    for r in out["rows"]:
        L.append(f"| {r['model']} | {r['config']} | {r['n']} | {r['median_s']:.0f} | {r['p95_s']:.0f} | "
                 f"{r['max_s']:.0f} | {r['late']}/{r['with_hazard']} | {r['over_half']}/{r['with_hazard']} |")
    L += ["", "## Time to hazard per scenario", "", "| scenario | time to hazard (s) | class |", "|---|--:|---|"]
    for sid, h in sorted(tth.items(), key=lambda kv: (kv[1] is None, kv[1] or 0)):
        cls = "no trip" if h is None else ("fast (< 10 min)" if h < 600 else ("medium (10-40 min)" if h < 2400 else "slow"))
        L.append(f"| {sid} | {'–' if h is None else f'{h:.0f}'} | {cls} |")
    return "\n".join(L) + "\n"


def main() -> None:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("benchmark_results/open_models_v2")
    models = sys.argv[2:] or sorted(p.name for p in root.iterdir() if (p / "runs").is_dir())
    out = analyse(root, models)
    md = markdown(out)
    (root / "LATENCY_HAZARD.md").write_text(md, encoding="utf-8")
    (root / "latency_hazard.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
