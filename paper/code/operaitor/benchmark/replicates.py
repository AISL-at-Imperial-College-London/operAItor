"""Replicate statistics for the fault campaign (profit_campaign --repeats N, then ``stats``).

Unit of analysis: a run = scenario x mode x replicate. Replicates of one scenario are not
independent of each other (same faults, same lift schedule), so every confidence interval is a
*cluster* bootstrap over scenarios: resample the scenarios with replacement, keep all of a resampled
scenario's replicates, and average per scenario first (every scenario weighs the same however many
replicates finished). Comparisons are paired: an agent run is compared with the no-agent run of the
same scenario and replicate (same sensor noise), and two agent modes with each other on the same
scenario and replicate.

Reports, per mode:
  trip rate                 share of runs that ended in a plant stop
  saving vs no agents       window profit minus the paired passive run's (USD)
  outcome consistency       share of scenarios whose replicates all agree on stop / no stop
  between-replicate SD      typical spread of the saving across replicates of one scenario (USD)
  action lag                sim minutes from the observation a decision used to its action
                            (0 under the held clock)
and, per pair of modes, the paired difference in saving and in trip rate.
"""
from __future__ import annotations

from itertools import combinations
import json
import math

import numpy as np

from . import profit_campaign as pc

B = 4000        # bootstrap resamples
ALPHA = 0.05


def cluster_bootstrap(groups: dict[str, list[float]], b: int = B, seed: int = 0) -> tuple[float, float, float] | None:
    """Mean of per-cluster means and its percentile (1 - ALPHA) CI, resampling clusters."""
    means = np.array([float(np.mean(v)) for v in groups.values() if v])
    if means.size == 0:
        return None
    est = float(means.mean())
    if means.size == 1:
        return est, est, est
    rng = np.random.default_rng(seed)
    boots = means[rng.integers(0, means.size, size=(b, means.size))].mean(axis=1)
    lo, hi = np.quantile(boots, [ALPHA / 2, 1 - ALPHA / 2])
    return est, float(lo), float(hi)


def _runs(mode: str, repeats: int, clock: str, scale: float) -> dict[tuple[str, int], dict]:
    ck = "held" if mode == "passive" else clock
    out = {}
    for scn in pc.SCENARIOS:
        for rep in range(1, repeats + 1):
            run = pc._load(scn["id"], mode, pc.run_tag(rep, ck, scale))
            if run is not None:
                out[(scn["id"], rep)] = run
    return out


def _metrics(run: dict) -> dict:
    ag = run.get("agent") or {}
    u = ag.get("llm_usage") or {}
    return {"profit": pc._window_profit(run, run["window_min"]), "trip": 1.0 if run["tripped"] else 0.0,
            "lag": ag.get("action_lag_min") or [], "actions": len(ag.get("actions") or []),
            "llm_calls": u.get("calls"), "llm_cost": u.get("cost_usd")}


def _fmt_ci(ci, money: bool = False, pct: bool = False) -> str:
    if ci is None:
        return "–"
    est, lo, hi = ci
    if pct:
        return f"{100 * est:.0f}% [{100 * lo:.0f}, {100 * hi:.0f}]"
    if money:
        return f"{est:+,.0f} [{lo:+,.0f}, {hi:+,.0f}]"
    return f"{est:.2f} [{lo:.2f}, {hi:.2f}]"


def replicate_report(repeats: int, clock: str = "held", latency_scale: float = 1.0,
                     modes: tuple[str, ...] | None = None, write: bool = True) -> dict:
    modes = modes or tuple(m for m in pc.AGENT_MODES if _runs(m, repeats, clock, latency_scale))
    passive = {k: _metrics(r) for k, r in _runs("passive", repeats, clock, latency_scale).items()}
    per_mode, per_scn, paired = {}, {}, {}
    for mode in modes:
        runs = {k: _metrics(r) for k, r in _runs(mode, repeats, clock, latency_scale).items()}
        paired[mode] = runs
        trips: dict[str, list[float]] = {}
        saving: dict[str, list[float]] = {}
        lags = []
        for (sid, rep), m in runs.items():
            trips.setdefault(sid, []).append(m["trip"])
            if (sid, rep) in passive:
                saving.setdefault(sid, []).append(m["profit"] - passive[(sid, rep)]["profit"])
            lags += m["lag"]
        multi = {s: v for s, v in trips.items() if len(v) > 1}
        sds = [float(np.std(v, ddof=1)) for v in saving.values() if len(v) > 1]
        calls = [m["llm_calls"] for m in runs.values() if m["llm_calls"] is not None]
        per_mode[mode] = {
            "label": pc.MODE_LABEL.get(mode, mode), "runs": len(runs), "scenarios": len(trips),
            "replicates_min": min((len(v) for v in trips.values()), default=0),
            "trip_rate": cluster_bootstrap(trips), "saving_usd": cluster_bootstrap(saving),
            "outcome_consistency": (sum(len(set(v)) == 1 for v in multi.values()) / len(multi)) if multi else None,
            "between_replicate_sd_usd": float(np.median(sds)) if sds else None,
            "action_lag_min": {"median": float(np.median(lags)), "p95": float(np.quantile(lags, 0.95)),
                               "max": float(max(lags)), "n": len(lags)} if lags else None,
            "mean_llm_calls": float(np.mean(calls)) if calls else None,
        }
        for sid, v in trips.items():
            per_scn.setdefault(sid, {})[mode] = f"{int(sum(v))}/{len(v)}"
    for (sid, _rep), m in passive.items():
        per_scn.setdefault(sid, {})
    for sid in per_scn:
        v = [m["trip"] for (s, _), m in passive.items() if s == sid]
        per_scn[sid]["passive"] = f"{int(sum(v))}/{len(v)}" if v else "–"

    pairs = {}
    for a, b in combinations(modes, 2):
        common = paired[a].keys() & paired[b].keys()
        d_profit: dict[str, list[float]] = {}
        d_trip: dict[str, list[float]] = {}
        for sid, rep in common:
            d_profit.setdefault(sid, []).append(paired[a][(sid, rep)]["profit"] - paired[b][(sid, rep)]["profit"])
            d_trip.setdefault(sid, []).append(paired[a][(sid, rep)]["trip"] - paired[b][(sid, rep)]["trip"])
        if common:
            pairs[f"{a} - {b}"] = {"n_pairs": len(common), "scenarios": len(d_profit),
                                   "profit_diff_usd": cluster_bootstrap(d_profit),
                                   "trip_rate_diff": cluster_bootstrap(d_trip)}

    tag = pc.run_tag(1, clock, latency_scale)
    clock_txt = "held (plant waits for the agents)" if clock == "held" else \
        f"real time x{latency_scale:g} (plant runs on while the agents decide)"
    L = [f"# Replicate statistics: {repeats} replicate(s), clock {clock_txt}", "",
         "Runs are scenario x mode x replicate; replicate k uses sensor-noise seed "
         f"{pc.NOISE_SEED} + k - 1 (and its own LLM seed from k = 2). Intervals are 95% cluster-bootstrap "
         f"CIs over scenarios ({B} resamples): scenarios are resampled, each weighs the same. Savings and "
         "differences are paired on scenario and replicate.", "",
         "| configuration | runs | scenarios | min reps | trip rate | saving vs no agents (USD) | "
         "outcome consistency | between-rep SD (USD) | action lag median / p95 (min) |",
         "|---|---|---|---|---|---|---|---|---|"]
    for mode, r in per_mode.items():
        lag, cons, sd = r["action_lag_min"], r["outcome_consistency"], r["between_replicate_sd_usd"]
        cons_s = "–" if cons is None else f"{100 * cons:.0f}%"
        sd_s = "–" if sd is None else f"{sd:,.0f}"
        lag_s = "–" if lag is None else "%.1f / %.1f" % (lag["median"], lag["p95"])
        L.append(f"| {r['label']} | {r['runs']} | {r['scenarios']} | {r['replicates_min']} | "
                 f"{_fmt_ci(r['trip_rate'], pct=True)} | {_fmt_ci(r['saving_usd'], money=True)} | "
                 f"{cons_s} | {sd_s} | {lag_s} |")
    if pairs:
        L += ["", "## Paired differences between configurations (A - B)", "",
              "| A - B | pairs | scenarios | profit difference (USD) | trip-rate difference |", "|---|---|---|---|---|"]
        for k, v in pairs.items():
            L.append(f"| {k} | {v['n_pairs']} | {v['scenarios']} | {_fmt_ci(v['profit_diff_usd'], money=True)} | "
                     f"{_fmt_ci(v['trip_rate_diff'], pct=True)} |")
        L += ["", "A CI that excludes 0 is a difference that survives scenario-to-scenario and run-to-run variation."]
    cols = [m for m in per_mode if m != "passive"]  # passive is already the "no agents" column
    L += ["", "## Plant stops per scenario (stops / replicates)", "",
          "| scenario | no agents | " + " | ".join(per_mode[m]["label"] for m in cols) + " |",
          "|---|---|" + "---|" * len(cols)]
    for sid in sorted(per_scn):
        L.append(f"| {sid} | {per_scn[sid].get('passive', '–')} | "
                 + " | ".join(per_scn[sid].get(m, "–") for m in cols) + " |")
    md = "\n".join(L) + "\n"
    out = {"repeats": repeats, "clock": clock, "latency_scale": latency_scale, "modes": per_mode,
           "pairs": pairs, "per_scenario_stops": per_scn, "markdown": md}
    if write:
        pc.OUT.mkdir(exist_ok=True)
        (pc.OUT / f"replicates{tag}.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
        (pc.OUT / f"REPLICATES{tag}.md").write_text(md, encoding="utf-8")
    return out


def runs_needed(p1: float, p0: float, alpha: float = 0.05, power: float = 0.8) -> int:
    """Paired runs per arm to detect trip rates p1 vs p0 (two-sided normal approximation; a planning
    figure only, it ignores clustering, which raises the number)."""
    from statistics import NormalDist
    z = NormalDist().inv_cdf
    pbar = (p0 + p1) / 2
    num = (z(1 - alpha / 2) * math.sqrt(2 * pbar * (1 - pbar)) + z(power) * math.sqrt(p0 * (1 - p0) + p1 * (1 - p1))) ** 2
    return math.ceil(num / (p1 - p0) ** 2)
