# PLE Verified Engineering Harness — Preventing Empty-Output Failures and Improving Model-Aware Verification

> **Headline finding (baseline analysis):** On the official 29-task `pi-opus` starter baseline (`google-cloud/claude-opus-5-5`, mean reward **0.491**), **half of all zero-score failures (2 of 4)** occur because the agent exits cleanly (`ended=ok`) with `final_message="[tool call]"` and **zero deliverable files on disk** (`foundation-strategy`, `solar-witness-test-package`). The remaining two zero-score tasks (`data-hall-mep-routing`, `data-hall-mep-routing-offset`) write an IFC4 file that fails automated spatial/clash checks.

*Status note: This draft uses verified numbers from the starter `artifacts/manifest.json` baseline. Candidate run metrics are marked `[TBD]` until `eval/run.py` is executed with Docker + a model proxy (no scores or costs are fabricated).*

---

## 1. Insight & Failure Analysis *(25 pts)*

Inspecting all 29 tasks in `artifacts/manifest.json` reveals four distinct failure bands:

| Band | Count | Example Tasks | Root Cause |
|---|---:|---|---|
| **0.0 — Empty output** | **2** | `foundation-strategy`, `solar-witness-test-package` | Session exited cleanly (`ended=ok`) mid-loop with `[tool call]` and `files={}`, despite task instructions warning to write a draft early. |
| **0.0 — Failed deliverable** | **2** | `data-hall-mep-routing`, `data-hall-mep-routing-offset` | IFC4 geometry/routing files failed automated clash and constraint verification. |
| **0.20 – 0.49 — Partial** | **10** | `roof-deck-design` (0.286), `eor-review-corrections` (0.302), `wind-diaphragm-shear` (0.316), `seismic-diaphragm-shear` (0.316), `division-26-specifications` (0.349) | Long multi-file engineering packages where missed superseded revisions, unit slips, or incomplete checks degrade rubric/check scores. |
| **0.50 – 1.00 — Strong** | **15** | `lv-cable-sizing` (0.907), `permission-to-operate-memo` (0.909), `data-center-site-model` (1.000), `backfeed-energization-reply` (1.000) | Clear file structures and self-contained verification loops. |

### Architecture Changes Implemented
1. **Deliverable-Verification Continuation Gate (`harness_policy.should_run_verification_pass`):** Detects empty/`[tool call]` exits, suspiciously short replies, or non-zero exit codes when ≥240s remain, triggering a focused follow-up turn inside the same task container to force an on-disk checkpoint and file check.
2. **Five-Phase Engineering Prompt:** `DISCOVER → CHECKPOINT EARLY → COMPUTE WITH PYTHON → VERIFY DELIVERABLES → DELIVER`.
3. **Model-Aware Policy (`harness_policy.py`):** Sets verified context/output limits and safe thinking levels for all 12 Google-sponsored models (`1,048,576` ctx / `65,536` max out for Gemini 3/4/Helium; `CLAUDE_COMPAT` flags and `32,000` max out for Claude Opus 5.5; avoids `MAX` on Argon).

*(Ablation table — populate after `eval/run.py`)*
| Variant | Model | Mean Dev Score | Empty-Output Tasks | Cost / Task |
|---|---|---:|---:|---:|
| Starter template (`pi-opus`) | `google-cloud/claude-opus-5-5` | `0.491` | `2` | `[TBD]` |
| + 5-phase prompt + deliverable gate | `google-cloud/gemini-helium` | `[TBD]` | `[TBD]` | `[TBD]` |
| + 5-phase prompt + deliverable gate | `google-cloud/gemini-3.8-flash` | `[TBD]` | `[TBD]` | `[TBD]` |

![Dev-set failure breakdown](fig2_dev_failures.png)

---

## 2. Engineering Reasoning *(25 pts)*

On `foundation-strategy`, the starter baseline spent 648 KB of trajectory reading seven folders (`criteria/`, `references/`, `geotech/`, `structural/`, `civil/`, `cost/`, `owner/`) — and never wrote `output/submission.zip`. A practicing structural engineer instead locks governing criteria early, builds a working schedule across all 36 foundation units with Python, verifies unit prices and bearing/settlement limits, and saves a complete package before optimizing rig mobilization cost.

Our harness mirrors that discipline inside the container without relying on web search or provider-hosted tools.

---

## 3. Cross-Model Generalizability *(15 pts)*

Target `submission.yaml` model: **`google-cloud/gemini-helium`**. Planned comparison runs across at least two model families (`gemini-helium`, `gemini-3.8-flash`, and starter `claude-opus-5-5` baseline) — `[TBD: fill comparison results after eval/run.py]`.

---

## 4. Efficiency & Scaling *(20 pts)*

![Score vs cost](fig3_score_vs_cost.png)

Dynamic thinking-level step-down (`xhigh → high` / `high → medium` below 600s remaining) preserves wall-clock headroom for the final verification pass so compute budget converts into verified deliverables rather than truncated sessions. `[TBD: add measured token/cost plot from eval/run.py logs.]`

---

## 5. System Architecture *(15 pts)*

![Architecture diagram](fig1_architecture.png)

Full code, unit tests, and reproduction scripts: `https://github.com/ShashankJangid/ple-harness`.
