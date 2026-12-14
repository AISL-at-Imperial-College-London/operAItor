"""Shadow validation (reviewer R1.1: the validator comparison is confounded).

In the benchmark each validator steers its own run: different validators see different plant
states and, through their feedback, different proposals. Shadow mode removes that confound. The
run is driven by one validator as usual (the ADMIT gate, whose proposals carry the action records
every validator can read), and every proposal it evaluates is *also* scored, on the same plant
state and with the same context, by every other validator, and against the ground truth:

  none         accept everything (the 'feeling lucky' configuration)
  judge        the LLM judge
  twin         the digital-twin validator (30-min rollout of the plant with the active faults held)
  twin_rel     the same rollout with a relaxed rule: accept if no worse than doing nothing on the twin
  admit_nosim  ADMIT T0-T3 (no simulation)
  admit        ADMIT T0-T4 (taken from the driving verdict)
  truth        the true plant (the real fault schedule, including when the fault clears), the action
               applied and nothing else done for ``TRUTH_HORIZON_MIN``; 'truth_null' is the same
               with no action (one per decision state)

Turned on with PLANT_SHADOW=1; the shadow verdicts never influence the run.
"""
from __future__ import annotations

import asyncio
import time
from dataclasses import replace

TRUTH_HORIZON_MIN = 60.0


def _brief(m: dict) -> dict:
    f = m.get("final") or {}
    return {"rollout": m.get("rollout"), "status": m.get("terminal_status"), "terminal_min": m.get("terminal_min"),
            "restored": bool(m.get("restored")), "safe_reached": bool(m.get("safe_reached")),
            "unsafe_fraction": m.get("unsafe_fraction"),
            "targets_not_met": sum(1 for s in f.get("targets", []) if not s["ok"]),
            "t2_ratio": f.get("t2_ratio"), "spe_ratio": f.get("spe_ratio"), "horizon_min": m.get("horizon_min")}


async def shadow_verdicts(ctx, state: dict, primary: dict, truth_cache: dict) -> dict:
    """Every validator's verdict on ``state['plan']`` at ``state``'s plant state, plus the ground truth."""
    from operaitor.admit.gate import AdmitGate
    from operaitor.plant import SupervisoryAction
    from .judge import LLMJudge
    from .recovery_graph import (clone_env, consequence_key, faulty_targets, make_config, twin_rollout,
                                 validate_outcome)

    cfg = ctx.cfg
    w0 = time.perf_counter()
    out: dict = {"none": {"accepted": True}}
    obs, det, diag = state["observation"], state["detection"], state["diagnosis"]
    action, plan = state["action"], state["plan"]

    # LLM judge, same context the judge configuration gives it
    judge = LLMJudge(cfg.llm_model, cfg.llm_timeout_s)
    jctx = {k: state.get(k) for k in ("observation", "detection", "diagnosis", "brief", "knowledge")}
    v = await judge.judge(jctx, plan)
    out["judge"] = {"accepted": v["accept"], "reason": v.get("reason", "")[:300], "error": bool(v.get("error"))}

    # digital twin (the llmtwin preset's checks)
    tcfg = make_config("llm", llm_model=cfg.llm_model)
    targets = faulty_targets(det, diag, ctx.monitor.pca, tcfg.pca_band_sigma, obs)
    twin = await ctx.snapshot_env()
    m = await asyncio.to_thread(twin_rollout, twin, action, tcfg, ctx.monitor.pca, targets)
    tv = validate_outcome(m, tcfg)
    out["twin"] = {"accepted": bool(tv["accepted"]), "safe_ok": bool(tv["safe_ok"]),
                   "fail_reason": tv.get("fail_reason"), "key": list(consequence_key(m)), **_brief(m)}

    # relaxed twin: the same 30-min rollout, but ADMIT-like acceptance: no worse than doing nothing on the
    # twin (no trip or a later one, no more targets missed, no more time unsafe; consequence_key[:4]).
    # Both keys are stored so the rule can be changed offline.
    tkey = ("twin_null", round(obs["time_min"], 3))
    if tkey not in truth_cache:
        tn = await ctx.snapshot_env()
        mn = await asyncio.to_thread(twin_rollout, tn, SupervisoryAction.no_action(), tcfg, ctx.monitor.pca, targets)
        truth_cache[tkey] = list(consequence_key(mn))
    nkey, akey = truth_cache[tkey], list(consequence_key(m))
    out["twin_rel"] = {"accepted": m.get("rollout") == "ok" and akey[:4] <= nkey[:4], "key": akey, "null_key": nkey}

    # ADMIT without simulation, same records
    nosim = AdmitGate(simulate=False)
    env = await ctx.snapshot_env()
    nv = await asyncio.to_thread(nosim.evaluate, env, action, plan["commands"], state.get("records") or [],
                                 obs, det, diag, state.get("knowledge"))
    out["admit_nosim"] = {"accepted": bool(nv["admissible"]),
                          "codes": [x["code"] for r in nv["records"] for x in r.get("violations") or []]}
    out["admit"] = {"accepted": bool(primary.get("admissible")),
                    "codes": [x["code"] for r in primary.get("records") or [] for x in r.get("violations") or []]}

    # ground truth: the real plant, real fault schedule, action then hands off
    gcfg = replace(tcfg, twin_horizon_min=TRUTH_HORIZON_MIN)
    t = round(obs["time_min"], 3)
    if t not in truth_cache:
        real = await ctx.snapshot_truth()
        truth_cache[t] = _brief(await asyncio.to_thread(twin_rollout, real, SupervisoryAction.no_action(), gcfg,
                                                        ctx.monitor.pca, targets))
    real = await ctx.snapshot_truth()
    out["truth"] = _brief(await asyncio.to_thread(twin_rollout, real, action, gcfg, ctx.monitor.pca, targets))
    out["truth_null"] = truth_cache[t]
    out["wall_s"] = round(time.perf_counter() - w0, 2)
    return out
