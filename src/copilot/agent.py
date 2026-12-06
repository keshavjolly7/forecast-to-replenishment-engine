"""
agent.py - answer(question): the single entry point used by the app and the tests.

Mode selection
  * LLM key configured (see llm.py)  -> LLM mode: the model calls tools and explains.
  * no key                           -> deterministic mode: templated answers (templates.py).
  mode="deterministic" forces the no-key path; mode="llm" requires a key.

Every answer, in both modes, passes the output guard (grounding.py) before it is shown.
In LLM mode, if the answer is blank/unusable or contains a number no tool returned, the model
gets ONE chance to rewrite; if it still fails, we fall back to the deterministic answer and
say so. An LLM or network error also falls back (with the reason). The deterministic answer is
guarded too: if it contained an untraceable number it is BLOCKED (replaced by a fixed,
number-free message) and the failing numbers are logged and listed in grounding["ungrounded"]
and notes.

Returns a dict: answer, mode, tool_calls, tool_outputs, grounding, notes.
"""
from __future__ import annotations

from . import llm, templates
from .grounding import check_grounding, guard
from .tools import call_tool


def _deterministic(question: str, po_dir=None) -> dict:
    plan = templates.route(question)
    calls, outputs = [], []
    stockout_skus: list[str] = []
    for name, args in plan:
        args = dict(args)
        if name == "draft_purchase_order":
            if args.get("skus") == "@stockout_risk":
                args["skus"] = stockout_skus
            if po_dir is not None:
                args["out_dir"] = str(po_dir)
        out = call_tool(name, args)
        if name == "list_at_risk_items" and "items" in out:
            stockout_skus = [i["sku"] for i in out["items"]]
        calls.append((name, {k: v for k, v in args.items() if k != "out_dir"}))
        outputs.append(out)
    text = templates.render(calls, outputs)
    return {"answer": text, "tool_calls": [{"name": n, "args": a} for n, a in calls], "tool_outputs": outputs}


def answer(question: str, mode: str = "auto", po_dir=None) -> dict:
    notes: list[str] = []
    conf, reason = llm.config_from_env()
    use_llm = (mode == "llm") or (mode == "auto" and conf is not None)
    if mode == "llm" and conf is None:
        notes.append(f"LLM mode requested but not available: {reason}")
        use_llm = False
    if mode == "auto" and conf is None:
        notes.append(f"No-key mode ({reason}).")

    if use_llm:
        sess = llm.LLMSession(conf, po_dir=po_dir)
        try:
            text = sess.ask(question)
            g = check_grounding(text, sess.outputs, question)
            if llm.is_unusable_answer(text):
                notes.append("First LLM answer was blank or unusable. Asked to rewrite.")
                text = sess.ask(llm.BLANK_REWRITE_PROMPT)
                g = check_grounding(text, sess.outputs, question)
            elif not g["ok"]:
                notes.append(f"First LLM answer had numbers not in tool output: {g['ungrounded']}. Asked to rewrite.")
                text = sess.ask("Some numbers in your answer were not returned by any tool: "
                                f"{g['ungrounded']}. Rewrite the answer using only numbers copied exactly from tool results. "
                                "If a number is not available, say so.")
                g = check_grounding(text, sess.outputs, question)
            if not llm.is_unusable_answer(text) and g["ok"]:
                return {"answer": text, "mode": "llm", "tool_calls": sess.calls, "tool_outputs": sess.outputs,
                        "grounding": {**g, "blocked": False}, "notes": notes}
            if llm.is_unusable_answer(text):
                notes.append("LLM answer was still blank or unusable; showing the deterministic answer instead.")
            else:
                notes.append(f"LLM answer still ungrounded ({g['ungrounded']}); showing the deterministic answer instead.")
        except llm.LLMError as e:
            notes.append(f"LLM call failed ({e}); showing the deterministic answer instead.")
        res = _deterministic(question, po_dir)
        mode_label = "deterministic (LLM fallback)"
    else:
        res = _deterministic(question, po_dir)
        mode_label = "deterministic"

    text, g = guard(res["answer"], res["tool_outputs"], question)
    if g["blocked"]:
        notes.append(f"Answer blocked: numbers not in tool output: {g['ungrounded']}")
    return {**res, "answer": text, "mode": mode_label, "grounding": g, "notes": notes}
