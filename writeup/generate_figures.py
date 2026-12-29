#!/usr/bin/env python3
# Copyright 2026 Shashank Jangid
# Licensed under the Apache License, Version 2.0.
"""Generate the 3 required PLE competition figures directly from artifacts/manifest.json."""

from __future__ import annotations

import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches

ROOT = pathlib.Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "artifacts" / "manifest.json"
OUT = ROOT / "writeup"
OUT.mkdir(parents=True, exist_ok=True)


def make_architecture() -> None:
  fig, ax = plt.subplots(figsize=(11, 5.2), dpi=180)
  ax.set_xlim(0, 11)
  ax.set_ylim(0, 5.2)
  ax.axis("off")
  fig.patch.set_facecolor("#ffffff")

  def box(x, y, w, h, title, body, fc="#f1f5f9", ec="#1e3a8a", title_color="#0f172a"):
    rect = patches.FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.08,rounding_size=0.14",
        linewidth=1.6, edgecolor=ec, facecolor=fc
    )
    ax.add_patch(rect)
    ax.text(x + w / 2, y + h - 0.30, title, ha="center", va="top",
            fontsize=10.5, fontweight="bold", color=title_color)
    ax.text(x + w / 2, y + (h - 0.42) / 2, body, ha="center", va="center",
            fontsize=8.2, color="#334155", linespacing=1.35)

  def arrow(x1, y1, x2, y2, label=""):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>", lw=1.6, color="#334155")
    )
    if label:
      ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.14, label,
              ha="center", va="bottom", fontsize=7.6, color="#475569")

  ax.text(5.5, 4.88, "PLE Verified Engineering Harness — Architecture",
          ha="center", va="center", fontsize=13.5, fontweight="bold", color="#0f172a")
  ax.text(5.5, 4.54, "Container-isolated agent loop with model-aware policy and deliverable-existence gate",
          ha="center", va="center", fontsize=9, color="#64748b")

  box(0.3, 2.55, 1.75, 1.65, "Evaluator", "WebSocket\n0.0.0.0:$PORT\n6h task limit", fc="#eff6ff", ec="#2563eb")
  box(2.55, 2.55, 2.05, 1.65, "serve.py +\nharness.py", "Pi agent loop\nModel-aware limits\nDynamic thinking", fc="#eef2ff", ec="#4f46e5")
  box(5.15, 2.55, 2.35, 1.65, "harness_policy.py", "5-phase prompt:\nDISCOVER → CHECKPOINT\nCOMPUTE → VERIFY → DELIVER", fc="#ecfdf5", ec="#059669")
  box(5.15, 0.72, 2.35, 1.2, "Deliverable Gate", "Catches empty / '[tool call]'\nexits & triggers fast\ncheckpoint/verify pass", fc="#fff7ed", ec="#ea580c")
  box(8.05, 2.55, 2.65, 1.65, "Task Container\n(no internet)", "taskbridge.Relay\nread/write/edit/bash\nPython + CAD/PDF MCP", fc="#f8fafc", ec="#0f172a")
  box(8.05, 0.72, 2.65, 1.2, "Model Gateway", "google-cloud/gemini-helium\n(switchable to 12 sponsored\nmodels via submission.yaml)", fc="#faf5ff", ec="#7c3aed")

  arrow(2.13, 3.38, 2.47, 3.38)
  arrow(4.68, 3.38, 5.07, 3.38)
  arrow(7.58, 3.38, 7.97, 3.38, "tools")
  arrow(6.32, 2.00, 6.32, 2.47)
  ax.text(6.65, 2.24, "verify", ha="left", va="center", fontsize=7.8, color="#334155")
  # Route "on exit" cleanly from bottom of serve.py to left of Deliverable Gate
  ax.annotate(
      "", xy=(5.07, 1.32), xytext=(3.95, 2.47),
      arrowprops=dict(arrowstyle="-|>", lw=1.6, color="#ea580c", connectionstyle="angle,angleA=-90,angleB=180,rad=8")
  )
  ax.text(4.32, 1.90, "on exit", ha="center", va="center", fontsize=7.6, color="#c2410c",
          bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none"))
  # Route "API calls" cleanly below Deliverable Gate into Model Gateway
  ax.plot([3.30, 3.30, 9.38], [2.47, 0.30, 0.30], lw=1.6, color="#7c3aed")
  ax.annotate("", xy=(9.38, 0.64), xytext=(9.38, 0.30),
              arrowprops=dict(arrowstyle="-|>", lw=1.6, color="#7c3aed"))
  ax.text(6.32, 0.16, "Model API calls (no web search / hosted tools)",
          ha="center", va="center", fontsize=8.0, color="#6d28d9")

  fig.tight_layout()
  fig.savefig(OUT / "fig1_architecture.png", dpi=180, bbox_inches="tight")
  plt.close(fig)


def make_failure_breakdown(data: dict) -> None:
  rows = []
  for name, entry in data["tasks"].items():
    reward = float(entry.get("reward") or 0.0)
    files = len(entry.get("files") or {})
    rows.append((reward, files, name))
  rows.sort(key=lambda r: (r[0], r[1], r[2]))

  labels = [r[2] for r in rows]
  scores = [r[0] for r in rows]
  colors = []
  for reward, files, _ in rows:
    if reward == 0.0 and files == 0:
      colors.append("#dc2626")  # empty output early stop
    elif reward == 0.0:
      colors.append("#ea580c")  # wrong/failed deliverable
    elif reward < 0.5:
      colors.append("#f59e0b")  # partial
    elif reward < 0.85:
      colors.append("#2563eb")  # good
    else:
      colors.append("#16a34a")  # strong

  fig, ax = plt.subplots(figsize=(10.5, 8.2), dpi=180)
  y = list(range(len(labels)))
  display_scores = [0.014 if s == 0.0 else s for s in scores]
  ax.barh(y, display_scores, color=colors, height=0.72)
  for yi, (reward, files, _) in zip(y, rows):
    if reward == 0.0 and files == 0:
      ax.text(0.024, yi, "0.00 (empty output)", va="center", fontsize=7.6, fontweight="bold", color="#b91c1c")
    elif reward == 0.0:
      ax.text(0.024, yi, "0.00 (failed check)", va="center", fontsize=7.6, fontweight="bold", color="#c2410c")
  ax.set_yticks(y)
  ax.set_yticklabels(labels, fontsize=8.2)
  ax.set_xlim(0, 1.08)
  ax.axvline(0.138, color="#475569", linestyle="--", lw=1.2, label="Stage 2 gate (0.138)")
  mean_s = sum(scores) / len(scores)
  ax.axvline(mean_s, color="#0f172a", linestyle=":", lw=1.4, label=f"Baseline mean ({mean_s:.3f})")
  ax.set_xlabel("Task Reward (0.0 – 1.0)")
  model = data.get("harness", {}).get("model_api", "baseline")
  ax.set_title(f"PLE Dev-Set Reward & Failure Breakdown — Starter Baseline ({model}, n={len(rows)})",
               fontsize=11.5, fontweight="bold", pad=12)

  legend_handles = [
      patches.Patch(color="#dc2626", label="0.0 — Empty output (stopped early)"),
      patches.Patch(color="#ea580c", label="0.0 — Failed deliverable (IFC4/MEP)"),
      patches.Patch(color="#f59e0b", label="0.01 – 0.49 — Partial"),
      patches.Patch(color="#2563eb", label="0.50 – 0.84 — Strong partial"),
      patches.Patch(color="#16a34a", label="0.85 – 1.00 — High / perfect"),
  ]
  ax.legend(handles=legend_handles + ax.get_legend_handles_labels()[0], loc="lower right", fontsize=8)
  ax.grid(axis="x", alpha=0.25)
  fig.tight_layout()
  fig.savefig(OUT / "fig2_dev_failures.png", dpi=180, bbox_inches="tight")
  plt.close(fig)


def make_score_vs_cost(data: dict) -> None:
  mean_s = sum(float(t.get("reward") or 0.0) for t in data["tasks"].values()) / len(data["tasks"])
  fig, ax = plt.subplots(figsize=(8.6, 5.2), dpi=180)
  ax.axhline(0.138, color="#dc2626", linestyle="--", lw=1.3, label="Stage 2 min score gate (0.138)")
  ax.axhline(mean_s, color="#2563eb", linestyle=":", lw=1.3, label=f"Starter pi-opus baseline mean ({mean_s:.3f})")
  ax.text(
      0.5, 0.55,
      "Populate with measured $/task cost once\n"
      "eval/run.py finishes on your local proxy / Vertex AI.\n\n"
      f"Baseline mean (google-cloud/claude-opus-5-5): {mean_s:.3f}\n"
      "Planned runs:\n"
      "  1. ple-verified-harness (google-cloud/gemini-helium)\n"
      "  2. ple-verified-harness (google-cloud/gemini-3.8-flash)\n"
      "  3. ple-verified-harness (google-cloud/claude-opus-5-5)",
      ha="center", va="center", transform=ax.transAxes,
      fontsize=9.5, color="#334155",
      bbox=dict(boxstyle="round,pad=0.6", facecolor="#f8fafc", edgecolor="#94a3b8", lw=1.2),
  )
  ax.set_xlabel("Average Cost per Task Run (USD — TBD after eval/run.py)")
  ax.set_ylabel("Mean Dev-Set Score (0.0 – 1.0)")
  ax.set_ylim(0, 1.0)
  ax.set_xlim(0, 10)
  ax.set_title("Score vs. Cost Pareto Frontier (Template — No Estimated Costs Fabricated)",
               fontsize=11, fontweight="bold")
  ax.legend(loc="lower right", fontsize=8.5)
  ax.grid(alpha=0.25)
  fig.tight_layout()
  fig.savefig(OUT / "fig3_score_vs_cost.png", dpi=180, bbox_inches="tight")
  plt.close(fig)


def main() -> None:
  data = json.loads(MANIFEST.read_text())
  make_architecture()
  make_failure_breakdown(data)
  make_score_vs_cost(data)
  print("Generated fig1_architecture.png, fig2_dev_failures.png, fig3_score_vs_cost.png")


if __name__ == "__main__":
  main()
