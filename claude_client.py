"""
Unified Claude client for the Prompt Evaluation Harness.

Auto-detects mode:
  1. API mode  - if ANTHROPIC_API_KEY is set, calls the Messages API via the
                 `anthropic` SDK (structured outputs when a schema is given).
  2. CLI mode  - otherwise, shells out to `claude -p` (Claude Code headless) on a
                 Claude Pro/Max subscription, pinned to a standard-context model.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from typing import Any

DEFAULT_MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-4-6")


class ClaudeClient:
    def __init__(self, model: str = DEFAULT_MODEL) -> None:
        self.model = model
        self.api_key = os.environ.get("ANTHROPIC_API_KEY")
        self.mode = "api" if self.api_key else "cli"

    def complete_json(self, system: str, user: str, schema: dict | None = None) -> dict[str, Any]:
        raw = self._complete_api(system, user, schema) if self.mode == "api" else self._complete_cli(system, user)
        return _extract_json(raw)

    def _complete_api(self, system: str, user: str, schema: dict | None) -> str:
        import anthropic

        client = anthropic.Anthropic()
        kwargs: dict[str, Any] = dict(
            model=self.model,
            max_tokens=1024,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        if schema is not None:
            kwargs["output_config"] = {"format": {"type": "json_schema", "schema": schema}}
        resp = client.messages.create(**kwargs)
        return next((b.text for b in resp.content if b.type == "text"), "")

    def _complete_cli(self, system: str, user: str) -> str:
        prompt = (
            f"{system}\n\n{user}\n\n"
            "Respond with ONLY a single valid JSON object. "
            "No markdown, no code fences, no commentary before or after."
        )
        proc = subprocess.run(
            _cli_command(),
            input=prompt,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        if proc.returncode != 0:
            raise RuntimeError(
                "claude CLI failed. Is Claude Code installed and logged in to a "
                "Claude Pro/Max subscription (not the API console)?\n"
                f"stderr: {(proc.stderr or proc.stdout).strip()}"
            )
        return proc.stdout


def _cli_command() -> list[str]:
    exe = shutil.which("claude")
    if not exe:
        raise RuntimeError(
            "Claude Code CLI not found on PATH. Install it with:\n"
            "  npm install -g @anthropic-ai/claude-code\n"
            "or set ANTHROPIC_API_KEY to use API mode instead."
        )
    # Pin a standard-context model so it runs on a Pro plan without paid usage
    # credits (the CLI default may be a 1M-context model). Override CLAUDE_CLI_MODEL.
    cli_model = os.environ.get("CLAUDE_CLI_MODEL", "sonnet")
    base = [exe, "-p", "--output-format", "text", "--model", cli_model]
    if os.name == "nt" and exe.lower().endswith((".cmd", ".bat")):
        return ["cmd", "/c", *base]
    return base


def _extract_json(text: str) -> dict[str, Any]:
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    if fence:
        text = fence.group(1).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError(f"No JSON object found in model output:\n{text}")
    return json.loads(text[start : end + 1])
