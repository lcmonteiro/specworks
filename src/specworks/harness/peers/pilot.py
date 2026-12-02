"""
The peer ``pilot``: the ``specworks-pilot`` skill, saying where the project stands and handing over the next step.
"""

from __future__ import annotations

from chatinho import connector

from specworks.harness.peers.base import SkillPeer


@connector("pilot")
class PilotPeer(SkillPeer):
    """
    The ``specworks-pilot`` skill as a chat peer. Implements REQ-HARNESS-001, REQ-HARNESS-014.
    """
