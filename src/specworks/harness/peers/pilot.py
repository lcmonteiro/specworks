"""
The peer ``pilot``: the ``specworks-pilot`` skill, saying where the project stands, recommending the next step and handing it over.
"""

from __future__ import annotations

from chatinho import connector

from specworks.harness.peers.base import SkillPeer


@connector("pilot")
class PilotPeer(SkillPeer):
    """
    The ``specworks-pilot`` skill as a chat peer, and the router's fallback peer. Implements REQ-HARNESS-001, REQ-HARNESS-014.
    """
