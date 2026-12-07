# -*- coding: utf-8 -*-
"""BOT RADAR — Realtime Global Tech & 3D, VFX & Tech Intelligence Agent."""
from .config import AGENT_NAME, AGENT_VERSION, AGENT_TAGLINE

__version__ = AGENT_VERSION
__all__ = ["AGENT_NAME", "AGENT_VERSION", "AGENT_TAGLINE", "run"]


def run(*args, **kwargs):
    from .agent import run as _run
    return _run(*args, **kwargs)
