#!/usr/bin/env python3
# Copyright 2026 Shashank Jangid
# Licensed under the Apache License, Version 2.0.
"""Summarize dev-set results directly from `artifacts/manifest.json`."""

from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "artifacts" / "manifest.json"


def summarize(manifest_path: pathlib.Path = MANIFEST) -> dict:
  data = json.loads(manifest_path.read_text())
  tasks = data["tasks"]
  rows = []
  for name, entry in tasks.items():
    rows.append({
        "task": name,
        "reward": float(entry.get("reward") or 0.0),
        "files": len(entry.get("files") or {}),
        "ended": entry.get("ended", "unknown"),
    })
  rows.sort(key=lambda r: (r["reward"], r["task"]))
  mean_reward = sum(r["reward"] for r in rows) / len(rows) if rows else 0.0
  return {
      "model_api": data.get("harness", {}).get("model_api", "unknown"),
      "created": data.get("created", "unknown"),
      "task_count": len(rows),
      "mean_reward": round(mean_reward, 4),
      "zero_reward_tasks": [r["task"] for r in rows if r["reward"] == 0.0],
      "empty_file_tasks": [r["task"] for r in rows if r["files"] == 0],
      "perfect_tasks": [r["task"] for r in rows if r["reward"] >= 0.999],
      "rows": rows,
  }


def main() -> None:
  summary = summarize(pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else MANIFEST)
  print(f"Model: {summary['model_api']} | Created: {summary['created']}")
  print(
      f"Tasks: {summary['task_count']} | Mean reward: {summary['mean_reward']:.4f} "
      f"| Zero-reward: {len(summary['zero_reward_tasks'])} "
      f"| Empty-output: {len(summary['empty_file_tasks'])} "
      f"| Perfect: {len(summary['perfect_tasks'])}"
  )
  print("\n| Task | Reward | Files | Ended |")
  print("|---|---:|---:|---|")
  for r in summary["rows"]:
    print(f"| `{r['task']}` | {r['reward']:.3f} | {r['files']} | {r['ended']} |")


if __name__ == "__main__":
  main()
