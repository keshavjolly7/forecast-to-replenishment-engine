"""
grounding.py - the output guard (number-grounding check) for every copilot answer.

Rule: every number in a copilot answer must trace back to the output of a tool the copilot
called for that answer. If any number does not, the answer is BLOCKED (agent.py): in no-key
mode the user sees a fixed, number-free message instead; in LLM mode the model gets one
rewrite, then the guarded no-key answer is shown. Failing numbers are logged (logger
"copilot.guard") and listed in the result.

What is extracted as a number (extract_numbers):
  * integers, decimals, thousands separators (1,795), explicit signs (-8.8, "−8.8", +0.7),
    currency ($34.87), percentages (96.9%, "12 percent", "12 pct"), K/M suffixes
    ($3.49K, 12M), and both ends of a range ("1-3 weeks" -> 1 and 3).
  * a number glued to letters is still extracted and checked ("12x", "7pts").
    Digits inside words or identifiers (M5, CA_1) are not numbers.

How a number is matched against that answer's tool numbers (documented tolerance):
  * Plain integer (no %, no K/M), e.g. 14 or 1,795: must equal a tool number exactly.
    "35" is NOT accepted for a tool value of 34.87.
  * Decimal, e.g. 96.9: must be within half a unit of its last shown digit of a tool number
    (|tool - shown| <= 0.5 x 10^-decimals). 34.9 matches 34.87 (display rounding); 34.8 does not.
  * Percentage: may also match a tool FRACTION x 100 under the same rule (95.4% matches 0.9537).
  * K / M suffix: compared with tool value / 1,000 or / 1,000,000 under the same rule
    ($3.49K matches 3485.19; $3K matches 3485.19 because "3K" itself says it is rounded).
  * Sign: a number written without a sign matches either sign (direction is often in words:
    "8.8% lower"). A number written WITH an explicit sign must match a tool number of the
    same sign: "+8.8%" is blocked when the tool says -8.8.

Whitelisted (not data claims), and reported so it stays visible:
  * fixed method names containing a digit ("4-week moving average", "13-week MA");
  * list markers at the start of a line ("1.", "2)");
  * SKU ids (FOODS_3_090) and ISO dates (2016-05-14) are not numbers, but each must appear in
    a tool output or in the user's question, or the answer fails;
  * numbers the user typed in the question may be echoed back. They are listed as "echoed",
    never counted as grounded by a tool. Limit: a number the user asserts can be repeated.

Known limits: numbers spelled out as words ("twelve") are not checked, and a real number
paired with the wrong label, or a wrong conclusion, would pass. The guard checks numbers,
not reasoning.
"""
from __future__ import annotations

import json
import logging
import re

log = logging.getLogger("copilot.guard")

SKU_RE = re.compile(r"\b[A-Z]+_\d+_\d{3}\b")
DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
LIST_MARK_RE = re.compile(r"(?m)^\s*(?:\d+[.)]|[-*+])\s+")
NUM_RE = re.compile(
    r"(?<![\w.])"                                  # not inside a word, id or longer number
    r"(?P<sign>[-−+])?(?P<cur>\$)?"
    r"(?P<int>\d{1,3}(?:,\d{3})+|\d+)(?P<frac>\.\d+)?"
    r"(?P<suf>\s?(?:%|percent\b|pct\b|[KkMm](?![A-Za-z])))?"
)
LABELS = ("4-week moving average", "4-week average", "13-week moving average", "4-week MA", "13-week MA")
EPS = 1e-9

BLOCKED_MESSAGE = (
    "**Answer blocked by the number check.** It contained numbers that no tool returned, so it is "
    "not shown. The tool calls and their raw output are listed below; please rephrase the question "
    "or use one of the example questions."
)


def _clean(text: str) -> tuple[str, list[str], list[str]]:
    text = str(text)
    for lab in LABELS:
        text = re.sub(re.escape(lab), " moving average ", text, flags=re.IGNORECASE)
    dates = DATE_RE.findall(text)
    text = DATE_RE.sub(" ", text)
    skus = SKU_RE.findall(text)
    text = SKU_RE.sub(" ", text)
    text = LIST_MARK_RE.sub(" ", text)
    return text, dates, skus


def extract_numbers(text: str) -> list[dict]:
    """Every numeric claim in text: token, value (>= 0), decimals shown, scale, pct, sign (+1/-1/0=none)."""
    text, _, _ = _clean(text)
    out = []
    for m in NUM_RE.finditer(text):
        frac = m.group("frac") or ""
        suf = (m.group("suf") or "").strip().lower()
        s = m.group("sign")
        out.append({
            "token": m.group(0).strip(),
            "value": float(m.group("int").replace(",", "") + frac),
            "decimals": len(frac) - 1 if frac else 0,
            "scale": 1_000 if suf == "k" else 1_000_000 if suf == "m" else 1,
            "pct": suf in ("%", "percent", "pct"),
            "sign": 0 if s is None else (1 if s == "+" else -1),
        })
    return out


def _walk(obj, vals: list):
    """Collect signed tool numbers."""
    if isinstance(obj, bool) or obj is None:
        return
    if isinstance(obj, (int, float)):
        vals.append(float(obj))
    elif isinstance(obj, str):
        for n in extract_numbers(obj):
            vals.append((-1 if n["sign"] < 0 else 1) * n["value"] * n["scale"])
    elif isinstance(obj, dict):
        for v in obj.values():
            _walk(v, vals)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            _walk(v, vals)


def tool_numbers(tool_outputs: list) -> tuple[list[float], str]:
    vals: list[float] = []
    for o in tool_outputs:
        _walk(o, vals)
    return vals, json.dumps(tool_outputs, default=str)


def _matches(n: dict, signed_vals: list[float]) -> bool:
    val, dec, scale = n["value"], n["decimals"], n["scale"]
    tol = EPS if (dec == 0 and scale == 1) else 0.5 * 10 ** (-dec) + EPS
    for v in signed_vals:
        if n["sign"] and v != 0 and (v > 0) != (n["sign"] > 0):
            continue                                   # explicit sign must agree
        a = abs(v)
        targets = [a / scale] + ([a * 100 / scale] if n["pct"] else [])
        if any(abs(t - val) <= tol for t in targets):
            return True
    return False


def check_grounding(answer: str, tool_outputs: list, question: str = "") -> dict:
    """Return {ok, checked (numbers), ids_checked (SKUs + dates), grounded (numbers and ids found in
    tool output), ungrounded:[tokens], echoed:[tokens taken from the question]}."""
    tool_vals, blob = tool_numbers(tool_outputs)
    question = question or ""
    q_vals = [n["value"] * n["scale"] for n in extract_numbers(question)]
    _, dates, skus = _clean(answer)
    bad, echoed, grounded = [], [], 0
    for ident in dates + skus:                         # ids must exist in a tool output or the question
        if ident in blob:
            grounded += 1
        elif ident in question:
            echoed.append(ident)
        else:
            bad.append(ident)
    nums = extract_numbers(answer)
    for n in nums:
        if _matches(n, tool_vals):
            grounded += 1
        elif _matches({**n, "sign": 0}, q_vals):
            echoed.append(n["token"])
        else:
            bad.append(n["token"])
    if bad:
        log.warning("number check failed; not in tool output: %s", bad)
    return {"ok": not bad, "checked": len(nums), "ids_checked": len(dates) + len(skus),
            "grounded": grounded, "ungrounded": bad, "echoed": echoed}


def guard(answer: str, tool_outputs: list, question: str = "") -> tuple[str, dict]:
    """Return (text to show, result). A failing answer becomes BLOCKED_MESSAGE (no numbers)."""
    g = check_grounding(answer, tool_outputs, question)
    if g["ok"]:
        return answer, {**g, "blocked": False}
    return BLOCKED_MESSAGE, {**g, "blocked": True}
