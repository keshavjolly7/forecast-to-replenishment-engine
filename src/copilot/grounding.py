"""
grounding.py - the number-grounding check.

Rule: every number in a copilot answer must also appear in the output of a tool
the copilot called for that answer. This is how we catch an LLM that "helpfully"
computes, rounds differently, or invents a figure.

How matching works (strict on purpose):
  * Numbers are pulled out of the answer text and out of all tool outputs
    (including numbers inside tool strings) with the SAME extractor.
  * Fixed method names such as "4-week moving average" (labels, not claims), SKU ids
    (FOODS_3_090), ISO dates (2016-05-14) and list markers ("1.") are removed
    first. A date counts as grounded if that exact date string is in a tool output.
  * An integer in the answer (e.g. 14) must equal a tool number exactly.
  * A decimal in the answer (e.g. 96.9) must equal some tool number rounded to the
    same number of decimals. So "34.9" is accepted for a tool value of 34.87, but
    "35" is not (that is a different number, so the model must copy what the tool says).
  * Signs are ignored ("-8.8%" and "8.8% lower" both match 8.8).

Known limits (written down so nobody overclaims): numbers spelled out as words
("five") are not checked, and a model could still pair a real number with the wrong
label. The check proves no number was invented or computed outside the tools.
"""
from __future__ import annotations

import json
import re

SKU_RE = re.compile(r"FOODS_\d_\d{3}")
DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
LIST_MARK_RE = re.compile(r"(?m)^\s*(?:\d+[.)]|[-*+])\s+")
# optional sign/currency, digits with optional thousands commas, optional decimals, optional %
NUM_RE = re.compile(r"(?<![\w.])[-−]?\$?(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?%?(?![A-Za-z_])")


# Fixed method NAMES that contain a digit. They are labels, not numeric claims, so they are
# removed before checking. (Anything else, e.g. "a 3-week cover", is still checked.)
LABELS = ("4-week moving average", "4-week average", "13-week moving average", "4-week MA", "13-week MA")


def _clean(text: str) -> tuple[str, list[str]]:
    for lab in LABELS:
        text = re.sub(re.escape(lab), " moving average ", text, flags=re.IGNORECASE)
    dates = DATE_RE.findall(text)
    text = DATE_RE.sub(" ", text)
    text = SKU_RE.sub(" ", text)
    text = LIST_MARK_RE.sub(" ", text)
    return text, dates


def extract_numbers(text: str) -> list[tuple[str, float, int]]:
    """Return (token, abs value, decimals) for each number in text."""
    text, _ = _clean(str(text))
    out = []
    for m in NUM_RE.finditer(text):
        whole = m.group(1).replace(",", "")
        frac = (m.group(2) or "")
        val = float(whole + frac)
        out.append((m.group(0).strip(), val, len(frac) - 1 if frac else 0))
    return out


def _walk(obj, nums: list, texts: list):
    if isinstance(obj, bool) or obj is None:
        return
    if isinstance(obj, (int, float)):
        nums.append(abs(float(obj)))
    elif isinstance(obj, str):
        texts.append(obj)
        for _, v, _ in extract_numbers(obj):
            nums.append(v)
    elif isinstance(obj, dict):
        for v in obj.values():
            _walk(v, nums, texts)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            _walk(v, nums, texts)


def tool_numbers(tool_outputs: list) -> tuple[list[float], str]:
    nums, texts = [], []
    for o in tool_outputs:
        _walk(o, nums, texts)
    blob = json.dumps(tool_outputs, default=str)
    return nums, blob


def check_grounding(answer: str, tool_outputs: list) -> dict:
    """Return {ok, checked, ungrounded:[tokens]}. No tool outputs + any number = not ok."""
    nums, blob = tool_numbers(tool_outputs)
    _, dates = _clean(answer)
    bad = []
    for d in dates:
        if d not in blob:
            bad.append(d)
    tokens = extract_numbers(answer)
    for tok, val, dec in tokens:
        if dec == 0:
            ok = any(abs(v - val) < 1e-9 for v in nums)
        else:
            ok = any(abs(round(v, dec) - val) < 1e-9 for v in nums)
        if not ok:
            bad.append(tok)
    return {"ok": not bad, "checked": len(tokens) + len(dates), "ungrounded": bad}
