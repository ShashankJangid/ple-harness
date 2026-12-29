#!/usr/bin/env bash
# Copyright 2026 Shashank Jangid
# Licensed under the Apache License, Version 2.0.
# Run official PLE kit check, dev-set evaluation, and artifact verification.

set -euo pipefail

HARNESS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PLE_DIR="${PLE_DIR:-$(cd "${HARNESS_DIR}/../ple" && pwd)}"

if [[ ! -d "${PLE_DIR}" ]]; then
  echo "ERROR: google-research/ple not found at ${PLE_DIR}. Set PLE_DIR=/path/to/ple." >&2
  exit 1
fi

if ! docker info >/dev/null 2>&1; then
  echo "ERROR: Docker daemon is not running. Start Docker Desktop first." >&2
  exit 1
fi

if [[ -z "${MODEL_PROXY_URL:-}" || -z "${MODEL_PROXY_KEY:-}" ]]; then
  echo "WARNING: MODEL_PROXY_URL / MODEL_PROXY_KEY not set." >&2
  echo "Start the proxy first (see ${PLE_DIR}/docs/models.md), e.g.:" >&2
  echo "  export VERTEXAI_PROJECT=<your-gcp-project> MODEL_PROXY_KEY=\$(openssl rand -hex 24)" >&2
  echo "  ${PLE_DIR}/kit/model_proxy/start.sh &" >&2
  echo "  export MODEL_PROXY_URL=http://localhost:4000" >&2
  exit 1
fi

cd "${PLE_DIR}"
echo "==> 1/3 Running kit check..."
uv run python -m kit check "${HARNESS_DIR}"

echo "==> 2/3 Running 29-task dev-set evaluation (replaces artifacts/)..."
uv run python eval/run.py "${HARNESS_DIR}" "$@"

echo "==> 3/3 Verifying artifacts..."
uv run python -m kit artifacts "${HARNESS_DIR}"

echo "Done! Review changes, commit artifacts/, push, and submit commit SHA on Kaggle."
