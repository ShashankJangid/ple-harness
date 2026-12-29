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

"""Unit tests for `harness_policy`."""

from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import harness_policy


def test_model_family_classification() -> None:
  assert harness_policy.model_family("claude-opus-5-5") == "claude"
  assert harness_policy.model_family("gemini-helium") == "gemini"
  assert harness_policy.model_family("gemini-4-neon") == "gemini"
  assert harness_policy.model_family("gemma-4-26b") == "gemini"
  assert harness_policy.model_family("gpt-oss-120b") == "openai-compatible"
  assert harness_policy.model_family("glm-5.2") == "openai-compatible"


def test_model_limits_match_sponsored_families() -> None:
  for name in (
      "gemini-helium",
      "gemini-4-neon",
      "gemini-4-hydrogen",
      "gemini-4-carbon",
      "gemini-4-argon",
      "gemini-3.8-flash",
  ):
    limits = harness_policy.model_limits(name)
    assert limits["contextWindow"] == 1_048_576
    assert limits["maxTokens"] == 65_536
    assert "image" in limits["input"]

  claude = harness_policy.model_limits("claude-opus-5-5")
  assert claude["maxTokens"] == 32_000
  unknown = harness_policy.model_limits("custom-local-model")
  assert unknown == harness_policy.DEFAULT_UNKNOWN_MODEL


def test_thinking_level_avoids_unsupported_argon_max() -> None:
  assert harness_policy.thinking_level("gemini-helium", 3600) == "xhigh"
  assert harness_policy.thinking_level("gemini-helium", 300) == "high"
  assert harness_policy.thinking_level("gemini-4-argon", 3600) == "high"
  assert harness_policy.thinking_level("gemini-4-argon", 300) == "medium"
  assert harness_policy.thinking_level("claude-opus-5-5", 3600) == "max"
  assert harness_policy.thinking_level("claude-opus-5-5", 300) == "high"


def test_provider_config_sets_claude_compat_and_gemini_v1beta() -> None:
  name, cfg = harness_policy.provider_config(
      {"ANTHROPIC_BASE_URL": "http://proxy:4000"}
  )
  assert name == "anthropic"
  assert cfg["api"] == "anthropic-messages"
  assert cfg["compat"]["supportsStrictTools"] is False

  name, cfg = harness_policy.provider_config(
      {"GOOGLE_GEMINI_BASE_URL": "http://proxy:4000/"}
  )
  assert name == "google"
  assert cfg["baseUrl"] == "http://proxy:4000/v1beta"
  assert cfg["api"] == "google-generative-ai"

  name, cfg = harness_policy.provider_config(
      {"MODEL_BASE_URL": "http://proxy:4000/v1"}
  )
  assert name == "model"
  assert cfg["api"] == "openai-completions"


def test_verification_pass_catches_baseline_empty_outputs() -> None:
  assert harness_policy.should_run_verification_pass(
      "[tool call]", 0, 1200, attempts_done=0
  ) == (True, "empty_or_incomplete_final_message")
  assert harness_policy.should_run_verification_pass(
      "", 0, 1200, attempts_done=0
  ) == (True, "empty_or_incomplete_final_message")
  assert harness_policy.should_run_verification_pass(
      "ok", 0, 1200, attempts_done=0
  ) == (True, "suspiciously_short_final_message")
  assert harness_policy.should_run_verification_pass(
      "Delivered /filesystem/output/submission.zip (142 KB), all checks passed.",
      1,
      1200,
      attempts_done=0,
  ) == (True, "nonzero_exit_code_1")
  assert harness_policy.should_run_verification_pass(
      "Delivered /filesystem/output/submission.zip (142 KB), all checks passed.",
      0,
      1200,
      attempts_done=0,
  ) == (False, "ok")
  assert harness_policy.should_run_verification_pass(
      "[tool call]", 0, 60, attempts_done=0
  ) == (False, "insufficient_time_remaining")
  assert harness_policy.should_run_verification_pass(
      "[tool call]", 0, 1200, attempts_done=1
  ) == (False, "max_verification_attempts_reached")


def test_verify_prompt_truncates_long_instructions() -> None:
  prompt = harness_policy.build_verify_prompt(
      "/filesystem", "A" * 5000, "empty_or_incomplete_final_message"
  )
  assert "/filesystem" in prompt
  assert "...[truncated]..." in prompt
  assert "empty_or_incomplete_final_message" in prompt
