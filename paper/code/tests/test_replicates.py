"""Benchmark repeats (noise / LLM seeds, file tags, replicate statistics) and the real-time agent clock."""
import asyncio
import json
import time

import pytest

from operaitor.benchmark import profit_campaign as pc
from operaitor.benchmark import replicates as rp


def test_run_tags_keep_the_original_files_as_replicate_one():
    assert pc.run_tag() == "" and pc.seed_for(1) == pc.NOISE_SEED
    assert pc.run_tag(3) == "_r3" and pc.seed_for(3) == pc.NOISE_SEED + 2
    assert pc.run_tag(1, "realtime") == "_rt" and pc.run_tag(2, "realtime", 5.0) == "_rt5x_r2"
    assert pc.run_tag(1, "held", 5.0) == ""                       # the scale only matters in real time


class _Task:
    def done(self):
        return False


class _Sup:
    """Stands in for AsyncSupervisor: busy for ``busy_s`` of wall time on the first observation."""

    def __init__(self):
        self.last_cycle_t, self._task = None, _Task()


async def _drive(clock_name: str, scale: float, busy_s: float = 0.6):
    sup = _Sup()
    clock = pc.AgentClock(sup, clock_name, scale, step_min=0.5)
    t, plant_t_when_done = 0.0, None

    async def agent():
        nonlocal plant_t_when_done
        await asyncio.sleep(busy_s)
        plant_t_when_done = t
        sup.last_cycle_t = t        # then it catches up with the newest observation at once

    task = asyncio.create_task(agent())
    t0 = time.time()
    for _ in range(20):
        await clock.wait(t)
        if sup.last_cycle_t is not None and sup.last_cycle_t >= t:
            break
        t += 0.5
    await task
    return clock, plant_t_when_done, time.time() - t0


def test_held_clock_freezes_the_plant_while_the_agents_decide():
    clock, plant_t, wall = asyncio.run(_drive("held", 1.0))
    assert plant_t == 0.0 and clock.paced_steps == 0 and wall >= 0.55


def test_realtime_clock_lets_the_plant_run_on_while_the_agents_decide():
    # 100 plant-seconds per wall-second: 0.6 s of thinking = 1 plant minute = 2 steps of 0.5 min
    clock, plant_t, _ = asyncio.run(_drive("realtime", 100.0))
    assert 0.5 <= plant_t <= 1.5 and 1 <= clock.paced_steps <= 3
    assert clock.busy_since is None                                # reset once the agents caught up
    # a 5x slower agent (scale 500) lets the plant run five times as far
    clock5, plant_t5, _ = asyncio.run(_drive("realtime", 500.0))
    assert plant_t5 >= 4.0


def test_clock_name_is_checked():
    with pytest.raises(ValueError):
        pc.AgentClock(_Sup(), "frozen")


def test_noise_seed_changes_the_sensor_noise_and_none_is_the_original():
    from operaitor.server.plant_service import PlantService

    async def first_obs(seed):
        s = PlantService()
        await s.load({"scenario": "nominal", "horizon_min": 5.0, "noise_seed": seed})
        await s.step(1.0)
        return s.snapshot()["measurements"]

    default, same, other = (asyncio.run(first_obs(x)) for x in (None, pc.NOISE_SEED, pc.NOISE_SEED + 1))
    assert default == same and default != other


def test_llm_cache_keeps_replicates_apart(tmp_path, monkeypatch):
    from operaitor.agents import llm as L

    class FakeLLM:
        model, calls = "fake", 0

        async def ainvoke(self, messages):
            from langchain_core.messages import AIMessage
            FakeLLM.calls += 1
            return AIMessage(content=f"reply {FakeLLM.calls}")

    monkeypatch.setenv("PLANT_LLM_CACHE", str(tmp_path))
    msgs = [("user", "same prompt")]
    monkeypatch.delenv("PLANT_REPEAT", raising=False)
    a = asyncio.run(L.ainvoke(FakeLLM(), msgs)).content
    assert asyncio.run(L.ainvoke(FakeLLM(), msgs)).content == a          # replayed
    monkeypatch.setenv("PLANT_REPEAT", "2")
    b = asyncio.run(L.ainvoke(FakeLLM(), msgs)).content
    assert b != a and FakeLLM.calls == 2                                  # replicate 2 asks the model again


def test_cluster_bootstrap_weights_scenarios_equally():
    est, lo, hi = rp.cluster_bootstrap({"A": [0.0, 0.0, 0.0, 0.0], "B": [1.0]})
    assert est == 0.5 and lo == 0.0 and hi == 1.0
    assert rp.cluster_bootstrap({"A": [2.0, 4.0]}) == (3.0, 3.0, 3.0)
    assert rp.cluster_bootstrap({}) is None


def test_runs_needed_grows_as_the_effect_shrinks():
    assert rp.runs_needed(0.5, 0.2) < rp.runs_needed(0.3, 0.2)


def _fake_run(sid, mode, profit_per_tick, tripped, lag=None):
    ticks = [{"t": 0.5 * (i + 1), "margin_usd_h": profit_per_tick, "cstr_holdup_kmol": 50.0,
              "reboiler_holdup_kmol": 34.5, "drum_holdup_kmol": 30.2} for i in range(240)]
    return {"id": sid, "mode": mode, "window_min": 120.0, "ticks": ticks, "tripped": tripped,
            "trip_min": 60.0 if tripped else None,
            "agent": None if mode == "passive" else {"action_lag_min": lag or [0.0], "actions": [{}],
                                                     "llm_usage": {"calls": 4, "cost_usd": 0.01}}}


def test_replicate_report_pairs_runs_and_writes_tables(tmp_path, monkeypatch):
    monkeypatch.setattr(pc, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(pc, "OUT", tmp_path)
    (tmp_path / "runs").mkdir()
    for sid in ("S01", "S02", "S03"):
        for rep in (1, 2, 3):
            for mode, margin, trip, tag in (("passive", 1000.0, True, pc.run_tag(rep)),
                                            ("lucky", 1100.0, rep == 1, pc.run_tag(rep, "realtime")),
                                            ("admit", 1200.0, False, pc.run_tag(rep, "realtime"))):
                (tmp_path / "runs" / f"{sid}_{mode}{tag}.json").write_text(
                    json.dumps(_fake_run(sid, mode, margin, trip, [0.5, 1.0])), encoding="utf-8")
    out = rp.replicate_report(3, "realtime", 1.0, modes=("lucky", "admit"))
    lucky, admit = out["modes"]["lucky"], out["modes"]["admit"]
    assert lucky["runs"] == 9 and lucky["replicates_min"] == 3
    assert lucky["trip_rate"][0] == pytest.approx(1 / 3) and admit["trip_rate"] == (0.0, 0.0, 0.0)
    assert lucky["outcome_consistency"] == 0.0 and admit["outcome_consistency"] == 1.0
    assert admit["action_lag_min"]["median"] == 0.75
    diff = out["pairs"]["lucky - admit"]
    assert diff["n_pairs"] == 9 and diff["profit_diff_usd"][0] < 0
    assert (tmp_path / "REPLICATES_rt.md").exists() and "S02" in out["markdown"]
