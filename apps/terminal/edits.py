"""Moved to skeleton/core/edits.py so skeleton apps need not import from apps/ (fix 5). Re-exported here so the
terminal agent (apps/terminal/agent.py) keeps working unchanged."""
from __future__ import annotations

from skeleton.core.edits import Edit, EditError, apply_edit, parse_edits, plan, unified

__all__ = ["Edit", "EditError", "apply_edit", "parse_edits", "plan", "unified"]
