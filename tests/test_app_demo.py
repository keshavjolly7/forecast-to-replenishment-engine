"""End-to-end app tests (Streamlit AppTest): no key, key present, daily cap, API error. HTTP mocked, fake keys only.
Skipped in a clone that has no built result tables."""
import io
import json
import sys
import urllib.error
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
pytest.importorskip("streamlit")
if not (ROOT / "outputs/tables/replenishment_plan.csv").exists() or not (ROOT / "data/processed/weekly_sales.parquet").exists():
    pytest.skip("result tables not built in this clone", allow_module_level=True)

from streamlit.testing.v1 import AppTest  # noqa: E402

import demo_guard as dg  # noqa: E402
from copilot import llm  # noqa: E402

APP = str(ROOT / "app.py")
SECRET = "fake-secret-abc"
Q = "How do the two policies compare?"


class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _reply(content=None, tool=None):
    msg = {"role": "assistant", "content": content}
    if tool:
        msg["tool_calls"] = [{"id": "c1", "type": "function", "function": {"name": tool, "arguments": "{}"}}]
    return FakeResp(json.dumps({"choices": [{"message": msg}]}).encode())


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    for n in ("COPILOT_API_KEY", "COPILOT_MODEL", "GEMINI_API_KEY", "GOOGLE_API_KEY", "DEMO_DAILY_LLM_CAP", "DEMO_SESSION_LLM_CAP", "DEMO_COOLDOWN_SECONDS"):
        monkeypatch.delenv(n, raising=False)
    monkeypatch.setattr(dg, "_GUARD", None)
    orig = llm._post, llm._OVERRIDE
    yield
    llm._post, llm._OVERRIDE = orig


def _texts(at):
    return "\n".join(str(x.value) for coll in (at.markdown, at.info, at.warning, at.caption, at.success, at.error) for x in coll)


def _run(secret=None, question=Q):
    at = AppTest.from_file(APP, default_timeout=120)
    if secret:
        at.secrets["COPILOT_API_KEY"] = secret
    at.run()
    at.text_input[0].set_value(question)
    next(b for b in at.button if b.label == "Ask").click()
    at.run()
    return at


def test_results_tab_loads_with_no_key_and_says_so():
    at = AppTest.from_file(APP, default_timeout=120).run()
    assert not at.exception
    assert "running without the AI model" in _texts(at)
    assert at.metric                      # the Results tab shows its headline numbers


def test_no_key_copilot_answers_and_is_grounded():
    at = _run()
    assert not at.exception
    txt = _texts(at)
    assert "Number check passed" in txt and "running without the AI model" in txt


def test_key_present_shows_ai_note_and_uses_model(monkeypatch):
    script = iter([_reply(tool="headline_results"), _reply("The statistical policy keeps more of the items in stock than the spreadsheet rule.")])
    seen = []
    monkeypatch.setattr("urllib.request.urlopen", lambda req, timeout=None: (seen.append(req.get_header("Authorization")), next(script))[1])
    at = _run(secret=SECRET)
    assert not at.exception
    txt = _texts(at)
    assert "AI mode is on" in txt and "gemini-3.5-flash-lite" in txt and "do not enter confidential data" in txt
    assert "may use what you type" in txt and "slow" in txt
    assert seen and seen[0] == f"Bearer {SECRET}" and SECRET not in txt
    assert "Number check passed" in txt


def test_api_error_falls_back_with_no_raw_text(monkeypatch):
    def boom(req, timeout=None):
        raise urllib.error.HTTPError("http://x", 503, f"overloaded {SECRET}", {}, io.BytesIO(b"raw body"))
    monkeypatch.setattr("urllib.request.urlopen", boom)
    at = _run(secret=SECRET)
    assert not at.exception
    txt = _texts(at)
    assert dg.MSG_ERROR in txt and "Number check passed" in txt
    assert "overloaded" not in txt and "503" not in txt and SECRET not in txt


def test_daily_cap_reached_falls_back_and_sends_nothing(monkeypatch):
    sent = []
    monkeypatch.setattr("urllib.request.urlopen", lambda req, timeout=None: sent.append(1))
    monkeypatch.setenv("DEMO_DAILY_LLM_CAP", "0")
    at = _run(secret=SECRET)
    assert not at.exception and not sent
    txt = _texts(at)
    assert dg.MSG_DAILY in txt and "Number check passed" in txt
