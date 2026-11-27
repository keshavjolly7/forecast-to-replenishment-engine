"""
copilot - the planner copilot.  PRINCIPLE: math decides, AI explains.

  tools.py     Python functions that read the existing result tables (or re-run the
               project's own simulation) and return numbers. ALL numbers come from here.
  grounding.py Checks that every number in an answer appears in tool output.
  llm.py       Optional LLM layer (tool calling) - needs a key YOU provide.
  agent.py     answer(question): picks LLM mode if a key is set, else deterministic mode.
  templates.py No-key mode: question routing + templated explanations from tool output.

The language model never calculates anything; it can only call tools and re-word
what they return. If it states a number the tools did not return, the grounding
check rejects the answer.
"""
import sys
from pathlib import Path

# The project's other scripts (config.py, policy.py, simulate.py) live one folder up.
_SRC = str(Path(__file__).resolve().parents[1])
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from .agent import answer  # noqa: E402,F401
