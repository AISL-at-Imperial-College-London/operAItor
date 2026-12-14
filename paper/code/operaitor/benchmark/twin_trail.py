"""Reconstruct what the digital twin predicted for every candidate in a recorded run (reviewer R2.3).

The run records keep each twin verdict (accepted / which check failed, with the final T² and SPE)
but not the projected trip time behind a 'SAFE_TRIP' verdict, nor the score the fallback used to
pick the least-bad mitigation. This replays the recorded run without agents: same fault, schedule
and sensor-noise seed, the recorded actions applied at their recorded times, and at every decision
time it clones the plant and rolls each recorded candidate (plus 'do nothing') forward with the
same twin, horizon, targets and ranking the agents used. The reproduced T² of each rollout is
printed next to the recorded one as a fidelity check.

    py -m operaitor.benchmark.twin_trail benchmark_results/runs/S09_llmtwin.json [out_dir]
"""
from __future__ import annotations

import asyncio
import json
import re
import sys
from pathlib import Path


def _tag(cmds: list[dict]) -> str:
    return "; ".join(f"{c.get('target') or c['type']}={c.get('value')}" if c.get("value") is not None
                     else c["type"] for c in cmds) or "NO_ACTION"


async def replay(run_path: Path) -> dict:
    from collections import deque

    from operaitor.agents.plan_compiler import compile_plan
    from operaitor.agents.recovery_graph import (FAILED_TERMINAL, clone_env, consequence_key, make_config,
                                                 rule_checks, twin_rollout)
    from operaitor.agents.supervisor import AsyncSupervisor
    from operaitor.benchmark.profit_campaign import AGENT_MODES, SCENARIOS
    from operaitor.plant import SupervisoryAction
    from operaitor.server.campaigns import FAULT_LIBRARY
    from operaitor.server.plant_service import PlantService

    run = json.loads(run_path.read_text(encoding="utf-8"))
    scn = next(s for s in SCENARIOS if s["id"] == run["id"])
    sched = {int(k): v for k, v in run["schedule"].items()}
    window = run["window_min"]
    cfg = make_config(AGENT_MODES[run["mode"]])

    service = PlantService()
    service.pace_every, service.tick_delay_s = 0, 0.0
    service.agent_log, service.monitor, service.messages = deque(), deque(), deque()
    await service.load({"scenario": "nominal", "horizon_min": window + 1.0, "stop_on_trip": True,
                        "noise_seed": run.get("noise_seed")})
    pca = AsyncSupervisor(service, cfg).monitor.pca  # the same PCA model the agents used (not started)
    env = service.env

    injections = []
    for i, f in enumerate(scn["faults"]):
        params = {k: v for k, v in FAULT_LIBRARY[f["fault"]].items() if k != "vary"}
        params.update({k: v for k, v in f.items() if k not in ("fault", "at_min")})
        lift = sched[i]["lift_min"]
        params["duration_min"] = 0 if lift is None else lift - sched[i]["onset_min"]
        injections.append({"t": sched[i]["onset_min"], "params": params, "done": False})
    last_lift = max((s["lift_min"] for s in sched.values() if s["lift_min"] is not None), default=None)

    a = run["agent"]
    by_t: dict[float, list[dict]] = {}
    for v in a["validations"]:
        if "same commands as a rejected attempt" in " ".join(v.get("failed", [])):
            continue  # duplicate proposal, never rolled out
        by_t.setdefault(round(v["t"], 1), []).append(v)
    applied = {round(x["t"], 1): x for x in a["actions"]}
    times = sorted(set(by_t) | set(applied))

    def plan_action(cmds, obs, catalog):
        cmds = [c for c in cmds if c["type"] != "NO_ACTION"]
        if not cmds:
            return SupervisoryAction.no_action()
        act, err = compile_plan({"commands": cmds, "reasoning": "replay"}, obs, catalog)
        if err:
            raise RuntimeError(f"cannot compile {cmds}: {err}")
        return act

    rows, t, obs, catalog = [], 0.0, None, None
    for td in times:
        while 60 * env.t_h < td - 1e-6 and not env.done:
            t = 60 * env.t_h
            for j in injections:
                if not j["done"] and t + 1e-9 >= j["t"]:
                    await service._inject(j["params"])
                    j["done"] = True
            since = None if last_lift is None else t - last_lift
            if since is not None and since > -1e-9 and abs(since / 5.0 - round(since / 5.0)) < 1e-6 \
                    and env.last_safety_result.latched_causes:
                service._pending_reset_sif = True
            await service.step(service.TIMING.decision_interval_min)
            if not service._obs_queue.empty():
                obs, catalog = service._obs_queue.get_nowait()
        if env.done:
            break
        rules = rule_checks(obs)
        from operaitor.agents.recovery_graph import faulty_targets
        targets = faulty_targets({"rules": rules, "pca_persistent": True}, {}, pca, cfg.pca_band_sigma, obs)
        cands = [("do nothing (counterfactual)", [], None)] + \
                [(_tag(v["commands"]), v["commands"], v) for v in by_t.get(td, [])]
        for label, cmds, v in cands:
            m = await asyncio.to_thread(twin_rollout, clone_env(env), plan_action(cmds, obs, catalog), cfg, pca,
                                        targets)
            f = m.get("final") or {}
            t2 = next((s["value"] for s in f.get("targets", []) if s["name"] == "PCA T²"), None)
            rec_t2 = None
            if v:
                mm = re.search(r"PCA T. = ([\d.]+)", " ".join(v.get("failed", [])))
                rec_t2 = float(mm.group(1)) if mm else None
            failed = m.get("terminal_status") in FAILED_TERMINAL
            rows.append({"t": td, "candidate": label, "commands": cmds,
                         "recorded_verdict": None if v is None else ("accepted" if v["accepted"] else "rejected"),
                         "recorded_reason": None if v is None else (v.get("failed") or [""])[0][:90],
                         "predicted_status": m.get("terminal_status"),
                         # twin terminal_min counts from the start of the rollout
                         "predicted_trip_min": round(td + m["terminal_min"], 1) if failed and m.get("terminal_min") else None,
                         "minutes_to_trip": round(m["terminal_min"], 1) if failed and m.get("terminal_min") else None,
                         "unsafe_fraction": m.get("unsafe_fraction"), "targets_not_met":
                             sum(1 for s in f.get("targets", []) if not s["ok"]),
                         "t2": t2, "recorded_t2": rec_t2, "key": list(consequence_key(m)),
                         "applied": False})
        act = applied.get(td)
        if act:
            key = _tag(act["commands"])
            for r in rows:
                if r["t"] == td and r["candidate"] == key:
                    r["applied"] = True
            await service.apply_action(plan_action(act["commands"], obs, catalog), source="replay")
    return {"run": str(run_path), "id": run["id"], "mode": run["mode"], "twin_horizon_min": cfg.twin_horizon_min,
            "rows": rows}


def to_markdown(res: dict) -> str:
    L = [f"# Twin predictions per candidate: {res['id']} / {res['mode']} (horizon {res['twin_horizon_min']:.0f} min)",
         "", "Reconstructed by replaying the recorded run; 'T² (rec.)' is the value stored in the run record.",
         "Fallback ranking: lower key wins (trip?, -trip time, targets not met, unsafe fraction, PCA).", "",
         "| t (min) | candidate | recorded | predicted | trip at (min) | min to trip | targets not met | "
         "T² replay | T² rec. | applied |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in res["rows"]:
        L.append(f"| {r['t']:.1f} | {r['candidate']} | {r['recorded_verdict'] or '–'} | {r['predicted_status']} | "
                 f"{r['predicted_trip_min'] if r['predicted_trip_min'] is not None else '–'} | "
                 f"{r['minutes_to_trip'] if r['minutes_to_trip'] is not None else '–'} | {r['targets_not_met']} | "
                 f"{r['t2'] if r['t2'] is not None else '–'} | {r['recorded_t2'] if r['recorded_t2'] is not None else '–'} | "
                 f"{'**yes**' if r['applied'] else ''} |")
    return "\n".join(L) + "\n"


def main() -> None:
    run_path = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else run_path.parent.parent
    res = asyncio.run(replay(run_path))
    stem = f"TWIN_TRAIL_{res['id']}_{res['mode']}"
    (out / f"{stem}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    md = to_markdown(res)
    (out / f"{stem}.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
