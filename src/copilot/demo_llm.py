"""demo_llm.py - the public-demo wrapper around the copilot's optional LLM mode.

What it adds, and nothing else (no tool, number, grounding rule or prompt is changed):
  * the key can come from Streamlit secrets (see demo_guard.py); with no key the app is in no-key mode;
  * every model request is counted against a daily cap shared by all visitors, sent once (no retries)
    with a 30 s timeout, and stopped after 75 s per question;
  * any cap, timeout or API error becomes a fixed, key-free message and the deterministic answer is shown.

Offline-tested with a mocked HTTP client in tests/test_demo_llm.py.
"""
from __future__ import annotations

import json
import sys
import threading
import time
import urllib.request

import demo_guard
from copilot import llm

DEFAULT_MODEL = "gemini-3.5-flash-lite"
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai"
REQUEST_TIMEOUT_S = 30
QUESTION_BUDGET_S = 75

_tl = threading.local()
_guard_ref: list = [None]


def config_for_demo() -> dict | None:
    """Config from Streamlit secrets (Gemini defaults). None -> fall back to the environment path or no-key mode."""
    if demo_guard.secret_source("COPILOT_API_KEY") != "secrets":
        return None
    key = demo_guard.get_setting("COPILOT_API_KEY")
    if not key:
        return None
    return {
        "key": key,
        "model": demo_guard.get_setting("COPILOT_MODEL") or DEFAULT_MODEL,
        "provider": "openai",
        "base_url": (demo_guard.get_setting("COPILOT_BASE_URL") or GEMINI_BASE_URL).rstrip("/"),
    }


def guarded_post(url: str, headers: dict, payload: dict, key: str, timeout: int = 90) -> dict:
    """Drop-in for llm._post: one attempt, counted, never raises provider text."""
    guard = _guard_ref[0]
    if guard is None or not guard.take_request():
        raise llm.LLMError(demo_guard.MSG_DAILY)
    deadline = getattr(_tl, "deadline", None)
    if deadline is not None and time.time() > deadline:
        raise llm.LLMError(demo_guard.MSG_ERROR)
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_S) as resp:
            return json.loads(resp.read().decode())
    except Exception as e:  # network, timeout, HTTP status, bad JSON
        print(f"[demo] model request failed: {type(e).__name__}", file=sys.stderr)   # class only, never text or key
        raise llm.LLMError(demo_guard.MSG_ERROR) from None


def install(guard: "demo_guard.DemoGuard") -> None:
    """Route all LLM requests through guarded_post and apply the Streamlit-secrets config (idempotent)."""
    _guard_ref[0] = guard
    llm._post = guarded_post
    llm.set_config_override(config_for_demo())


def ai_enabled() -> bool:
    conf, _ = llm.config_from_env()
    return conf is not None


def answer_for_demo(question: str, session: dict, guard: "demo_guard.DemoGuard", copilot_answer) -> dict:
    """Ask the copilot. Uses the model only when a key exists AND no limit is hit; otherwise no-key mode."""
    if not ai_enabled():
        return copilot_answer(question)
    ok, msg = guard.check_question(session)
    if not ok:
        res = copilot_answer(question, mode="deterministic")
        res["notes"] = list(res.get("notes", [])) + [msg]
        return res
    guard.begin_question(session)
    _tl.deadline = time.time() + QUESTION_BUDGET_S
    try:
        return copilot_answer(question)
    finally:
        _tl.deadline = None
