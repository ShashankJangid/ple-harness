# Copyright 2026 Google LLC
# Modifications Copyright 2026 Shashank Jangid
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

"""PLE Verified Engineering Harness built on Pi (`@earendil-works/pi-coding-agent`).

Key upgrades over the starter `pi-opus` template:
1. Model-aware limits & thinking-level selection (`harness_policy.py`) supporting
   all 12 Google-sponsored models without unsupported API parameters.
2. Five-phase engineering system prompt (`DISCOVER -> CHECKPOINT EARLY ->
   COMPUTE WITH PYTHON -> VERIFY DELIVERABLES -> DELIVER`) targeting real
   baseline failures observed in `artifacts/manifest.json`.
3. Automatic deliverable-verification continuation turn: if Phase 1 exits with
   an empty/incomplete final message (like `foundation-strategy` and
   `solar-witness-test-package` in the baseline, which wrote 0 files), a
   time-bounded follow-up turn forces an on-disk checkpoint and verification
   pass before finishing.
"""

from __future__ import annotations

import asyncio
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import time
from typing import Any

import harness_policy
import taskbridge

HERE = pathlib.Path(__file__).resolve().parent
PI = shutil.which("pi") or str(HERE / "node_modules" / ".bin" / "pi")
CATALOG_TIMEOUT_SEC = 30
STOP_BEFORE_SEC = int(harness_policy.STOP_BEFORE_SEC)


def _remaining_sec(session: taskbridge.Session, started_monotonic: float) -> float | None:
  """Returns estimated remaining agent budget in seconds, or `None` if unknown."""
  limits = getattr(session, "limits", None) or {}
  if not isinstance(limits, dict):
    timeout = getattr(limits, "agent_timeout_sec", None)
  else:
    timeout = limits.get("agent_timeout_sec")
  if timeout is None:
    return None
  return max(0.0, float(timeout) - (time.monotonic() - started_monotonic))


def in_catalog(name: str, model: str, env: dict[str, str]) -> bool:
  """Checks whether Pi's built-in catalog recognizes `(name, model)`."""
  try:
    out = subprocess.run(
        [PI, "--offline", "--list-models", model],
        env=env,
        capture_output=True,
        text=True,
        timeout=CATALOG_TIMEOUT_SEC,
        check=False,
    ).stdout
  except (subprocess.TimeoutExpired, OSError):
    return False
  return any(line.split()[:2] == [name, model] for line in out.splitlines())


def configure(
    agent_dir: pathlib.Path,
    relay: taskbridge.Relay,
    session: taskbridge.Session,
    env: dict[str, str],
) -> tuple[str, str]:
  """Writes Pi's `models.json`, `settings.json`, and `mcp.json`."""
  model = os.environ["MODEL_NAME"]
  name, config = harness_policy.provider_config(dict(os.environ))
  models_path = agent_dir / "models.json"
  models_path.write_text(json.dumps({"providers": {name: config}}))
  if not in_catalog(name, model, env):
    config["models"] = [
        {"id": model, "name": model, **harness_policy.model_limits(model)}
    ]
    models_path.write_text(json.dumps({"providers": {name: config}}))
  settings = {
      "defaultProjectTrust": "never",
      "quietStartup": True,
      "cacheWarming": "off",
      "retry": {"maxRetries": 6, "maxAgentDelayMs": 60_000},
  }
  (agent_dir / "settings.json").write_text(json.dumps(settings))
  servers = {
      s["name"]: {"url": relay.mcp_url(s["name"]), "timeout": 300}
      for s in session.mcp_servers
  }
  (agent_dir / "mcp.json").write_text(json.dumps({"mcpServers": servers}))
  return name, model


class Run:
  """Tracks JSON stream events from a single Pi subprocess run."""

  def __init__(self, session: taskbridge.Session, model: str):
    self.session, self.model, self.replies = session, model, 0

  async def on_event(self, event: dict[str, Any]) -> None:
    kind, message = event.get("type"), event.get("message") or {}
    if kind == "message_end" and message.get("role") == "assistant":
      self.replies += 1
      text = "\n".join(
          b.get("text", "")
          for b in message.get("content") or []
          if b.get("type") == "text"
      )
      if text.strip():
        self.session.final_message = text.strip()
      if message.get("stopReason") == "error":
        await self.session.log(
            f"pi: model error: {message.get('errorMessage')}"
        )
      u = message.get("usage") or {}
      await self.session.usage(
          self.model,
          input_tokens=u.get("input", 0)
          + u.get("cacheRead", 0)
          + u.get("cacheWrite", 0),
          output_tokens=u.get("output", 0),
          cache_read_tokens=u.get("cacheRead", 0),
      )
    elif kind == "tool_execution_start":
      await self.session.log(
          f"pi: {event.get('toolName')} {json.dumps(event.get('args'))[:300]}"
      )
    elif kind in ("auto_retry_start", "compaction_start"):
      await self.session.log(f"pi: {kind} {json.dumps(event)[:300]}")

  async def on_line(self, line: bytes) -> None:
    try:
      event = json.loads(line)
    except ValueError:
      return
    if isinstance(event, dict):
      await self.on_event(event)


def _build_argv(
    provider_name: str,
    model: str,
    workdir: str,
    thinking: str,
) -> list[str]:
  return [
      PI,
      "--print",
      "--mode",
      "json",
      "--no-session",
      "-nc",
      "-ns",
      "-np",
      "-na",
      "-e",
      str(HERE / "task-tools.ts"),
      "--provider",
      provider_name,
      "--model",
      model,
      "--thinking",
      thinking,
      "--append-system-prompt",
      harness_policy.SYSTEM_PROMPT.format(workdir=workdir),
  ]


async def solve(session: taskbridge.Session) -> str:
  """Runs Pi on a task with a deliverable-verification continuation guard."""
  started = time.monotonic()
  with tempfile.TemporaryDirectory(
      prefix="pi-",
      dir=os.environ.get("HOME") or None,
      ignore_cleanup_errors=True,
  ) as scratch:
    agent_dir, work = (
        pathlib.Path(scratch) / "agent",
        pathlib.Path(scratch) / "work",
    )
    agent_dir.mkdir()
    work.mkdir()
    async with taskbridge.Relay(session) as relay:
      env = relay.env()
      env.update(
          PI_CODING_AGENT_DIR=str(agent_dir),
          PI_OFFLINE="1",
          PI_SKIP_VERSION_CHECK="1",
          PI_TELEMETRY="0",
          NODE_NO_WARNINGS="1",
          TASK_WORKDIR=session.workdir,
      )
      name, model = await asyncio.to_thread(
          configure, agent_dir, relay, session, env
      )
      thinking = harness_policy.thinking_level(
          model, _remaining_sec(session, started)
      )
      run = Run(session, model)
      done = await taskbridge.run_process(
          _build_argv(name, model, session.workdir, thinking),
          session,
          env=env,
          cwd=str(work),
          on_line=run.on_line,
          stdin=session.instruction.encode(),
          stop_before_sec=STOP_BEFORE_SEC,
          log_prefix="pi: ",
      )

      remaining = _remaining_sec(session, started)
      need_verify, reason = harness_policy.should_run_verification_pass(
          session.final_message or "",
          done.code,
          remaining,
          attempts_done=0,
      )
      if need_verify:
        await session.log(
            f"harness: triggering deliverable verification pass ({reason})"
        )
        followup_thinking = harness_policy.thinking_level(
            model, remaining_sec=min(remaining or 300.0, 300.0)
        )
        followup = harness_policy.build_verify_prompt(
            session.workdir, session.instruction, reason
        )
        done = await taskbridge.run_process(
            _build_argv(name, model, session.workdir, followup_thinking),
            session,
            env=env,
            cwd=str(work),
            on_line=run.on_line,
            stdin=followup.encode(),
            stop_before_sec=STOP_BEFORE_SEC,
            log_prefix="pi-verify: ",
        )

  if not run.replies:
    raise RuntimeError(
        f"pi exited with {done.code} before the model answered:"
        f" {done.stderr[-2000:]}"
    )
  return session.final_message or "(pi stopped without a final message)"
