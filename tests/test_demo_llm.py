"""Offline tests for the public-demo AI mode: no network, fake keys only, the HTTP layer is mocked.

Covers: no key, key present, daily cap reached, per-session cap, cooldown, API error/timeout.
Tests that need the built result tables skip themselves when those are absent (a clean clone).
"""
import io
import json
import sys
import time
import urllib.error
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import demo_guard as dg  # noqa: E402
from copilot import agent, demo_llm, llm  # noqa: E402

SECRET = "fake-secret-abc"
HAVE_DATA = (ROOT / "outputs/tables/replenishment_plan.csv").exists() and (ROOT / "data/processed/weekly_sales.parquet").exists()
needs_data = pytest.mark.skipif(not HAVE_DATA, reason="result tables not built in this clone")


class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def reply(content=None, tool=None):
    msg = {"role": "assistant", "content": content}
    if tool:
        msg["tool_calls"] = [{"id": "c1", "type": "function", "function": {"name": tool, "arguments": "{}"}}]
    return FakeResp(json.dumps({"choices": [{"message": msg}]}).encode())


@pytest.fixture
def env(monkeypatch):
    for n in ("COPILOT_API_KEY", "COPILOT_MODEL", "DEMO_DAILY_LLM_CAP", "DEMO_SESSION_LLM_CAP", "DEMO_COOLDOWN_SECONDS"):
        monkeypatch.delenv(n, raising=False)
    monkeypatch.setattr(dg, "_GUARD", None)
    orig_post, orig_over = llm._post, llm._OVERRIDE
    yield
    llm._post, llm._OVERRIDE = orig_post, orig_over


def _install(guard, key=True):
    demo_llm.install(guard)
    if key:   # what Streamlit secrets would provide
        llm.set_config_override({"key": SECRET, "model": demo_llm.DEFAULT_MODEL, "provider": "openai", "base_url": demo_llm.GEMINI_BASE_URL})


def test_no_key_means_no_ai(env):
    g = dg.DemoGuard()
    _install(g, key=False)
    assert not demo_llm.ai_enabled()


def test_config_defaults_for_secrets_are_gemini_flash_lite(env, monkeypatch):
    monkeypatch.setattr(dg, "secret_source", lambda n: "secrets")
    monkeypatch.setattr(dg, "get_setting", lambda n: SECRET if n == "COPILOT_API_KEY" else None)
    conf = demo_llm.config_for_demo()
    assert conf["model"] == "gemini-3.5-flash-lite" and conf["provider"] == "openai"
    assert conf["base_url"] == "https://generativelanguage.googleapis.com/v1beta/openai"


def test_environment_key_does_not_get_gemini_defaults(env, monkeypatch):
    monkeypatch.setenv("COPILOT_API_KEY", SECRET)       # env path: model must still be set explicitly, as before
    assert demo_llm.config_for_demo() is None
    assert llm.config_from_env()[0] is None


def test_guarded_post_counts_and_stops_at_daily_cap(env, monkeypatch):
    g = dg.DemoGuard(daily_cap=2, cooldown_s=0)
    _install(g)
    calls = []
    monkeypatch.setattr("urllib.request.urlopen", lambda req, timeout=None: calls.append(timeout) or reply("hello"))
    for _ in range(2):
        assert demo_llm.guarded_post("http://x", {}, {}, SECRET)["choices"]
    with pytest.raises(llm.LLMError) as e:
        demo_llm.guarded_post("http://x", {}, {}, SECRET)
    assert str(e.value) == dg.MSG_DAILY and len(calls) == 2 and calls[0] == 30


def test_http_error_becomes_fixed_message(env, monkeypatch):
    _install(dg.DemoGuard(cooldown_s=0))

    def boom(req, timeout=None):
        raise urllib.error.HTTPError("http://x", 429, f"quota for {SECRET}", {}, io.BytesIO(f"raw body {SECRET}".encode()))
    monkeypatch.setattr("urllib.request.urlopen", boom)
    with pytest.raises(llm.LLMError) as e:
        demo_llm.guarded_post("http://x", {}, {}, SECRET)
    assert str(e.value) == dg.MSG_ERROR and SECRET not in str(e.value) and "429" not in str(e.value)


def test_timeout_becomes_fixed_message(env, monkeypatch):
    _install(dg.DemoGuard(cooldown_s=0))
    monkeypatch.setattr("urllib.request.urlopen", lambda req, timeout=None: (_ for _ in ()).throw(TimeoutError("timed out")))
    with pytest.raises(llm.LLMError) as e:
        demo_llm.guarded_post("http://x", {}, {}, SECRET)
    assert str(e.value) == dg.MSG_ERROR


def test_answer_for_demo_routes_by_limits(env):
    g = dg.DemoGuard(daily_cap=100, session_cap=1, cooldown_s=0)
    seen = []

    def fake(q, mode="auto", po_dir=None):
        seen.append(mode)
        return {"answer": "x", "notes": []}
    s = {}
    _install(g, key=False)
    demo_llm.answer_for_demo("q", s, g, fake)                  # no key -> plain auto (which resolves to no-key mode)
    assert seen == ["auto"] and "_llm_questions" not in s
    _install(g, key=True)
    demo_llm.answer_for_demo("q", s, g, fake)                  # key + allowed -> auto (AI mode)
    assert seen[-1] == "auto" and s["_llm_questions"] == 1
    res = demo_llm.answer_for_demo("q", s, g, fake)            # session cap reached -> forced no-key mode + message
    assert seen[-1] == "deterministic" and dg.MSG_SESSION in res["notes"]


@needs_data
def test_key_present_ai_mode_with_mock(env, monkeypatch):
    g = dg.DemoGuard(cooldown_s=0)
    _install(g)
    script = iter([reply(tool="headline_results"), reply("The statistical policy keeps more of the items in stock than the spreadsheet rule.")])
    monkeypatch.setattr("urllib.request.urlopen", lambda req, timeout=None: next(script))
    res = demo_llm.answer_for_demo("How do the two policies compare?", {}, g, agent.answer)
    assert res["mode"] == "llm" and res["grounding"]["ok"] and res["tool_calls"][0]["name"] == "headline_results"
    assert g.daily_used == 2


@needs_data
def test_api_error_falls_back_to_no_key_answer(env, monkeypatch):
    g = dg.DemoGuard(cooldown_s=0)
    _install(g)

    def boom(req, timeout=None):
        raise urllib.error.HTTPError("http://x", 503, f"overloaded {SECRET}", {}, io.BytesIO(b"raw"))
    monkeypatch.setattr("urllib.request.urlopen", boom)
    res = demo_llm.answer_for_demo("How do the two policies compare?", {}, g, agent.answer)
    assert res["mode"] == "deterministic (LLM fallback)" and res["grounding"]["ok"]
    notes = " ".join(res["notes"])
    assert dg.MSG_ERROR in notes and SECRET not in notes and "503" not in notes and "overloaded" not in notes


@needs_data
def test_daily_cap_reached_uses_no_key_mode_and_sends_nothing(env, monkeypatch):
    g = dg.DemoGuard(daily_cap=0, cooldown_s=0)
    _install(g)
    sent = []
    monkeypatch.setattr("urllib.request.urlopen", lambda req, timeout=None: sent.append(1))
    res = demo_llm.answer_for_demo("How do the two policies compare?", {}, g, agent.answer)
    assert res["mode"] == "deterministic" and dg.MSG_DAILY in res["notes"] and not sent


@needs_data
def test_cooldown_blocks_second_question(env, monkeypatch):
    g = dg.DemoGuard(cooldown_s=60)
    _install(g)
    script = iter([reply("The statistical policy keeps more of the items in stock than the spreadsheet rule.")] * 5)
    monkeypatch.setattr("urllib.request.urlopen", lambda req, timeout=None: next(script))
    s = {}
    demo_llm.answer_for_demo("How do the two policies compare?", s, g, agent.answer)
    res = demo_llm.answer_for_demo("How do the two policies compare?", s, g, agent.answer)
    assert res["mode"] == "deterministic" and dg.MSG_COOLDOWN in res["notes"]
