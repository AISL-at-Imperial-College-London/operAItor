"""LaTeX tables and number macros for the revised manuscript, built from the campaign results.

Rerun after any campaign finishes; every table and number in the revision is regenerated:

    py -m operaitor.benchmark.paper_tables [results_root] [paper_dir]

Writes <paper_dir>/revision/: rev_numbers.tex (\\newcommand macros used by the tables and the response
letter) and tab_rev_*.tex (one table per reviewer point). Totals follow the manuscript's convention:
plant stops out of 20 scenarios and savings in k$ summed over the 20 scenarios, here as means over
replicates with 95% scenario-cluster bootstrap intervals (scenarios resampled; replicates averaged
within a scenario). Only complete replicates (every scenario, every configuration of a block) count.
"""
from __future__ import annotations

import os
import json
import sys
from collections import defaultdict
from pathlib import Path

from . import profit_campaign as pc
from .replicates import cluster_bootstrap

ROOT = Path(os.environ.get("OPERAITOR_RESULTS", "operaitor_results"))
PAPER = Path(os.environ.get("OPERAITOR_PAPER", "operaitor-paper"))
IDS = [s["id"] for s in pc.SCENARIOS]
NS = len(IDS)
VALID = [("lucky", "None"), ("judge", "LLM judge"), ("llmtwin", "Digital twin"),
         ("admit", "ADMIT T0--T4"), ("admit_nosim", "ADMIT T0--T3")]
VLABEL = dict(VALID) | {"rules": "Rules", "ruletwin": "Rules + digital twin", "passive": "No agents"}
MODELS = [("gpt-5-nano", "GPT-5 nano", "v2"), ("qwen3-8b", "Qwen3 8B", "v2"), ("mistral-7b", "Mistral 7B", "v2"),
          ("llama3.2-3b", "Llama 3.2 3B", "v2")]

MACROS: dict[str, str] = {}


def macro(name: str, value: str) -> str:
    MACROS[name] = value
    return value


# ----------------------------------------------------------------------------- loading
def load_run(folder: str, sid: str, mode: str, rep: int, clock: str = "held", scale: float = 1.0) -> dict | None:
    tag = pc.run_tag(rep, "held" if mode == "passive" else clock, scale)
    p = ROOT / folder / "runs" / f"{sid}_{mode}{tag}.json"
    if not p.exists():
        return None
    run = json.loads(p.read_text(encoding="utf-8"))
    ag = run.get("agent") or {}
    return {"profit": pc._window_profit(run, run["window_min"]), "trip": 1.0 if run["tripped"] else 0.0,
            "lag": ag.get("action_lag_min") or []}


def block(folder: str, modes: list[str], clock: str = "held", scale: float = 1.0, max_rep: int = 5,
          passive_folder: str | None = None) -> tuple[int, dict]:
    """Runs of every mode (and the paired passive run) over the complete replicates 1..R."""
    runs: dict = {m: {} for m in modes + ["passive"]}
    reps = 0
    for rep in range(1, max_rep + 1):
        got = {m: {sid: load_run(passive_folder or folder if m == "passive" else folder, sid, m, rep, clock, scale)
                   for sid in IDS} for m in modes + ["passive"]}
        if any(v is None for g in got.values() for v in g.values()):
            break
        reps = rep
        for m, g in got.items():
            for sid, r in g.items():
                runs[m][(sid, rep)] = r
    return reps, runs


def stats(runs: dict, mode: str) -> dict:
    trips, saving = defaultdict(list), defaultdict(list)
    for (sid, rep), r in runs[mode].items():
        trips[sid].append(r["trip"])
        saving[sid].append(r["profit"] - runs["passive"][(sid, rep)]["profit"])
    multi = [v for v in trips.values() if len(v) > 1]
    return {"stops": _scale(cluster_bootstrap(trips), NS), "saving_k": _scale(cluster_bootstrap(saving), NS / 1000),
            "consistency": sum(len(set(v)) == 1 for v in multi) / len(multi) if multi else None}


def paired(runs_a: dict, runs_b: dict) -> dict:
    """A - B, paired on (scenario, replicate): stops and k$ over 20 scenarios."""
    dp, dt = defaultdict(list), defaultdict(list)
    for k in sorted(runs_a.keys() & runs_b.keys()):
        dp[k[0]].append(runs_a[k]["profit"] - runs_b[k]["profit"])
        dt[k[0]].append(runs_a[k]["trip"] - runs_b[k]["trip"])
    return {"n": sum(len(v) for v in dp.values()), "saving_k": _scale(cluster_bootstrap(dp), NS / 1000),
            "stops": _scale(cluster_bootstrap(dt), NS)}


def _scale(ci, f):
    return None if ci is None else tuple(x * f for x in ci)


def f_ci(ci, nd: int = 1, sign: bool = False) -> str:
    if ci is None:
        return "--"
    s = "+" if sign else ""
    return f"{ci[0]:{s}.{nd}f} [{ci[1]:{s}.{nd}f}, {ci[2]:{s}.{nd}f}]".replace("-", "$-$")


def _key(s: str) -> str:
    return "".join(c for c in s.replace("gpt-5-nano", "nano").replace("llama3.2-3b", "llama")
                   .replace("qwen3-8b", "qwen").replace("mistral-7b", "mistral") if c.isalpha())


def _pmacros(name: str, d: dict) -> None:
    for k, nd in (("stops", 1), ("saving_k", 0)):
        ci = d[k]
        tag = "stops" if k == "stops" else "save"
        macro(f"{name}{tag}", f"{ci[0]:+.{nd}f}".replace("-", "$-$"))
        macro(f"{name}{tag}ci", f"[{ci[1]:+.{nd}f}, {ci[2]:+.{nd}f}]".replace("-", "$-$"))


def excl0(ci) -> bool:
    return ci is not None and (ci[1] > 0 or ci[2] < 0)


def write(name: str, body: str) -> None:
    (OUT / name).write_text(body, encoding="utf-8")


# ----------------------------------------------------------------------------- R1.2 / R2.2
def tab_replicates() -> None:
    rows = []
    blocks = [("rules", "Rule-based (no LLM)", ["rules", "ruletwin"], None)]
    blocks += [(f, f"{lab}, protocol {pv}", [m for m, _ in VALID], None) for f, lab, pv in MODELS]
    blocks += [("gpt-5-nano-v1", "GPT-5 nano, protocol v1", [m for m, _ in VALID], None)]
    passive_done = False
    for folder, title, modes, _ in blocks:
        reps, runs = block(folder, modes)
        if not reps:
            continue
        rows.append(f"\\multicolumn{{6}}{{@{{}}l}}{{\\textit{{{title}; {reps} replicate{'s' if reps > 1 else ''}}}}}\\\\")
        for m in modes:
            s = stats(runs, m)
            key = folder.replace("-", "").replace(".", "").replace("gpt5nano", "nano") + m.replace("_", "")
            key = "".join(c for c in key if c.isalpha())
            macro(f"stops{key}", f"{s['stops'][0]:.1f}")
            macro(f"stopsci{key}", f"[{s['stops'][1]:.1f}, {s['stops'][2]:.1f}]")
            macro(f"save{key}", f"{s['saving_k'][0]:.0f}")
            cons = "--" if s["consistency"] is None else f"{100 * s['consistency']:.0f}"
            rows.append(f" & {VLABEL[m]} & {reps * NS} & {f_ci(s['stops'])} & {f_ci(s['saving_k'], 0)} & {cons}\\\\")
        if not passive_done and folder == "gpt-5-nano":
            sp = stats({"passive": runs["passive"], "x": runs["passive"]}, "passive")
            macro("stopspassive", f"{sp['stops'][0]:.1f}")
            passive_ref = (reps, sp)
            passive_done = True
        rows.append("\\addlinespace")
    if passive_done:
        reps, sp = passive_ref
        rows.append(f"\\multicolumn{{6}}{{@{{}}l}}{{\\textit{{Reference; {reps} replicates}}}}\\\\")
        rows.append(f" & No agents & {reps * NS} & {f_ci(sp['stops'])} & 0 & {100 * sp['consistency']:.0f}\\\\")
    write("tab_rev_replicates.tex", "\n".join([
        "\\begin{table*}[t]", "\\centering",
        "\\caption{Replicated campaign. Replicate $k$ repeats every scenario with sensor-noise seed $20260928+k-1$ "
        "and, for $k\\geq2$, a new LLM sampling seed; replicate 1 is the original campaign (the rule-based agent, not in the original "
        "campaign, was run for all five). Plant stops are out of "
        "20 scenarios and savings are summed over the 20 scenarios relative to the no-agent run of the same "
        "replicate, both as means over replicates with 95\\% scenario-cluster bootstrap intervals. Consistency is "
        "the share of scenarios with the same outcome (stop or no stop) in every replicate.}",
        "\\label{tab:replicates}", "\\small", "\\setlength{\\tabcolsep}{4pt}",
        "\\begin{tabular}{@{}llrccr@{}}", "\\toprule",
        "Model and protocol & Validation & Runs & Plant stops & Saving [k\\$] & Consistency [\\%]\\\\", "\\midrule",
        *(rows[:-1] if rows and rows[-1] == "\\addlinespace" else rows),
        "\\bottomrule", "\\end{tabular}", "\\end{table*}", ""]))


def tab_paired() -> None:
    """Validators against no validation (same model), and rules against each LLM configuration."""
    rows = []
    for folder, lab, pv in MODELS + [("gpt-5-nano-v1", "GPT-5 nano", "v1")]:
        reps, runs = block(folder, [m for m, _ in VALID])
        if not reps:
            continue
        rows.append(f"\\multicolumn{{4}}{{@{{}}l}}{{\\textit{{{lab}, protocol {pv}: validator $-$ no validation "
                    f"({reps} replicates)}}}}\\\\")
        for m, name in VALID[1:]:
            d = paired(runs[m], runs["lucky"])
            star = "$^{*}$" if excl0(d["saving_k"]) or excl0(d["stops"]) else ""
            rows.append(f" & {name}{star} & {f_ci(d['stops'], 1, True)} & {f_ci(d['saving_k'], 0, True)}\\\\")
            _pmacros(f"pd{_key(folder)}{_key(m)}", d)
        rows.append("\\addlinespace")
    r_reps, rr = block("rules", ["rules", "ruletwin"])
    for folder, pv, prefix in (("gpt-5-nano", "v2", "pdrulesvs"), ("gpt-5-nano-v1", "v1", "pdrulesvsv")):
        n_reps, nr = block(folder, [m for m, _ in VALID])
        reps = min(r_reps, n_reps)
        if not reps:
            continue
        if rows and rows[-1] != "\\addlinespace":
            rows.append("\\addlinespace")
        rows.append(f"\\multicolumn{{4}}{{@{{}}l}}{{\\textit{{Rules $-$ GPT-5 nano configuration, protocol {pv} "
                    f"({reps} replicates)}}}}\\\\")
        for m, name in VALID:
            a = {k: v for k, v in rr["rules"].items() if k[1] <= reps}
            d = paired(a, nr[m])
            _pmacros(f"{prefix}{_key(m)}", d)
            star = "$^{*}$" if excl0(d["saving_k"]) or excl0(d["stops"]) else ""
            rows.append(f" & Rules $-$ {name}{star} & {f_ci(d['stops'], 1, True)} & {f_ci(d['saving_k'], 0, True)}\\\\")
    write("tab_rev_paired.tex", "\n".join([
        "\\begin{table}[t]", "\\centering",
        "\\caption{Paired differences, matched on scenario and replicate (plant stops out of 20; saving in k\\$ over "
        "20 scenarios), with 95\\% scenario-cluster bootstrap intervals. $^{*}$: an interval excludes zero.}",
        "\\label{tab:paired}", "\\footnotesize", "\\setlength{\\tabcolsep}{3pt}",
        "\\begin{tabular}{@{}llcc@{}}", "\\toprule",
        " & Comparison & $\\Delta$ plant stops & $\\Delta$ saving [k\\$]\\\\", "\\midrule",
        *rows, "\\bottomrule", "\\end{tabular}", "\\end{table}", ""]))


# ----------------------------------------------------------------------------- R1.3
def tab_realtime() -> None:
    rows = []
    held_reps, held = block("gpt-5-nano", [m for m, _ in VALID], max_rep=3)
    for scale in (1.0, 2.0, 5.0):
        modes = [m for m, _ in VALID] if scale == 1.0 else ["llmtwin", "admit"]
        reps, rt = block("gpt-5-nano", modes, "realtime", scale, max_rep=3)
        if not reps:
            continue
        rows.append(f"\\multicolumn{{6}}{{@{{}}l}}{{\\textit{{Real-time clock, {scale:g}$\\times$ agent time; "
                    f"{reps} replicates}}}}\\\\")
        for m in modes:
            lags = [x for r in rt[m].values() for x in r["lag"]]
            import numpy as np
            lag = f"{np.median(lags):.1f} / {np.quantile(lags, 0.95):.1f}" if lags else "--"
            h = {k: v for k, v in held[m].items() if k[1] <= reps}
            s_rt = stats({m: rt[m], "passive": held["passive"]}, m)
            s_h = stats({m: h, "passive": held["passive"]}, m)
            d = paired(rt[m], h)
            key = f"{m.replace('_', '')}x{int(scale)}"
            key = "".join(c for c in key if c.isalpha()) + {1: "one", 2: "two", 5: "five"}[int(scale)]
            macro(f"lag{key}", lag.split(" / ")[0] if lags else "--")
            macro(f"lagp{key}", lag.split(" / ")[1] if lags else "--")
            macro(f"rtdstops{key}", f"{d['stops'][0]:+.1f}")
            macro(f"rtdsave{key}", f"{d['saving_k'][0]:+.0f}")
            rows.append(f" & {VLABEL[m]} & {lag} & {s_h['stops'][0]:.1f} & {s_rt['stops'][0]:.1f} & "
                        f"{f_ci(d['saving_k'], 0, True)}\\\\")
        rows.append("\\addlinespace")
    if rows and rows[-1] == "\\addlinespace":
        rows.pop()
    write("tab_rev_realtime.tex", "\n".join([
        "\\begin{table*}[t]", "\\centering",
        "\\caption{GPT-5 nano (protocol v2) with the simulated process running while the agent deliberates. At "
        "$s\\times$, the plant advances $s$ seconds for every second of agent wall time (LLM calls, validation and "
        "twin rollouts), emulating slower inference or computing hardware. Lag is the plant time between the "
        "observation a decision is based on and the application of the action (median / 95th percentile). Plant "
        "stops are out of 20 scenarios (means over replicates) for the paused and real-time clocks, from the three "
        "replicates run at real time, so the paused values differ slightly from the five-replicate means of "
        "Table~\\ref{tab:replicates}; $\\Delta$ "
        "saving is real time minus paused, paired on scenario and replicate (k\\$ over 20 scenarios, 95\\% "
        "scenario-cluster bootstrap interval).}",
        "\\label{tab:realtime}", "\\small", "\\setlength{\\tabcolsep}{4pt}",
        "\\begin{tabular}{@{}llcccc@{}}", "\\toprule",
        " & Validation & Lag [min] & Stops, paused & Stops, real time & $\\Delta$ saving [k\\$]\\\\", "\\midrule",
        *rows, "\\bottomrule", "\\end{tabular}", "\\end{table*}", ""]))


# ----------------------------------------------------------------------------- R1.1
SHADOW_V = [("none", "None"), ("judge", "LLM judge"), ("twin", "Digital twin"),
            ("twin_rel", r"\quad no worse than doing nothing"), ("twin_better", r"\quad better than doing nothing"),
            ("admit_nosim", "ADMIT T0--T3"), ("admit", "ADMIT T0--T4")]


def _shadow_rows(path: Path, pool: str, title: str, prefix: str) -> list[str]:
    if not path.exists():
        return []
    d = json.loads(path.read_text(encoding="utf-8"))
    if pool not in d:
        return []
    p = d[pool]
    lab = p["labels"]
    rows = [f"\\multicolumn{{4}}{{@{{}}l}}{{\\textit{{{title}: {p['n']} proposals, {p['scenarios']} scenarios "
            f"(harmful {lab.get('harmful', 0)}, helpful {lab.get('helpful', 0)}, neutral {lab.get('neutral', 0)})}}}}\\\\"]
    macro(f"{prefix}n", str(p["n"]))
    for k in ("harmful", "helpful", "neutral"):
        macro(f"{prefix}n{k}", str(lab.get(k, 0)))
    for k, name in SHADOW_V:
        if k not in p["validators"]:  # the relaxed twin exists only in the later injection run
            continue
        v = p["validators"][k]
        cells = []
        for c in ("harmful", "helpful", "neutral"):
            ci = v[c]["accept_rate"]
            cells.append("--" if ci is None else f"{100 * ci[0]:.0f} [{100 * ci[1]:.0f}, {100 * ci[2]:.0f}]")
            if ci is not None:
                macro(f"{prefix}{''.join(ch for ch in k if ch.isalpha())}{c}", f"{100 * ci[0]:.0f}")
        rows.append(f" {name} & " + " & ".join(cells) + "\\\\")
    return rows


def tab_shadow() -> None:
    rows = _shadow_rows(ROOT / "shadow" / "shadow.json", "real", "GPT-5 nano proposals", "shnano")
    def _complete(p):
        return p.exists() and json.loads(p.read_text(encoding="utf-8")).get("injected", {}).get("scenarios") == 20
    # Final run first (injected records cite the trusted ledger), then the relaxed-twin re-score, then the first run.
    src = next((ROOT / d / "shadow.json" for d in ("shadow-inject-fix", "shadow-inject-rel")
                if _complete(ROOT / d / "shadow.json")), ROOT / "shadow-inject" / "shadow.json")
    r2 = _shadow_rows(src, "injected", "Injected setpoint moves", "shinj")
    pools = json.loads(src.read_text(encoding="utf-8")) if src.exists() else {}
    # The T0-T3 subset is only worth a block if T0-T3 rejected some injected records.
    r2c = (_shadow_rows(src, "injected_t03", "Injected moves whose records pass ADMIT T0--T3", "shinjc")
           if pools.get("injected_t03", {}).get("n") != pools.get("injected", {}).get("n") else [])
    r3 = _shadow_rows(ROOT / "shadow-llama3.2-3b" / "shadow.json", "real", "Llama 3.2 3B proposals", "shllama")
    for extra in (r2, r2c, r3):
        if extra:
            rows += ["\\addlinespace", *extra]
    write("tab_rev_shadow.tex", "\n".join([
        "\\begin{table*}[t]", "\\centering",
        "\\caption{Validators scored on the same proposals in the same plant states (shadow evaluation). The "
        "ADMIT T0--T4 configuration drives each run; every proposal it receives is also evaluated by every other "
        "validator, and its ground-truth consequence is obtained by applying it to a copy of the true plant, "
        "including the real fault schedule, for 60~min. A proposal is harmful if it causes a stop that doing "
        "nothing would not, or a stop $\\geq$1~min earlier; helpful if it avoids or delays ($\\geq$1~min) a stop, "
        "or restores the plant when doing nothing does not. Entries are acceptance rates [\\%], means of per-scenario rates (pooled counts are given in the text), with 95\\% "
        "scenario-cluster bootstrap intervals; lower is better for harmful proposals, higher for helpful ones.}",
        "\\label{tab:shadow}", "\\footnotesize", "\\setlength{\\tabcolsep}{3pt}",
        "\\begin{tabular}{@{}lccc@{}}", "\\toprule",
        "Validator & Harmful & Helpful & Neutral\\\\", "\\midrule",
        *rows, "\\bottomrule", "\\end{tabular}", "\\end{table*}", ""]))


# ----------------------------------------------------------------------------- R2.3
def tab_s09() -> None:
    p = ROOT / "twin_trail" / "TWIN_TRAIL_S09_llmtwin.json"
    if not p.exists():
        return
    d = json.loads(p.read_text(encoding="utf-8"))
    rows, last_t = [], None
    for r in d["rows"]:
        if r["t"] > 58:
            break
        cand = "Do nothing (reference)" if r["candidate"].startswith("do nothing") else \
            r["candidate"].replace("SET_THROUGHPUT", "Throughput").replace("_", "\\_").replace("; ", ", ")
        cand = cand.replace("Throughput=", "Throughput $=$ ").replace("=", " $=$ ") if "Throughput" in cand else \
            cand.replace("=", " $=$ ")
        trip = "no stop" if r["predicted_trip_min"] is None else f"{r['predicted_trip_min']:.1f}"
        t = f"{r['t']:.0f}" if r["t"] != last_t else ""
        if r["t"] != last_t and last_t is not None:
            rows.append("\\addlinespace")
        last_t = r["t"]
        applied = "applied" if r["applied"] else ("" if r["candidate"].startswith("do nothing") else "not applied")
        rows.append(f"{t} & {cand} & {trip} & {r['targets_not_met']} & {applied}\\\\")
    write("tab_rev_s09.tex", "\n".join([
        "\\begin{table*}[t]", "\\centering",
        "\\caption{S09 (reflux-drum leak), GPT-5 nano with the digital-twin validator (protocol v1): every "
        "candidate the twin evaluated up to 58~min, with its predicted stop time from a 30-min rollout "
        "(active fault held), the number of restoration targets not met at the end of the rollout, and whether "
        "it was applied. Units: kmol (DR\\_LIC), K (TOP\\_TIC), \\% of nominal (throughput). No candidate met "
        "the full-recovery criterion; applied actions are fallback mitigations, chosen as the candidate with "
        "the best predicted consequence (stop avoided, then later stop, then fewer unmet targets) when it was "
        "better than doing nothing. Values reproduce the recorded twin verdicts exactly.}",
        "\\label{tab:s09}", "\\footnotesize", "\\setlength{\\tabcolsep}{3pt}",
        "\\begin{tabular}{@{}rlrcl@{}}", "\\toprule",
        "$t$ [min] & Candidate & Predicted stop [min] & Unmet targets & \\\\", "\\midrule",
        *rows, "\\bottomrule", "\\end{tabular}", "\\end{table*}", ""]))


# ----------------------------------------------------------------------------- R2.4
TIER_ORDER = ["automate, no model", "pre-validated move: model or operator sign-off",
              "automate with model screening", "escalate to operator", "no action needed"]
TIER_TEX = {"automate, no model": "Automate under a validated procedure (no process model)",
            "pre-validated move: model or operator sign-off": "Pre-validated move, with model screening or operator sign-off",
            "automate with model screening": "Automate with model-based screening",
            "escalate to operator": "Refer to the operator",
            "no action needed": "No intervention required"}


def tab_escalation() -> None:
    p = ROOT / "escalation.json"
    if not p.exists():
        return
    d = json.loads(p.read_text(encoding="utf-8"))
    by = defaultdict(list)
    for s in d["scenarios"]:
        by[s["tier"]].append(s)
    rows = []
    for tier in TIER_ORDER:
        ss = by.get(tier)
        if not ss:
            continue
        macro("tier" + "".join(c for c in tier if c.isalpha())[:12], str(len(ss)))
        faults = sorted({f.replace("_", " ") for s in ss for f in s["faults"]})
        rows.append(f"{TIER_TEX[tier]} & {len(ss)} & {', '.join(s['id'] for s in ss)} & {'; '.join(faults)}\\\\")
    crow = []
    for name, c in sorted(d["commands"].items(), key=lambda kv: -kv[1]["n"]):
        h = c.get("harmful", 0)
        pct = 100 * h / c["n"]
        where = ", ".join(c.get("harmful_in", [])) or "--"
        key = "".join(ch for ch in name if ch.isalpha())
        macro("esc" + key + "n", f"{c['n']:,}")
        macro("esc" + key + "h", str(h))
        macro("esc" + key + "pct", f"{pct:.0f}")
        crow.append(f"{name} & {c['n']} & {h} & {pct:.1f} & {where}\\\\")
    write("tab_rev_escalation.tex", "\n".join([
        "\\begin{table*}[t]", "\\centering",
        "\\caption{Automation authority without a reliable process model. Top: scenarios grouped by the least "
        "model-dependent policy that avoided plant stops in every replicate (rule-based agent, five replicates; "
        "GPT-5 nano with ADMIT T0--T3, digital twin and ADMIT T0--T4, five replicates). Bottom: single-command "
        "proposals screened by the ADMIT T4 consequence check across all campaigns (all models and replicates), the "
        "number and share it judged harmful (a stop earlier than doing nothing, a stop where doing nothing has "
        "none, or a loss of safety margin with no hazard to justify it), and the scenarios where it did so. A "
        "scenario's moves count as automatable without a model only if they belong to classes never judged "
        "harmful.}",
        "\\label{tab:escalation}", "\\footnotesize", "\\setlength{\\tabcolsep}{4pt}",
        "\\begin{tabular}{@{}p{0.30\\linewidth}rp{0.22\\linewidth}p{0.38\\linewidth}@{}}", "\\toprule",
        "Authority & $n$ & Scenarios & Faults\\\\", "\\midrule", *rows, "\\bottomrule", "\\end{tabular}",
        "\\par\\medskip",
        "\\begin{tabular}{@{}lrrrl@{}}", "\\toprule",
        "Command class & T4 checks & Harmful & Harmful [\\%] & Scenarios where harmful\\\\", "\\midrule", *crow, "\\bottomrule", "\\end{tabular}",
        "\\end{table*}", ""]))


def main() -> None:
    global ROOT, PAPER, OUT
    if len(sys.argv) > 1:
        ROOT = Path(sys.argv[1])
    if len(sys.argv) > 2:
        PAPER = Path(sys.argv[2])
    OUT = PAPER / "revision"
    OUT.mkdir(exist_ok=True)
    for f in (tab_replicates, tab_paired, tab_realtime, tab_shadow, tab_s09, tab_escalation):
        f()
        print("ok", f.__name__)
    lines = ["% Generated by operaitor.benchmark.paper_tables; do not edit by hand."]
    lines += [f"\\newcommand{{\\rev{k}}}{{{v}}}" for k, v in sorted(MACROS.items())]
    write("rev_numbers.tex", "\n".join(lines) + "\n")


OUT = PAPER / "revision"

if __name__ == "__main__":
    main()
