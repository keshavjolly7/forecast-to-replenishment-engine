"""
llm.py - the OPTIONAL language-model layer (tool calling). Needs a key YOU provide.

Configuration (environment variables, or a git-ignored .env file in the project root;
only these names are ever read, so no other key on your machine is touched):

  COPILOT_API_KEY    your key (required to turn LLM mode on)
  COPILOT_MODEL      a model name your provider offers (required; we do not guess one)
  COPILOT_PROVIDER   "openai" (default; any OpenAI-compatible chat-completions API)
                     or "anthropic"
  COPILOT_BASE_URL   optional; default https://api.openai.com/v1 or https://api.anthropic.com

The model's job is narrow: choose which tool to call, then explain the tool output in plain
English. It is told never to calculate or estimate. Whatever it writes then goes through the
number-grounding check (grounding.py) before anyone sees it as "grounded".

Uses only the Python standard library (urllib), so no extra install is needed.
The key is sent only in the request header and is never printed or logged.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

import config as cfg
from .tools import TOOL_SPECS, call_tool

ENV_NAMES = ("COPILOT_API_KEY", "COPILOT_MODEL", "COPILOT_PROVIDER", "COPILOT_BASE_URL")
MAX_TOOL_ROUNDS = 5

SYSTEM_PROMPT = """You are the planner copilot for an inventory replenishment engine (store CA_1, 150 food SKUs, weekly).
STRICT RULES:
1. You do not calculate. Every number you state must be copied exactly from a tool result you received in this conversation. Never add, subtract, average, convert, round differently, or estimate.
2. If a difference or total is needed, use the field the tool already provides. If no tool provides it, say you do not have it.
3. Always call a tool before answering a question about items, orders, forecasts, policies, or scenarios. Do not answer from memory.
4. If the tools cannot answer (or return an error), say so plainly and suggest what you can answer. Do not guess.
5. Be concise and plain-English, written for a planner. Keep SKU ids as given. Mention assumptions (for example the cost is a proxy) when they matter.
6. Purchase orders are drafts for the planner to approve; never say an order was sent."""


class LLMError(RuntimeError):
    pass


def _read_env_file() -> dict:
    out = {}
    path = Path(cfg.ROOT) / ".env"
    if path.exists():
        for line in path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            if k in ENV_NAMES:
                out[k] = v.strip().strip('"').strip("'")
    return out


def config_from_env() -> tuple[dict | None, str]:
    """Return (config, reason). config is None when LLM mode is off; reason says why."""
    file_vals = _read_env_file()
    get = lambda k: os.environ.get(k) or file_vals.get(k)  # real env wins over .env
    key = get("COPILOT_API_KEY")
    if not key:
        return None, "COPILOT_API_KEY is not set"
    model = get("COPILOT_MODEL")
    if not model:
        return None, "COPILOT_MODEL is not set (set it to a model name your provider offers)"
    provider = (get("COPILOT_PROVIDER") or "openai").lower()
    if provider not in ("openai", "anthropic"):
        return None, f"COPILOT_PROVIDER must be 'openai' or 'anthropic' (got '{provider}')"
    base = get("COPILOT_BASE_URL") or ("https://api.anthropic.com" if provider == "anthropic" else "https://api.openai.com/v1")
    return {"key": key, "model": model, "provider": provider, "base_url": base.rstrip("/")}, "ok"


def _post(url: str, headers: dict, payload: dict, key: str, timeout: int = 90) -> dict:
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")[:300].replace(key, "***")
        raise LLMError(f"HTTP {e.code} from provider: {body}") from None
    except Exception as e:  # network, timeout, bad JSON
        raise LLMError(f"{type(e).__name__}: {str(e).replace(key, '***')[:200]}") from None


class LLMSession:
    """One conversation. ask() runs the tool-calling loop and returns the final text.
    self.calls / self.outputs record every tool call so the answer can be audited."""

    def __init__(self, conf: dict, po_dir=None):
        self.conf, self.po_dir = conf, po_dir
        self.calls: list[dict] = []
        self.outputs: list[dict] = []
        self.messages: list[dict] = []
        if conf["provider"] == "openai":
            self.messages.append({"role": "system", "content": SYSTEM_PROMPT})

    # ---- shared
    def _run_tool(self, name: str, args: dict) -> dict:
        if name == "draft_purchase_order" and self.po_dir is not None:
            args = {**args, "out_dir": str(self.po_dir)}
        out = call_tool(name, args)
        self.calls.append({"name": name, "args": {k: v for k, v in args.items() if k != "out_dir"}})
        self.outputs.append(out)
        return out

    def ask(self, text: str) -> str:
        self.messages.append({"role": "user", "content": text})
        return self._loop_openai() if self.conf["provider"] == "openai" else self._loop_anthropic()

    # ---- OpenAI-compatible
    def _loop_openai(self) -> str:
        c = self.conf
        tools = [{"type": "function", "function": s} for s in TOOL_SPECS]
        for _ in range(MAX_TOOL_ROUNDS):
            resp = _post(f"{c['base_url']}/chat/completions",
                         {"Content-Type": "application/json", "Authorization": f"Bearer {c['key']}"},
                         {"model": c["model"], "messages": self.messages, "tools": tools,
                          "tool_choice": "auto", "temperature": 0}, c["key"])
            try:
                msg = resp["choices"][0]["message"]
            except (KeyError, IndexError):
                raise LLMError("unexpected response shape from provider")
            self.messages.append(msg)
            tcs = msg.get("tool_calls") or []
            if not tcs:
                return (msg.get("content") or "").strip()
            for tc in tcs:
                try:
                    args = json.loads(tc["function"].get("arguments") or "{}")
                except json.JSONDecodeError:
                    args = {}
                out = self._run_tool(tc["function"]["name"], args)
                self.messages.append({"role": "tool", "tool_call_id": tc["id"], "content": json.dumps(out, default=str)})
        raise LLMError("too many tool-calling rounds")

    # ---- Anthropic
    def _loop_anthropic(self) -> str:
        c = self.conf
        tools = [{"name": s["name"], "description": s["description"], "input_schema": s["parameters"]} for s in TOOL_SPECS]
        for _ in range(MAX_TOOL_ROUNDS):
            resp = _post(f"{c['base_url']}/v1/messages",
                         {"Content-Type": "application/json", "x-api-key": c["key"], "anthropic-version": "2023-06-01"},
                         {"model": c["model"], "max_tokens": 1500, "system": SYSTEM_PROMPT,
                          "messages": self.messages, "tools": tools, "temperature": 0}, c["key"])
            blocks = resp.get("content")
            if blocks is None:
                raise LLMError("unexpected response shape from provider")
            self.messages.append({"role": "assistant", "content": blocks})
            uses = [b for b in blocks if b.get("type") == "tool_use"]
            if not uses:
                return "".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()
            results = []
            for u in uses:
                out = self._run_tool(u["name"], u.get("input") or {})
                results.append({"type": "tool_result", "tool_use_id": u["id"], "content": json.dumps(out, default=str)})
            self.messages.append({"role": "user", "content": results})
        raise LLMError("too many tool-calling rounds")
