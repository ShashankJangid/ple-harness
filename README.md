# PLE Verified Engineering Harness

Entry repository for **Google — Agent Harness on Physical-Engineering's Last Exam (PLE)** (`$400,000`, deadline **January 5, 2027**).

Built on [`physical-engineerings-last-exam/submission-template`](https://github.com/physical-engineerings-last-exam/submission-template) (Pi coding agent + `taskbridge.Relay`), targeting **`google-cloud/gemini-helium`** in `submission.yaml` (switchable to any of the 12 Google-sponsored models with one line).

## What Changed Over the Starter Baseline

Analysis of all 29 tasks in the starter `artifacts/manifest.json` (`google-cloud/claude-opus-5-5`, mean reward **`0.4912`**) revealed that **2 of the 4 zero-score failures** (`foundation-strategy` and `solar-witness-test-package`) ended cleanly (`ended=ok`) with `[tool call]` and **zero files written**.

Key upgrades:
- **`harness_policy.py`** — Pure-Python policy module (zero extra deps):
  - Verified context/output limits and compat settings for all 12 Google-sponsored models.
  - Dynamic thinking-level selection (respects `docs/models.md` constraints — e.g., never sends `MAX` to Argon or unsupported features to Claude Opus 5.5).
  - Five-phase engineering prompt: `DISCOVER → CHECKPOINT EARLY → COMPUTE WITH PYTHON → VERIFY DELIVERABLES → DELIVER`.
  - Deliverable-verification continuation gate catching empty/`[tool call]` exits, short summaries, or non-zero exit codes when enough task time remains.
- **`harness.py`** — Wires `harness_policy.py` into `taskbridge.Relay` with a time-bounded verification pass.
- **`tests/test_harness_policy.py`** — Unit tests covering model families, limits, thinking levels, provider configs, and verification gate triggers.
- **`scripts/analyze_artifacts.py`** — Summarizes `artifacts/manifest.json` into honest dev-set metrics.
- **`scripts/run_dev_eval.sh`** — Runs `kit check`, `eval/run.py` (29 dev tasks), and `kit artifacts` once Docker + model proxy are running.
- **`writeup/`** — Draft Kaggle writeup (`WRITEUP_DRAFT.md`) and figure generator (`generate_figures.py` → `fig1_architecture.png`, `fig2_dev_failures.png`, `fig3_score_vs_cost.png`).

## Repository Structure

```text
submission.yaml            # Entry name, google-cloud/gemini-helium, install & serve commands
serve.py                   # WebSocket server on 0.0.0.0:$PORT
harness.py                 # Pi agent runner + deliverable-verification pass
harness_policy.py          # Model limits, thinking policy, 5-phase prompt & gate logic
task-tools.ts              # Pi read/write/edit/bash relay bindings
taskbridge.py              # Official PLE competition protocol
artifacts/                 # Currently holds starter pi-opus baseline; replace via run_dev_eval.sh
tests/test_harness_policy.py
scripts/analyze_artifacts.py
scripts/run_dev_eval.sh
writeup/
  WRITEUP_DRAFT.md
  generate_figures.py
  fig1_architecture.png
  fig2_dev_failures.png
  fig3_score_vs_cost.png
```

## Quick Verification & Dev-Set Evaluation

Run local unit checks (no Docker or API key needed):
```bash
uvx pytest -q tests/test_harness_policy.py
python3 scripts/analyze_artifacts.py
uv run --with matplotlib python3 writeup/generate_figures.py
```

Run full 29-task dev-set evaluation (requires **Docker running** + `MODEL_PROXY_URL` / `MODEL_PROXY_KEY`):
```bash
./scripts/run_dev_eval.sh
```

> **Note on `artifacts/`:** The committed `artifacts/` directory currently contains the unmodified starter `pi-opus` (`google-cloud/claude-opus-5-5`) run from `submission-template`. Before submitting to Kaggle, run `./scripts/run_dev_eval.sh` so `artifacts/` reflects this harness, then update `[TBD]` metrics in `writeup/WRITEUP_DRAFT.md`, regenerate `fig3_score_vs_cost.png`, commit, push, and submit your 40-char commit SHA + Writeup on Kaggle.

## License

Apache-2.0 (see [LICENSE](LICENSE)).
