# Additional experiments for the revised paper

Code and summary results for the experiments added in the revision of

> J. Vyas and M. Mercangöz, *OperAItor: An Agentic Framework for Fault-Tolerant Operation of Chemical
> Processes*, submitted to Computers & Chemical Engineering (revised December 2026).

These experiments answer the reviewers' questions: replicated runs, validators compared on identical
proposals, the plant running while the agents deliberate, a rule-based baseline, the S09 decision trail
and an automate-or-escalate analysis. The LaTeX sources of the paper are not here.

## The code runs on an earlier version of the plant

All paper experiments ran on the framework at commit **`b5c62ee`**. That commit predates the CasADi
plant (`4e9f934`) and the v1.2 retuning of the eight PI loops (`f24f691`). The files in `code/` are
therefore **not** part of the `operaitor` package on this branch. They are complete copies of the files
that were added or changed on top of `b5c62ee`, laid out in their repository paths, so they can be
overlaid on that commit. Running them on the current package would use a different plant and
different controller tuning, and would not reproduce the paper's numbers.

Reproduce:

```bash
git clone https://github.com/AISL-at-Imperial-College-London/operAItor.git
cd operAItor
git checkout --detach b5c62ee
git checkout origin/dev -- paper        # brings this folder into the checkout
cp -r paper/code/. .                     # overlay the revision files
# install the package as described in README.md at this commit (with ADMIT)
```

The overlay of `code/` on `b5c62ee` is identical to the code that produced the paper, except that the
author's local folders were replaced by two environment variables:

| Variable | Meaning | Default |
|---|---|---|
| `OPERAITOR_RESULTS` | folder with one subfolder of run files per model / experiment | `operaitor_results` |
| `OPERAITOR_PAPER` | paper folder; `paper_tables` writes `<folder>/revision/*.tex` | `operaitor-paper` |

The shell scripts call `.venv/Scripts/python.exe` (Windows); on Linux or macOS use `.venv/bin/python`.
GPT-5 nano needs `OPENAI_API_KEY`; the local models (Qwen3 8B, Mistral 7B, Llama 3.2 3B) run through
Ollama. Runs without an LLM (no agents, rule-based agent) are deterministic for a given sensor-noise
seed. LLM runs are not: the LLM response caches used for the paper are not included, so new runs make
new LLM calls and individual outcomes can differ.

## Experiments

Table and appendix numbers refer to the revised manuscript.

| Experiment | Reviewer point | Paper | Code | Command |
|---|---|---|---|---|
| Replicated campaign (seeds per replicate, 3–5 replicates) | R1.2 | Sec. 7.3, Table 9; App. B, Table 11 | `benchmark/profit_campaign.py` (`--repeats`, `--first-rep`), `benchmark/replicates.py` | `scripts/revision_held.sh nano \| nano_v1 \| ollama \| rules` |
| Validators scored on identical proposals (shadow evaluation) | R1.1 | App. C, Table 12 | `agents/shadow.py`, `agents/recovery_graph.py`, `benchmark/shadow_report.py` | `scripts/revision_shadow.sh`, `scripts/revision_shadow_llama.sh` |
| Injected risky setpoint moves | R1.1 | App. C, Table 12 | `agents/inject.py` | `OUTD=... scripts/revision_inject.sh` |
| Plant running during deliberation (1×, 2×, 5×) | R1.3 | App. D, Table 13 | `benchmark/profit_campaign.py` (`--clock realtime`, `--latency-scale`) | `SCALE=1 scripts/revision_realtime.sh` |
| Decision latency against time to hazard | R1.3 | App. D | `benchmark/latency_hazard.py` | `python -m operaitor.benchmark.latency_hazard <results> <models>` |
| Rule-based agent, with and without twin screening | R2.2 | Sec. 7.3; App. E | `agents/action.py` (`RuleActionAgent`), presets `rule` / `rule_twin` in `agents/recovery_graph.py` | `scripts/revision_held.sh rules` |
| Process knowledge in the prompt (loop description, operating manual) | R2.2 | App. E | `agents/action.py` (`PLANT_ACTION_CONTEXT`) | `scripts/revision_held.sh nano_loops \| nano_manual`, then `scripts/revision_loops_report.py` |
| S09 decision trail with the digital twin | R2.3 | App. F, Table 14 | `benchmark/twin_trail.py` | `python -m operaitor.benchmark.twin_trail <run.json> [out_dir]` |
| Automate or escalate | R2.4 | App. G, Table 15 | `benchmark/escalation.py` | `python -m operaitor.benchmark.escalation <results>` |
| All revision tables and numbers | — | Tables 9, 11–15 | `benchmark/paper_tables.py` | `python -m operaitor.benchmark.paper_tables <results> <paper>` |

Paths in the Code column are under `code/operaitor/`. Other changed files:

- `agents/llm.py`: `PLANT_LLM_SEED`, a separate LLM sampling seed per replicate.
- `agents/supervisor.py`: replicates keep their own LLM-cache records.
- `server/plant_service.py`: sensor-noise seed per replicate; ground-truth plant copy for the shadow
  evaluation.
- `scripts/progress.py`: finished runs against the target per results folder.
- `tests/test_replicates.py`: tests of the replicate statistics and the paired bootstrap.

`python -m operaitor.benchmark.profit_campaign stats --repeats N` (with `PLANT_RESULTS_DIR` set to a
results subfolder) writes the `REPLICATES.md` and `replicates.json` summaries.

## Results

`results/` holds the summary reports of the runs behind the paper, regenerated from the final runs:

- `*/REPLICATES*.md`, `*/replicates*.json`: replicated campaign per model and protocol, and the real-time
  runs (`gpt-5-nano/REPLICATES_rt*.md`).
- `shadow*/SHADOW.md`, `shadow*/shadow.json`: shadow evaluation, one record per scored proposal.
- `gpt-5-nano-loops/LOOPS.md`, `gpt-5-nano-manual/LOOPS.md`: prompt-knowledge experiment.
- `twin_trail/`: S09 decision trail.
- `ESCALATION.md`, `LATENCY_HAZARD.md` and their `.json` files.

The raw run files (about 3,800 runs with time series, action records and LLM caches; several GB) are not
in the repository.

Checks made before publishing:

- On `b5c62ee` with `code/` overlaid, `tests/test_replicates.py` and `tests/test_agents.py` pass.
- `paper_tables`, run on the raw runs, regenerates every revision table and number of the manuscript
  byte for byte.
