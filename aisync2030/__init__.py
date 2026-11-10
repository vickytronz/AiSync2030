# -*- coding: utf-8 -*-
"""AiSync2030 — Realtime AI & Tech Intelligence Agent."""
from .config import AGENT_NAME, AGENT_VERSION, AGENT_TAGLINE

__version__ = AGENT_VERSION
__all__ = ["AGENT_NAME", "AGENT_VERSION", "AGENT_TAGLINE", "run"]


def run(*args, **kwargs):
    from .agent import run as _run
    return _run(*args, **kwargs)
