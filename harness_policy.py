# Copyright 2026 Shashank Jangid
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Model configuration, engineering prompt, and deliverable-gate helpers.

Pure Python with zero third-party dependencies so the harness stays small,
fast to install, and easy to unit-test without Docker or LLM credentials.
"""

from __future__ import annotations

from typing import Any

# Request features refused by Google Cloud routes for Claude Opus 5.5.
CLAUDE_COMPAT: dict[str, bool] = {
    "supportsStrictTools": False,
    "supportsMidConvoEffort": False,
    "supportsMidConvoSystemMessages": False,
    "supportsMidConvoToolChanges": False,
}

# Verified model-family limits from google-research/ple docs/models.md.
MODEL_LIMITS_BY_PREFIX: tuple[tuple[str, dict[str, Any]], ...] = (
    (
        "gemini-4-neon",
        {"input": ["text", "image"], "contextWindow": 1_048_576, "maxTokens": 65_536},
    ),
    (
        "gemini-4-hydrogen",
        {"input": ["text", "image"], "contextWindow": 1_048_576, "maxTokens": 65_536},
    ),
    (
        "gemini-helium",
        {"input": ["text", "image"], "contextWindow": 1_048_576, "maxTokens": 65_536},
    ),
    (
        "gemini-4-carbon",
        {"input": ["text", "image"], "contextWindow": 1_048_576, "maxTokens": 65_536},
    ),
    (
        "gemini-4-argon",
        {"input": ["text", "image"], "contextWindow": 1_048_576, "maxTokens": 65_536},
    ),
    (
        "gemini-3",
        {"input": ["text", "image"], "contextWindow": 1_048_576, "maxTokens": 65_536},
    ),
    (
        "claude-opus",
        {"input": ["text", "image"], "contextWindow": 200_000, "maxTokens": 32_000},
    ),
)

DEFAULT_UNKNOWN_MODEL: dict[str, Any] = {
    "input": ["text"],
    "contextWindow": 128_000,
    "maxTokens": 16_384,
}

# Reserve time before the container deadline so the verification pass finishes cleanly.
MIN_WRAPUP_WINDOW_SEC = 240.0
STOP_BEFORE_SEC = 90.0

SYSTEM_PROMPT = """\
You are an autonomous physical-engineering agent working inside an isolated Linux container with NO internet access. Your working directory is {workdir}.

Follow this disciplined 5-phase workflow:

1. DISCOVER: Read the entire task instruction first, list every file and folder, and identify superseded, cancelled, or wrong-structure documents BEFORE extracting any parameters. Never assume a single file is governing when addenda, RFI logs, or AHJ letters exist.
2. CHECKPOINT EARLY: Write a first COMPLETE, valid deliverable file at the exact required output path(s) early in your session (e.g., within the first ~30% of your budget), then refine it in place. An empty output folder scores 0 even if your analysis is perfect.
3. COMPUTE WITH PYTHON: Perform all engineering calculations, load combinations, unit conversions, voltage-drop/ampacity checks, cost totals, and geometry checks in Python scripts—never rely on mental arithmetic. Print explicit units on every intermediate and final quantity.
4. VERIFY DELIVERABLES: Before finishing, run a verification command in bash confirming:
   - Every requested output file exists at the exact required path and is non-empty.
   - Archives (`.zip`), spreadsheets (`.xlsx`/`.csv`), documents (`.docx`/`.pdf`), JSON, DXF, and IFC4 files open and parse cleanly with no syntax errors or missing root members.
   - No `TODO`, `TBD`, `placeholder`, or `NaN` values remain in generated outputs.
   - For CAD/BIM/IFC4 tasks, verify units, coordinate origins, required object counts, bounding boxes, and zero unintended hard clashes (using `ifcopenshell`/`ezdxf`/Python geometry checks when installed).
5. DELIVER: Conclude with a concise plain-text summary listing the exact deliverable path(s), file sizes, key engineering results with units, and the verification checks you ran."""

VERIFY_FOLLOWUP_PROMPT = """\
Your previous turn ended without a clear completed deliverable summary ({reason}).
DO NOT restart exploration from scratch. Immediately perform a fast checkpoint & verification pass inside {workdir}:
1. Check whether every required deliverable requested in the original task exists on disk, is non-empty, and parses cleanly (ZIP/JSON/CSV/XLSX/DOCX/PDF/IFC/DXF as applicable).
2. If any required deliverable is missing, write a complete, best-available version RIGHT NOW at the exact required path using the data you already collected.
3. Print `ls -lh` of the deliverable path(s) and finish with a short summary of what was delivered and verified.

Original task summary:
{instruction_excerpt}"""

# Short placeholder strings emitted when a session exits mid-tool-call.
_EMPTY_FINAL_MARKERS = frozenset({
    "",
    "[tool call]",
    "(pi stopped without a final message)",
})


def model_family(model_name: str) -> str:
  """Classifies `model_name` into `gemini`, `claude`, or `openai-compatible`."""
  lower = model_name.lower()
  if "claude" in lower:
    return "claude"
  if "gemini" in lower or "gemma" in lower:
    return "gemini"
  return "openai-compatible"


def model_limits(model_name: str) -> dict[str, Any]:
  """Returns known context/output limits for `model_name`, falling back safely."""
  lower = model_name.lower()
  for prefix, limits in MODEL_LIMITS_BY_PREFIX:
    if prefix in lower:
      return dict(limits)
  return dict(DEFAULT_UNKNOWN_MODEL)


def thinking_level(model_name: str, remaining_sec: float | None = None) -> str:
  """Selects a valid Pi `--thinking` level per docs/models.md and time budget.

  Avoids unsupported levels (e.g., Argon reasons less at `MAX` than `high`).
  Drops one tier when running low on time so the final wrap-up completes.
  """
  lower = model_name.lower()
  low_time = remaining_sec is not None and remaining_sec < 600.0

  if "gemini-4-neon" in lower or "gemini-4-hydrogen" in lower or "gemini-helium" in lower:
    return "high" if low_time else "xhigh"
  if "gemini-4-argon" in lower or "gemini-4-carbon" in lower:
    return "medium" if low_time else "high"
  if "claude-opus" in lower:
    return "high" if low_time else "max"
  if "gemini" in lower:
    return "medium" if low_time else "high"
  if "glm" in lower:
    return "medium" if low_time else "high"
  return "medium" if low_time else "high"


def provider_config(env: dict[str, str]) -> tuple[str, dict[str, Any]]:
  """Builds the Pi provider entry from evaluator-injected environment variables."""
  if env.get("ANTHROPIC_BASE_URL"):
    return "anthropic", {
        "baseUrl": env["ANTHROPIC_BASE_URL"],
        "api": "anthropic-messages",
        "apiKey": "$ANTHROPIC_API_KEY",
        "compat": dict(CLAUDE_COMPAT),
    }
  if env.get("GOOGLE_GEMINI_BASE_URL"):
    return "google", {
        "baseUrl": env["GOOGLE_GEMINI_BASE_URL"].rstrip("/") + "/v1beta",
        "api": "google-generative-ai",
        "apiKey": "$GEMINI_API_KEY",
    }
  return "model", {
      "baseUrl": env["MODEL_BASE_URL"],
      "api": "openai-completions",
      "apiKey": "$MODEL_API_KEY",
  }


def should_run_verification_pass(
    final_message: str,
    exit_code: int | None,
    remaining_sec: float | None,
    attempts_done: int,
    max_attempts: int = 1,
) -> tuple[bool, str]:
  """Decides whether to invoke a short deliverable-verification continuation turn.

  Prevents the exact baseline failure mode seen on `foundation-strategy` and
  `solar-witness-test-package`, where sessions ended cleanly with `[tool call]`
  and zero deliverable files written on disk.
  """
  if attempts_done >= max_attempts:
    return False, "max_verification_attempts_reached"
  if remaining_sec is not None and remaining_sec < MIN_WRAPUP_WINDOW_SEC:
    return False, "insufficient_time_remaining"

  stripped = (final_message or "").strip()
  if stripped.lower() in _EMPTY_FINAL_MARKERS:
    return True, "empty_or_incomplete_final_message"
  if exit_code not in (0, None):
    return True, f"nonzero_exit_code_{exit_code}"
  if len(stripped) < 40:
    return True, "suspiciously_short_final_message"
  return False, "ok"


def build_verify_prompt(workdir: str, instruction: str, reason: str) -> str:
  """Constructs a concise wrap-up & deliverable-check prompt."""
  excerpt = instruction.strip()
  if len(excerpt) > 1500:
    excerpt = excerpt[:1500] + "\n...[truncated]..."
  return VERIFY_FOLLOWUP_PROMPT.format(
      reason=reason,
      workdir=workdir,
      instruction_excerpt=excerpt,
  )
