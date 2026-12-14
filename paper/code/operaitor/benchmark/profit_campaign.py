"""20-scenario fault benchmark with profit accounting: passive plant (BPCS + SIF only) vs agents.

Scenario groups (SCENARIOS below)
  single         10 x one fault
  pair_indep      4 x two faults that do not influence each other (different units / loops)
  pair_coupled    3 x two faults that act on the same variables
  triple_none     1 x three faults, no interaction
  triple_2plus1   1 x three faults, two interact + one isolated
  triple_all      1 x three faults, all interact

Protocol per scenario (same plant, same seeds, same economics for every run)
  1. probe    : faults injected and never lifted, nobody acts (only the BPCS loops and the SIFs).
                Gives the time T_trip at which the plant would trip (plant-trip SIF latches).
  2. lift     : each fault is lifted (cleared) at T_trip + 10 min (never earlier than 10 min after
                its own onset). If the probe does not trip within 240 min, each fault is lifted
                30 min after its onset.
  3. passive  : faults with that lift schedule, nobody acts             -> baseline profit
     lucky / judge / llmtwin : the same faults with the LLM agents (gpt-5-nano by default) in
                autonomous mode, validated by nothing / an LLM judge / the digital twin
  A nominal run (no fault) gives the reference profit for the same window.
  After the faults are lifted a "shift operator" requests a SIF reset every 5 min (it only resets
  latches whose variable is back inside the reset band); plant-trip latches end the episode.

    py -3 -m operaitor.benchmark.profit_campaign probe   --jobs 21      # phase 1 (+ nominal reference)
    py -3 -m operaitor.benchmark.profit_campaign compare --jobs 20      # phase 3: agents + passive (needs phase 1)
    py -3 -m operaitor.benchmark.profit_campaign report                 # tables -> benchmark_results/
    py -3 -m operaitor.benchmark.profit_campaign one S01 agents         # a single run, live log

Repeats and the plant clock (reviewer-requested robustness checks)
  --repeats N        run every scenario x mode N times. Replicate k uses sensor-noise seed
                     NOISE_SEED + k - 1 and, from k = 2, PLANT_LLM_SEED = that seed (the LLM's own
                     sampling varies too). Replicate 1 is the original protocol, so earlier result
                     files count as replicate 1. The lift schedule comes from replicate 1's probe for
                     every replicate (same faults, same lift times); passive runs are repeated so each
                     agent replicate has a paired no-agent baseline with the same noise.
  --clock held       (default) the plant waits while the agents decide: every action lands on the
                     state the agents analysed (upper bound on what the agents can achieve).
  --clock realtime   the plant keeps running while the agents decide: each wall-clock second the
                     agents spend busy advances the plant by --latency-scale seconds (1 = real time;
                     2, 5 = a model 2x / 5x slower). The plant moves in 0.5-min steps, so the delay
                     is rounded to the nearest step. Idle monitoring cycles are not paced.
    py -3 -m operaitor.benchmark.profit_campaign compare lucky admit passive --repeats 5
    py -3 -m operaitor.benchmark.profit_campaign compare lucky admit --repeats 5 --clock realtime
    py -3 -m operaitor.benchmark.profit_campaign stats --repeats 5 [--clock realtime]   # CIs -> REPLICATES.md
"""
from __future__ import annotations

import argparse
import asyncio
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import os
from pathlib import Path
import sys
import time

from .economics import PRICES, hourly_margin, inventory_value, prices_dict

ROOT = Path.cwd()
OUT = Path(os.environ.get("PLANT_RESULTS_DIR", ROOT / "benchmark_results"))
RUNS = OUT / "runs"
ONSET = 10.0             # first fault onset [min]
LIFT_AFTER_TRIP = 10.0   # lift faults this long after the time the plant would have tripped
LIFT_NO_TRIP = 30.0      # ... or this long after onset if the plant would not trip
NOISE_SEED = 20260928    # sensor-noise seed of replicate 1 (MeasurementModel's default: the original runs)
CLOCKS = ("held", "realtime")
PROBE_WINDOW = 240.0
MIN_WINDOW = 120.0       # scenario window [min]
TAIL = 60.0              # run at least this long after the last lift
# run mode -> agent preset. Every action comes from the LLM (PLANT_LLM_MODEL, default
# gpt-5-nano; --model / --base-url select a local model).
AGENT_MODES = {"lucky": "llm_lucky", "judge": "llm_judge", "llmtwin": "llm", "admit": "llm_admit",
               "admit_nosim": "llm_admit_nosim",
               "rules": "rule", "ruletwin": "rule_twin"}  # non-LLM baselines (no LLM calls)
MODE_LABEL = {"rules": "Rule agent, no validation", "ruletwin": "Rule agent + digital twin",
              "passive": "No agents", "lucky": "LLM, no validation (feeling lucky)", "judge": "LLM + LLM judge",
              "llmtwin": "LLM + digital twin",
              "admit": "LLM planning + ADMIT gates (T0-T4, simulated)",
              "admit_nosim": "LLM planning + ADMIT gates (T0-T3, no simulation)"}


def F(fault: str, at: float = ONSET, **kw) -> dict:
    return {"fault": fault, "at_min": at, **kw}


SCENARIOS: list[dict] = [
    # ---------------------------------------------------------------- 10 single faults
    {"id": "S01", "group": "single", "faults": [F("reflux_pump_trip")]},
    {"id": "S02", "group": "single", "faults": [F("bottoms_pump_trip")]},
    {"id": "S03", "group": "single", "faults": [F("distillate_pump_trip")]},
    {"id": "S04", "group": "single", "faults": [F("feed_pump_trip")]},
    {"id": "S05", "group": "single", "faults": [F("cstr_outlet_capacity_loss")]},
    {"id": "S06", "group": "single", "faults": [F("h2_pcv_capacity_degradation")]},
    {"id": "S07", "group": "single", "faults": [F("reactor_heater_stuck_high")]},
    {"id": "S08", "group": "single", "faults": [F("condenser_cooling_loss")]},
    {"id": "S09", "group": "single", "faults": [F("reflux_drum_leak")]},
    {"id": "S10", "group": "single", "faults": [F("reactor_pressure_sensor_low_bias")]},
    # ---------------------------------------------------------------- 4 pairs, no interaction
    {"id": "D01", "group": "pair_indep",
     "faults": [F("reactor_pressure_sensor_low_bias"), F("bottoms_pump_trip", ONSET + 3)],
     "interaction": "reactor pressure loop vs reboiler level loop: different units, no shared loop or alarm"},
    {"id": "D02", "group": "pair_indep",
     "faults": [F("reactor_heater_stuck_high"), F("distillate_pump_trip")],
     "interaction": "reactor temperature (heater) vs reflux-drum level (distillate pump); simultaneous"},
    {"id": "D03", "group": "pair_indep",
     "faults": [F("h2_pcv_capacity_degradation"), F("reflux_pump_trip", ONSET + 5)],
     "interaction": "reactor H2 vent capacity vs column reflux: reactor gas side vs column top"},
    {"id": "D04", "group": "pair_indep",
     "faults": [F("reactor_pressure_sensor_low_bias"), F("reflux_drum_leak", ONSET + 2)],
     "interaction": "reactor pressure transmitter vs reflux-drum inventory"},
    # ---------------------------------------------------------------- 3 pairs that interact
    {"id": "C01", "group": "pair_coupled",
     "faults": [F("condenser_cooling_loss"), F("reflux_pump_trip", ONSET + 3)],
     "interaction": "both act on the column top: less condensation and no reflux -> column pressure and drum level"},
    {"id": "C02", "group": "pair_coupled",
     "faults": [F("h2_pcv_capacity_degradation"), F("reactor_pressure_sensor_low_bias", ONSET + 2)],
     "interaction": "both raise reactor pressure: the low-reading transmitter makes R_PIC close the degrading PCV"},
    {"id": "C03", "group": "pair_coupled",
     "faults": [F("reflux_drum_leak"), F("distillate_pump_trip", ONSET + 4)],
     "interaction": "both act on the reflux-drum level in opposite directions (leak drains, lost distillate fills)"},
    # ---------------------------------------------------------------- 3 triples
    {"id": "T01", "group": "triple_none",
     "faults": [F("h2_pcv_capacity_degradation"), F("distillate_pump_trip", ONSET + 2), F("bottoms_pump_trip", ONSET + 4)],
     "interaction": "reactor vent, drum level and reboiler level: three different loops"},
    {"id": "T02", "group": "triple_2plus1",
     "faults": [F("condenser_cooling_loss"), F("reactor_pressure_sensor_low_bias", ONSET + 1), F("reflux_pump_trip", ONSET + 3)],
     "interaction": "condenser loss + reflux trip interact at the column top; the reactor pressure sensor bias is isolated"},
    {"id": "T03", "group": "triple_all",
     "faults": [F("condenser_cooling_loss"), F("reflux_pump_trip", ONSET + 2), F("reflux_drum_leak", ONSET + 4)],
     "interaction": "condenser, reflux and drum leak all act on the column-top pressure / drum inventory"},
]
BY_ID = {s["id"]: s for s in SCENARIOS}

# key true process variables and the size of a "significant" deviation (interaction footprint)
FOOTPRINT_SCALE = {"cstr_pressure_bar": 0.10, "cstr_temperature_K": 1.0, "cstr_holdup_kmol": 2.0,
                   "column_pressure_bar": 0.02, "drum_holdup_kmol": 2.0, "reboiler_holdup_kmol": 2.0,
                   "top_temperature_K": 1.0, "bottom_temperature_K": 1.0, "distillate_x_acetone": 0.01,
                   "bottoms_x_acetone": 0.01, "column_min_tray_holdup_kmol": 0.2}


def _utf8() -> None:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")


def lift_schedule(scn: dict, probe: dict | None) -> dict:
    """onset/lift per fault index from the probe's trip time (see module doc); probe=None: never lifted."""
    trip = (probe or {}).get("trip_min")
    out = {}
    for i, f in enumerate(scn["faults"]):
        if probe is None:
            lift = None
        elif trip is not None:
            lift = round(max(trip + LIFT_AFTER_TRIP, f["at_min"] + 10.0), 2)
        else:
            lift = f["at_min"] + LIFT_NO_TRIP
        out[i] = {"onset_min": f["at_min"], "lift_min": lift}
    return out


def window_for(sched: dict) -> float:
    return max(MIN_WINDOW, max(v["lift_min"] for v in sched.values()) + TAIL)


def seed_for(rep: int) -> int:
    """Sensor-noise seed of replicate ``rep`` (1-based); replicate 1 is the original protocol."""
    return NOISE_SEED + rep - 1


def run_tag(rep: int = 1, clock: str = "held", latency_scale: float = 1.0) -> str:
    """Result-file suffix: '' for the original protocol (held clock, replicate 1)."""
    parts = []
    if clock == "realtime":
        parts.append("rt" if latency_scale == 1 else f"rt{latency_scale:g}x")
    if rep > 1:
        parts.append(f"r{rep}")
    return "".join("_" + x for x in parts)


class AgentClock:
    """How the plant waits for the agents after each 0.5-min step.

    held:     lock-step, the plant waits until the agents have processed the newest observation.
    realtime: while the agents are busy, the plant may run ``latency_scale`` sim-seconds per wall-second
              of agent time, counted from the moment the agents fell behind the plant. The plant takes
              its next step once that budget reaches half a step (nearest-step rounding).
    """

    def __init__(self, sup, clock: str = "held", latency_scale: float = 1.0, step_min: float = 0.5,
                 max_wait_s: float = 1800.0, service=None):
        if clock not in CLOCKS:
            raise ValueError(f"clock must be one of {CLOCKS}")
        self.sup, self.clock, self.scale, self.step_min = sup, clock, float(latency_scale), step_min
        self.max_wait_s, self.service = max_wait_s, service
        self.busy_since: tuple[float, float] | None = None  # (sim min, wall s) when the agents fell behind
        self.paced_steps = 0  # plant steps taken while the agents were still deciding

    def _behind(self, t_now: float) -> bool:
        sup = self.sup
        held = self.clock == "held" and self.service is not None and self.service.held
        return ((sup.last_cycle_t is None or sup.last_cycle_t + 1e-6 < t_now or held)
                and not sup._task.done())

    async def wait(self, t_now: float) -> None:
        if self.sup is None:
            return
        t0 = time.time()
        if self.clock == "realtime" and self.busy_since is None:
            self.busy_since = (t_now, t0)
        while self._behind(t_now) and time.time() - t0 < self.max_wait_s:
            if self.clock == "realtime":
                allowed = self.busy_since[0] + self.scale * (time.time() - self.busy_since[1]) / 60.0
                if allowed >= t_now + self.step_min / 2:
                    self.paced_steps += 1
                    return  # the plant moves on; the agents keep deciding on an older state
            await asyncio.sleep(0.01)
        self.busy_since = None  # caught up


async def run_scenario(scn: dict, mode: str, sched: dict, window: float, verbose: bool = False,
                       clock: str = "held", latency_scale: float = 1.0, noise_seed: int | None = None) -> dict:
    """mode: 'nominal' | 'probe' | 'passive' | 'agents' (only 'agents' runs the agents).
    clock / latency_scale: see AgentClock; noise_seed: sensor-noise seed (None: the plant default)."""
    from operaitor.server.campaigns import FAULT_LIBRARY
    from operaitor.server.plant_service import PlantService

    service = PlantService()
    service.pace_every, service.tick_delay_s = 0, 0.0  # no UI pacing
    from collections import deque
    service.agent_log = deque(maxlen=200_000)  # keep every agent event (the console keeps the last 600)
    service.monitor = deque(maxlen=200_000)
    service.messages = deque(maxlen=10_000)
    service.hold_for_agents = clock == "held"
    await service.load({"scenario": "nominal", "horizon_min": window + 1.0, "stop_on_trip": True,
                        "noise_seed": noise_seed})
    sup = None
    usage0 = None
    if mode in AGENT_MODES:
        from operaitor.agents.llm import DEFAULT_MODEL, USAGE
        from operaitor.agents.recovery_graph import make_config
        from operaitor.agents.supervisor import AsyncSupervisor
        model = os.environ.get("PLANT_LLM_MODEL") or DEFAULT_MODEL
        extra = {"use_kg": False} if os.environ.get("PLANT_USE_KG") == "0" else {}  # KG ablation
        if os.environ.get("PLANT_DIAGNOSER"):
            extra["diagnoser"] = os.environ["PLANT_DIAGNOSER"]
        sup = AsyncSupervisor(service, make_config(AGENT_MODES[mode], llm_model=model, **extra), mode="autonomous")
        usage0 = USAGE.summary()["total"]
        sup.start()
    injections = []
    for i, f in enumerate(scn["faults"]):
        params = {k: v for k, v in FAULT_LIBRARY[f["fault"]].items() if k != "vary"}
        params.update({k: v for k, v in f.items() if k not in ("fault", "at_min")})
        lift = sched[i]["lift_min"]
        params["duration_min"] = 0 if lift is None else lift - sched[i]["onset_min"]  # 0 = persistent
        injections.append({"t": sched[i]["onset_min"], "lift": lift, "params": params, "fault": f["fault"],
                           "done": False})
    lifts = [j["lift"] for j in injections if j["lift"] is not None]
    last_lift = max(lifts, default=None)

    env = service.env
    dt_h = service.TIMING.decision_interval_min / 60.0
    ticks, sif_seen, sif_first = [], set(), {}
    profit = {"acetone": 0.0, "ipa_credit": 0.0, "h2": 0.0, "feed": 0.0, "steam": 0.0, "heating": 0.0, "margin": 0.0}
    on_spec_kmol, off_spec_min, trip_min = 0.0, 0.0, None
    wall0 = time.time()

    agent_clock = AgentClock(sup, clock, latency_scale, service.TIMING.decision_interval_min, service=service)
    if os.environ.get("PLANT_SHADOW"):  # shadow scoring is not decision time: never release the plant for it
        service.hold_timeout_s = agent_clock.max_wait_s = 7 * 24 * 3600.0

    t = 0.0
    while t < window - 1e-9 and not env.done:
        for j in injections:
            if not j["done"] and t + 1e-9 >= j["t"]:
                await service._inject(j["params"])
                j["done"] = True
                if verbose:
                    print(f"{t:6.1f} inject {j['fault']} until {j['lift']}", flush=True)
        since = None if last_lift is None else t - last_lift
        if since is not None and since > -1e-9 and abs(since / 5.0 - round(since / 5.0)) < 1e-6 \
                and env.last_safety_result.latched_causes:
            service._pending_reset_sif = True  # shift operator: reset SIFs that are back in their band
        await service.step(service.TIMING.decision_interval_min)
        t = 60.0 * env.t_h
        summary = env.plant.operating_summary(env.y, env.last_actual)
        summary["feed_kmol_h"] = env.last_actual.fresh_ipa_feed
        m = hourly_margin(summary)
        for k in profit:
            profit[k] += m[k] * dt_h
        on_spec_kmol += m["on_spec_kmol_h"] * dt_h
        off_spec_min += 0.0 if m["on_spec"] else 60 * dt_h
        sr = env.last_safety_result
        for c in sr.latched_causes:
            if c not in sif_seen:
                sif_seen.add(c)
                sif_first[c] = round(t, 2)
        if sr.plant_trip_latched and trip_min is None:
            trip_min = round(t, 2)
        true = env.plant.measurements(env.y)
        ticks.append({"t": round(t, 2), "margin_usd_h": round(m["margin"], 2), "on_spec": m["on_spec"],
                      **{k: round(float(true[k]), 5) for k in FOOTPRINT_SCALE},
                      "sif": list(sr.latched_causes),
                      "alarms_listed": sum(1 for s in env.alarms.status.values() if s.state.value != "NORMAL")})
        await agent_clock.wait(t)
        if verbose and abs(t / 10.0 - round(t / 10.0)) < 1e-6:
            print(f"{t:6.1f} margin {m['margin']:8.1f} $/h  on-spec {m['on_spec']}  SIF {list(sr.latched_causes)}  "
                  f"alarms listed {ticks[-1]['alarms_listed']}", flush=True)

    status = env.outcomes.state.status.value
    end_t = 60.0 * env.t_h
    tripped = trip_min is not None or status in ("SAFE_TRIP", "DAMAGE", "MODEL_LIMIT", "NUMERICAL_FAILURE")
    if tripped and trip_min is None:
        trip_min = round(end_t, 2)
    # SIF trip vs unplanned shutdown because the plant left the model's valid region (README
    # "MODEL_LIMIT"; tray dry-out is now caught first by the COL_L_LL SIF). Both stop production and
    # pay the shutdown/startup penalty.
    stop_kind = None
    if tripped:
        stop_kind = "SIF" if status == "SAFE_TRIP" or sr_trip(env) else status
    penalty = PRICES.trip_penalty_usd if tripped else 0.0
    alarms_hist = [{"t": e.time_min, "id": e.alarm_id, "transition": e.transition, "by": e.by,
                    "priority": e.priority} for e in env.alarms.history]
    listed_end = [{"id": s.definition.alarm_id, "state": s.state.value} for s in env.alarms.status.values()
                  if s.state.value != "NORMAL"]
    agent = None
    if sup is not None:
        log = list(service.agent_log)
        mon = [m_ for m_ in service.monitor if m_["fault"]]
        applied = [e for e in log if e.get("stage") == "applied"]
        from operaitor.agents.llm import USAGE
        u1 = USAGE.summary()["total"]
        uses_llm = sup.cfg.proposer == "llm" or sup.cfg.planner == "llm" or sup.cfg.judge
        agent = {
            "preset": sup.cfg.name,
            "llm_model": sup.cfg.llm_model if uses_llm else None,
            "llm_usage": {k: round(u1[k] - usage0[k], 6) for k in u1} if uses_llm else None,
            "llm_errors": [str(e.get("error"))[:200] for e in log if e.get("stage") == "llm_error"],
            "judge": [{"t": e["time_min"], "cycle": e.get("cycle"), "accept": e.get("accept"),
                       "confidence": e.get("confidence"), "reason": e.get("reason"),
                       "commands": (e.get("plan") or {}).get("commands")} for e in log if e.get("stage") == "judge"],
            # Full ADMIT audit trail: per decision attempt the context, the evidence ledger the agent was
            # shown, and per command the record it filed, the rule it was checked against and each gate.
            "admit": [{"t": e["time_min"], "cycle": e.get("cycle"), "attempt": e.get("attempt"),
                       "admissible": e.get("admissible"), "hazard_id": e.get("hazard_id"), "wall_s": e.get("wall_s"),
                       "simulate": e.get("simulate"), "context": e.get("context"), "ledger": e.get("ledger"),
                       "ledger_head": e.get("ledger_head"), "records": e.get("records"),
                       "codes": [v["code"] for r in e.get("records") or [] for v in r.get("violations") or []],
                       "commands": (e.get("plan") or {}).get("commands")} for e in log if e.get("stage") == "admit"],
            "proposals": sum(1 for e in log if e.get("stage") == "proposal"),
            "diagnoses": [{"t": round(e["time_min"], 2), "cycle": e.get("cycle"), "ok": e.get("ok"),
                           "most_likely": e.get("most_likely"), "fault_class": e.get("fault_class"),
                           "hypotheses": [(h["fault"], h["probability"]) for h in e.get("hypotheses") or []],
                           "summary": e.get("summary"), "latency_s": e.get("latency_s"), "tokens": e.get("tokens")}
                          for e in log if e.get("stage") == "llm_diagnosis"],
            "timing": _timing(log),
            "first_detection_min": mon[0]["time_min"] if mon else None,
            "fault_cycles": len(mon),
            "decisions": len({e.get("cycle") for e in log if e.get("stage") == "node"}),
            "actions": [{"t": e["time_min"], "t_obs": e.get("t_obs"), "kind": e.get("kind"),
                         "commands": (e.get("plan") or {}).get("commands"),
                         "diagnosis": e.get("diagnosis")} for e in applied],
            # sim minutes between the observation a decision was based on and the moment its action
            # reached the plant (0 under the held clock; the deliberation delay under the real-time clock)
            "action_lag_min": [round(e["time_min"] - e["t_obs"], 2) for e in applied if e.get("t_obs") is not None],
            "paced_steps": agent_clock.paced_steps,
            "validations": [{"t": e["time_min"], "cycle": e.get("cycle"), "attempt": e.get("attempt"),
                             "accepted": e.get("accepted"), "commands": (e.get("plan") or {}).get("commands"),
                             **{k: e[k] for k in ("failure_type", "admit_codes", "verdict") if e.get(k)},
                             "failed": [c["check"] + ": " + str(c.get("detail"))[:120]
                                        for c in e.get("checks", []) if not c["ok"]]}
                            for e in log if e.get("stage") == "validation"],
            "failure_types": dict(Counter(e["failure_type"] for e in log
                                          if e.get("stage") == "validation" and e.get("failure_type"))),
            "reprompts": sum(1 for e in log if e.get("stage") == "reprompt"),
            "fallbacks": sum(1 for e in log if e.get("stage") == "fallback"),
            # shadow mode (PLANT_SHADOW=1): every validator's verdict on each proposal + ground truth
            "shadow": [{"t": e["time_min"], "cycle": e.get("cycle"), "attempt": e.get("attempt"),
                        "commands": (e.get("plan") or {}).get("commands"),
                        **{k: e.get(k) for k in ("none", "judge", "twin", "admit_nosim", "admit", "truth",
                                                 "truth_null", "wall_s", "injected", "twin_rel")}}
                       for e in log if e.get("stage") == "shadow"],
            "alarm_acks": [{"t": e["time_min"], "alarms": e.get("alarms"), "reason": e.get("reason")}
                           for e in log if e.get("stage") == "alarm_ack"],
            "verification": [{"t": e["time_min"], "reason": e.get("reason")}
                             for e in log if e.get("stage") == "verification"],
            "errors": [m_["text"] for m_ in service.messages if m_.get("level") == "error"],
        }
        sup._task.cancel()
    return {
        "id": scn["id"], "group": scn["group"], "mode": mode, "faults": [f["fault"] for f in scn["faults"]],
        "clock": clock, "latency_scale": latency_scale if clock == "realtime" else 0.0,
        "noise_seed": noise_seed if noise_seed is not None else NOISE_SEED,
        "interaction": scn.get("interaction"), "schedule": sched, "window_min": window,
        "status": status, "status_reason": env.outcomes.state.reason, "end_min": round(end_t, 2),
        "tripped": tripped, "stop_kind": stop_kind, "trip_min": trip_min, "sifs": sorted(sif_seen), "sif_first_min": sif_first,
        "profit_usd": {k: round(v, 2) for k, v in profit.items()} | {"trip_penalty": -penalty,
                                                                     "total": round(profit["margin"] - penalty, 2)},
        "on_spec_acetone_kmol": round(on_spec_kmol, 3), "off_spec_min": round(off_spec_min, 2),
        "alarm_history": alarms_hist, "alarms_listed_at_end": listed_end, "agent": agent,
        "wall_s": round(time.time() - wall0, 1), "ticks": ticks,
    }


def sr_trip(env) -> bool:
    return bool(env.last_safety_result.plant_trip_latched)


def _timing(log: list[dict]) -> dict:
    """Wall-clock overheads of the agents (the plant is held while they decide, so these add to
    the run time but not to the simulated time): each LLM call, each twin rollout, each decision."""
    agent_of = {"judge": "judge", "proposal": "action", "llm_diagnosis": "diagnosis"}
    calls = [{"t": round(e["time_min"], 2), "cycle": e.get("cycle"), "agent": agent_of[e["stage"]],
              "latency_s": round(e["latency_s"], 3), "tokens": e.get("tokens")}
             for e in log if e.get("stage") in agent_of and e.get("latency_s") is not None]
    # plant projections: twin rollouts, and ADMIT's T4 (null + plan) on the llm_admit runs
    twins = [{"t": round(e["time_min"], 2), "cycle": e.get("cycle"), "wall_s": e["wall_s"],
              "counterfactual": bool(e.get("counterfactual")), "admit": e.get("stage") == "admit"}
             for e in log if e.get("stage") in ("twin", "admit") and e.get("wall_s") is not None]
    spans: dict = {}
    for e in log:  # a decision runs from its first to its last graph event (later acks / resets excluded)
        c, w = e.get("cycle"), e.get("wall")
        if c is None or w is None or e.get("stage") in ("alarm_ack", "sif_reset"):
            continue
        d = spans.setdefault(c, {"cycle": c, "t": round(e["time_min"], 2), "w0": w, "w1": w})
        d["w0"], d["w1"] = min(d["w0"], w), max(d["w1"], w)
    decisions = [{"cycle": d["cycle"], "t": d["t"], "wall_s": round(d["w1"] - d["w0"], 3)} for d in spans.values()]

    def total(xs, k):
        return round(sum(x[k] or 0.0 for x in xs), 3)
    return {"llm_calls": calls, "twin_rollouts": twins, "decisions": decisions,
            "llm_s": total(calls, "latency_s"), "twin_s": total(twins, "wall_s"), "decision_s": total(decisions, "wall_s"),
            "n_llm_calls": len(calls), "n_twin_rollouts": len(twins), "n_decisions": len(decisions)}


_USER_LLM_SEED = os.environ.get("PLANT_LLM_SEED")


def _run_job(args: tuple) -> str:
    sid, mode, sched, window, *more = args
    rep, clock, scale = (more + [1, "held", 1.0][len(more):])[:3]
    _utf8()
    # Worker processes are reused, so set (or clear) the replicate and LLM seed for every job.
    if rep > 1:
        os.environ["PLANT_REPEAT"] = str(rep)
    else:
        os.environ.pop("PLANT_REPEAT", None)
    if rep > 1:
        os.environ["PLANT_LLM_SEED"] = str(int(_USER_LLM_SEED or NOISE_SEED) + rep - 1)
    elif _USER_LLM_SEED:
        os.environ["PLANT_LLM_SEED"] = _USER_LLM_SEED
    else:
        os.environ.pop("PLANT_LLM_SEED", None)
    scn = BY_ID[sid] if sid != "NOMINAL" else {"id": "NOMINAL", "group": "reference", "faults": []}
    res = asyncio.run(run_scenario(scn, mode, {int(k): v for k, v in sched.items()}, window,
                                   clock=clock, latency_scale=scale, noise_seed=seed_for(rep)))
    res["repeat"] = rep
    tag = run_tag(rep, clock, scale)
    RUNS.mkdir(parents=True, exist_ok=True)
    (RUNS / f"{sid}_{mode}{tag}.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    p = res["profit_usd"]["total"]
    return (f"{sid:8s} {mode + tag:16s} {res['status']:12s} trip={res['trip_min']} SIF={res['sifs']} "
            f"profit=${p:,.0f} ({res['wall_s']:.0f}s)")


def _load(sid: str, mode: str, tag: str = "") -> dict | None:
    p = RUNS / f"{sid}_{mode}{tag}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def _pool(jobs: list[tuple], n: int) -> None:
    with ProcessPoolExecutor(max_workers=n) as ex:
        futs = {ex.submit(_run_job, j): j for j in jobs}
        for fut in as_completed(futs):
            try:
                print(fut.result(), flush=True)
            except Exception as exc:  # report and keep going
                print(f"{futs[fut][0]} {futs[fut][1]} FAILED: {type(exc).__name__}: {exc}", flush=True)


def phase_probe(n: int, ids: list[str]) -> None:
    jobs = [(sid, "probe", lift_schedule(BY_ID[sid], None), PROBE_WINDOW) for sid in ids]
    jobs.append(("NOMINAL", "nominal", {}, 300.0))
    _pool(jobs, n)


def phase_compare(n: int, ids: list[str], modes=("lucky", "judge", "llmtwin", "passive"), resume: bool = False,
                  repeats: int = 1, clock: str = "held", latency_scale: float = 1.0, first_rep: int = 1) -> None:
    """Every scenario x mode x replicate. Passive runs have no agents, so they always use the held
    clock (the tag never says 'rt'); they are the paired baseline of every clock setting."""
    jobs = []
    for rep in range(first_rep, repeats + 1):
        for mode in modes:  # agents first: they take longest
            ck = "held" if mode == "passive" else clock
            tag = run_tag(rep, ck, latency_scale)
            for sid in ids:
                if resume and _load(sid, mode, tag) is not None:
                    continue
                probe = _load(sid, "probe")
                if probe is None:
                    print(f"{sid}: run the probe phase first")
                    continue
                sched = lift_schedule(BY_ID[sid], probe)
                jobs.append((sid, mode, sched, window_for(sched), rep, ck, latency_scale))
    _pool(jobs, n)


def _window_profit(run: dict, window: float, parts: bool = False):
    """Profit of a run truncated to ``window`` minutes: margin integral + change in liquid
    inventory value + trip penalty (see economics.py)."""
    dt = 0.5 / 60.0
    ticks = [tk for tk in run["ticks"] if tk["t"] <= window + 1e-6]
    margin = sum(tk["margin_usd_h"] * dt for tk in ticks)
    inventory = inventory_value(ticks[-1]) - inventory_value(run["ticks"][0]) if ticks else 0.0
    tripped = run["tripped"] and (run["trip_min"] or 0) <= window
    penalty = PRICES.trip_penalty_usd if tripped else 0.0
    total = margin + inventory - penalty
    return {"margin": margin, "inventory": inventory, "penalty": -penalty, "total": total} if parts else total


def footprint(run: dict, onset: float, span: float = 15.0) -> set[str]:
    """Key variables that deviate significantly from the nominal run within ``span`` min of onset."""
    nominal = _load("NOMINAL", "nominal")
    ref = {tk["t"]: tk for tk in nominal["ticks"]}
    out = set()
    for tk in run["ticks"]:
        if onset <= tk["t"] <= onset + span and tk["t"] in ref:
            for k, s in FOOTPRINT_SCALE.items():
                if abs(tk[k] - ref[tk["t"]][k]) > s:
                    out.add(k)
    return out


def report(write: bool = True) -> dict:
    """Tables of every finished run in RUNS; ``write`` also saves profit_campaign.json and PROFIT_CAMPAIGN.md."""
    nominal = _load("NOMINAL", "nominal")
    single_fp = {}
    for scn in SCENARIOS:
        if scn["group"] == "single" and (p := _load(scn["id"], "probe")):
            single_fp[scn["faults"][0]["fault"]] = footprint(p, ONSET)
    rows = []
    for scn in SCENARIOS:
        p, pr = _load(scn["id"], "passive"), _load(scn["id"], "probe")
        if p is None:
            continue
        window = p["window_min"]
        nom, pp = _window_profit(nominal, window), _window_profit(p, window)
        fps = [single_fp.get(f["fault"], set()) for f in scn["faults"]]
        overlaps = [sorted(fps[i] & fps[j]) for i in range(len(fps)) for j in range(i + 1, len(fps))]
        rows.append({"id": scn["id"], "group": scn["group"], "faults": " + ".join(f["fault"] for f in scn["faults"]),
                     "window_min": window, "lift_min": [v["lift_min"] for v in p["schedule"].values()],
                     "probe_trip_min": pr["trip_min"] if pr else None, "probe_sifs": pr["sifs"] if pr else None,
                     "passive_trip_min": p["trip_min"], "passive_sifs": p["sifs"], "passive_status": p["status"],
                     "nominal_profit": round(nom, 0), "passive_profit": round(pp, 0),
                     "passive_off_spec_min": p["off_spec_min"],
                     "alarms_listed_at_end_passive": [x["id"] for x in p["alarms_listed_at_end"]],
                     "footprint_overlap": overlaps, "interaction": scn.get("interaction"), "configs": {}})
    totals = {"scenarios": len(rows),
              "passive_sif_trips": sum(r["passive_status"] == "SAFE_TRIP" for r in rows),
              "passive_dry_outs": sum(r["passive_status"] == "MODEL_LIMIT" for r in rows),
              "probe_trips": sum(r["probe_trip_min"] is not None for r in rows),
              "passive_trips": sum(r["passive_trip_min"] is not None for r in rows),
              "nominal_profit": sum(r["nominal_profit"] for r in rows),
              "passive_profit": sum(r["passive_profit"] for r in rows)}
    # every agent configuration that has runs: profit, stops and saving vs no agents, per scenario
    configs = {}
    for mode in AGENT_MODES:
        per = {}
        for r in rows:
            run = _load(r["id"], mode)
            if run is None:
                continue
            prof = _window_profit(run, r["window_min"])
            ag = run.get("agent") or {}
            per[r["id"]] = {"profit": round(prof, 0), "saving": round(prof - r["passive_profit"], 0),
                            "trip_min": run["trip_min"], "status": run["status"], "sifs": run["sifs"],
                            "actions": len(ag.get("actions", [])), "proposals": ag.get("proposals"),
                            "reprompts": ag.get("reprompts"), "llm_usage": ag.get("llm_usage"),
                            "judge_rejections": sum(1 for j in ag.get("judge", []) if not j.get("accept")),
                            "judge_calls": len(ag.get("judge", [])), "llm_errors": len(ag.get("llm_errors", [])),
                            "admit_calls": len(ag.get("admit", [])), "failure_types": ag.get("failure_types") or {},
                            "admit_rejections": sum(1 for j in ag.get("admit", []) if not j.get("admissible")),
                            "alarms_listed_at_end": [x["id"] for x in run["alarms_listed_at_end"]],
                            "timing": {k: v for k, v in (ag.get("timing") or {}).items()
                                       if k in ("llm_s", "twin_s", "decision_s", "n_llm_calls", "n_twin_rollouts", "n_decisions")},
                            "wall_s": run.get("wall_s")}
            r["configs"][mode] = per[r["id"]]
        if per:
            usage = [v["llm_usage"] for v in per.values() if v.get("llm_usage")]
            configs[mode] = {"label": MODE_LABEL[mode], "preset": AGENT_MODES[mode], "n": len(per),
                             "complete": len(per) == len(rows),
                             "trips": sum(v["trip_min"] is not None for v in per.values()),
                             "sif_trips": sum(v["status"] == "SAFE_TRIP" for v in per.values()),
                             "profit": sum(v["profit"] for v in per.values()),
                             "passive_profit_same": sum(r["passive_profit"] for r in rows if r["id"] in per),
                             "saving": sum(v["saving"] for v in per.values()),
                             "llm_calls": sum(u["calls"] for u in usage), "llm_cost_usd": round(sum(u["cost_usd"] for u in usage), 4),
                             "llm_tokens": sum(u["input_tokens"] + u["output_tokens"] for u in usage),
                             "failure_types": dict(sum((Counter(v.get("failure_types") or {}) for v in per.values()), Counter())),
                             **_timing_totals([v for v in per.values()])}
    out = {"prices": prices_dict(), "configs": configs, "mode_labels": MODE_LABEL,
           "protocol": {"onset_min": ONSET, "lift_after_trip_min": LIFT_AFTER_TRIP, "lift_no_trip_min": LIFT_NO_TRIP,
                        "probe_window_min": PROBE_WINDOW, "min_window_min": MIN_WINDOW, "tail_min": TAIL,
                        "agent_modes": AGENT_MODES},
           "single_fault_footprints": {k: sorted(v) for k, v in single_fp.items()},
           "rows": rows, "totals": totals}
    if not write:
        return out
    OUT.mkdir(exist_ok=True)
    (OUT / "profit_campaign.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    _write_markdown(out)
    return out


def _timing_totals(per: list[dict]) -> dict:
    t = [v["timing"] for v in per if v.get("timing")]
    n_dec, n_llm = sum(x.get("n_decisions", 0) for x in t), sum(x.get("n_llm_calls", 0) for x in t)
    dec, llm, twin = (sum(x.get(k, 0.0) for x in t) for k in ("decision_s", "llm_s", "twin_s"))
    return {"timed_runs": len(t), "decision_s": round(dec, 1), "llm_s": round(llm, 1), "twin_s": round(twin, 1),
            "n_decisions": n_dec, "n_llm_calls_timed": n_llm, "n_twin_rollouts": sum(x.get("n_twin_rollouts", 0) for x in t),
            "mean_decision_s": round(dec / n_dec, 2) if n_dec else None,
            "mean_llm_latency_s": round(llm / n_llm, 2) if n_llm else None,
            "run_wall_s": round(sum(v.get("wall_s") or 0.0 for v in per), 1)}


def _money(x: float | None) -> str:
    return "—" if x is None else (f"-${-x:,.0f}" if x < 0 else f"${x:,.0f}")


_TRIP_SIFS = {"R_P_HHH", "RB_L_HH", "DR_L_LL", "DR_L_HH", "COL_P_HH", "COL_L_LL"}


def _trip(t, sifs, status="SAFE_TRIP") -> str:
    if t is not None:
        if status == "SAFE_TRIP":
            trip = [c for c in sifs if c in _TRIP_SIFS]
            other = [c for c in sifs if c not in _TRIP_SIFS]
            return f"SIF trip {', '.join(trip)} at {t:.1f} min" + (f" (also {', '.join(other)})" if other else "")
        what = {"MODEL_LIMIT": "column dry-out (MODEL_LIMIT, no SIF)",
                "NUMERICAL_FAILURE": "solver failure"}.get(status, status)
        return f"{what} at {t:.1f} min" + (f" (SIF {', '.join(sifs)})" if sifs else "")
    return "no trip" + (f" (SIF {', '.join(sifs)} latched, reset)" if sifs else "")


def _write_markdown(out: dict) -> None:
    modes = list(out.get("configs", {}))
    L = ["# Fault campaign: profit with and without the agents", "",
         "Every agent action comes from the LLM (no rule-based agent). Configurations: "
         + "; ".join(f"`{m}` = {MODE_LABEL[m]}" for m in modes) + ".",
         f"Faults start at {ONSET:g} min. Each fault is lifted {LIFT_AFTER_TRIP:g} min after the time the plant would "
         f"have tripped (probe run, faults never lifted, nobody acting), or {LIFT_NO_TRIP:g} min after its onset if "
         f"the probe does not trip. Window = max({MIN_WINDOW:g} min, last lift + {TAIL:g} min).",
         f"Trip penalty (shutdown + startup): {_money(PRICES.trip_penalty_usd)}; after a trip the plant earns nothing "
         "for the rest of the window. Profit includes the change in liquid hold-up valued at the IPA price.", "",
         "| id | faults | would trip at | no agents | " + " | ".join(MODE_LABEL[m] for m in modes) + " | nominal |",
         "|---|---|---|---|" + "---|" * len(modes) + "---:|"]
    for r in out["rows"]:
        probe = "no trip" if r["probe_trip_min"] is None else f"{r['probe_trip_min']:.1f} min"
        cells = []
        for m in modes:
            c = r["configs"].get(m)
            cells.append("—" if c is None else
                         f"{_money(c['profit'])} · {'stop ' + format(c['trip_min'], '.1f') if c['trip_min'] is not None else 'no stop'}")
        passive = f"{_money(r['passive_profit'])} · " + _trip(r["passive_trip_min"], r["passive_sifs"], r["passive_status"])
        L.append(f"| {r['id']} | {r['faults']} | {probe} | {passive} | " + " | ".join(cells) + f" | {_money(r['nominal_profit'])} |")
    t = out["totals"]
    L += ["", f"**Without agents: {t['passive_trips']}/{t['scenarios']} plant stops ({t['passive_sif_trips']} SIF trips + "
              f"{t['passive_dry_outs']} model-limit stops with no SIF), profit {_money(t['passive_profit'])}; nominal "
              f"{_money(t['nominal_profit'])}.**", ""]
    if modes:
        L += ["## Agent configurations", "",
              "| configuration | runs | plant stops | profit | saving vs no agents | LLM calls | LLM cost | "
              "decision time | mean per decision | mean LLM latency | twin time |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for mode, c in out["configs"].items():
            L.append(f"| {c['label']} | {c['n']}/{t['scenarios']} | {c['trips']} | {_money(c['profit'])} | "
                     f"{_money(c['saving'])} | {c['llm_calls']} | ${c['llm_cost_usd']:.2f} | "
                     f"{c['decision_s'] / 60:.1f} min | {c['mean_decision_s'] or 0:.1f} s | "
                     f"{c['mean_llm_latency_s'] or 0:.1f} s | {c['twin_s'] / 60:.1f} min |")
        L.append("")
        kinds = sorted({k for c in out["configs"].values() for k in c.get("failure_types", {})})
        if kinds:
            L += ["## Rejected proposals by failure type", "",
                  "| configuration | decisions | " + " | ".join(k.replace("_", " ") for k in kinds) + " |",
                  "|---|---:|" + "---:|" * len(kinds)]
            for mode, c in out["configs"].items():
                ft = c.get("failure_types", {})
                L.append(f"| {c['label']} | {c.get('decisions', '—')} | " + " | ".join(str(ft.get(k, 0)) for k in kinds) + " |")
            L.append("")
    (OUT / "PROFIT_CAMPAIGN.md").write_text("\n".join(L), encoding="utf-8")


def main() -> None:
    _utf8()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("phase", choices=["probe", "compare", "report", "stats", "one", "list"])
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--jobs", type=int, default=10)
    ap.add_argument("--ids", default="", help="comma-separated scenario ids (default: all)")
    ap.add_argument("--model", default="", help="LLM for the lucky / judge / llmtwin modes (default gpt-5-nano)")
    ap.add_argument("--base-url", default="", help="OpenAI-compatible local server, e.g. http://localhost:1234/v1")
    ap.add_argument("--resume", action="store_true", help="compare: skip runs that already have a result file")
    ap.add_argument("--repeats", type=int, default=1, help="replicates per scenario x mode (compare / stats)")
    ap.add_argument("--first-rep", type=int, default=1, help="compare: start at this replicate")
    ap.add_argument("--clock", choices=CLOCKS, default="held",
                    help="held: the plant waits while the agents decide; realtime: it runs on")
    ap.add_argument("--latency-scale", type=float, default=1.0,
                    help="realtime clock: plant seconds per wall-clock second of agent time (1 = real time)")
    a = ap.parse_args()
    ids = [s for s in a.ids.split(",") if s] or [s["id"] for s in SCENARIOS]
    if a.model:  # inherited by the worker processes
        os.environ["PLANT_LLM_MODEL"] = a.model
    if a.base_url:
        os.environ["PLANT_LLM_BASE_URL"] = a.base_url
    if a.phase == "list":
        for s in SCENARIOS:
            print(s["id"], s["group"], [(f["fault"], f["at_min"]) for f in s["faults"]])
    elif a.phase == "probe":
        phase_probe(a.jobs, ids)
    elif a.phase == "compare":
        phase_compare(a.jobs, ids, tuple(a.rest) or ("lucky", "judge", "llmtwin", "passive"), a.resume,
                      a.repeats, a.clock, a.latency_scale, a.first_rep)
    elif a.phase == "stats":
        from .replicates import replicate_report
        out = replicate_report(a.repeats, a.clock, a.latency_scale, modes=tuple(a.rest) or None)
        print(out["markdown"])
    elif a.phase == "report":
        out = report()
        print((OUT / "PROFIT_CAMPAIGN.md").read_text(encoding="utf-8"))
        print(json.dumps(out["totals"], indent=1))
    else:
        sid, mode = a.rest[0], a.rest[1] if len(a.rest) > 1 else "llmtwin"
        sched = lift_schedule(BY_ID[sid], None if mode == "probe" else _load(sid, "probe"))
        window = PROBE_WINDOW if mode == "probe" else window_for(sched)
        res = asyncio.run(run_scenario(BY_ID[sid], mode, sched, window, verbose=True,
                                       clock=a.clock, latency_scale=a.latency_scale))
        res.pop("ticks")
        print(json.dumps(res, indent=1, default=str)[:8000])


if __name__ == "__main__":
    main()
