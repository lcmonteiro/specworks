"""
The harness session: the user, one skill peer per packaged skill, the git backend, the workspaces and their commands.
"""

from __future__ import annotations

import sys
from collections.abc import Mapping
from typing import Any

from chatinho import ChatSession, WorkspaceCommand
from langchain_core.language_models import BaseChatModel

from specworks.core.workspace import Workspace
from specworks.harness.backend import GitBackend
from specworks.harness.model import models_from_env
from specworks.harness.peers import PEERS, worktree_peers
from specworks.harness.router import HarnessRouter, router_endpoint
from specworks.harness.workspaces import MergeCommand, SpecworksWorktrees


# @req REQ-HARNESS-001
# @req REQ-HARNESS-002
# @req REQ-HARNESS-006
# @req REQ-HARNESS-014
# @req REQ-HARNESS-015
# @req REQ-CLI-022
def build_harness(ws: Workspace, model: BaseChatModel, *, models: Mapping[str, BaseChatModel] | None = None, frontend: Any = None) -> ChatSession:
    """
    The harness session, with an empty conversation and nothing said for the user; ``frontend=None`` builds the terminal.

    ``model`` is the router's, and any peer's that ``models`` (peer name -> chat model) does not name.

    Implements REQ-HARNESS-001, REQ-HARNESS-002, REQ-HARNESS-006, REQ-HARNESS-014, REQ-HARNESS-015, REQ-CLI-022.
    """
    models = models or {}
    module = ws.current
    names = [cls.name for cls in PEERS]
    provider = SpecworksWorktrees(ws, worktree_peers(PEERS))
    backend = GitBackend(ws, module)
    endpoint, headers = router_endpoint(model)  # the router asks the default model, with the peers' key and headers
    if frontend is None:
        from chatinho.frontends.chat import ChatFrontend  # the terminal: only when one is opened

        frontend = ChatFrontend(title="specworks harness", name="me", welcome_message=f"Peers: {', '.join(names)}. Ask one with @<peer> <text>, or just type and the best-fitting peer answers.")
    return ChatSession(
        connectors=[cls(models.get(cls.name, model), names) for cls in PEERS],  # each peer on its own phase's model
        commands=[WorkspaceCommand(provider), MergeCommand(provider, backend)],
        workspaces=provider,
        frontend=frontend,
        backend=backend,
        router=HarnessRouter(endpoint, headers=headers),
    )


# @req REQ-CLI-022
def run_harness(ws: Workspace) -> None:
    """
    Read the models (``models_from_env()``, before anything opens), say the deprecation on stderr, then build and run the harness.

    Implements REQ-CLI-022.
    """
    models = models_from_env([cls.name for cls in PEERS], root=ws.root)
    if models.warning is not None:
        print(f"warning: {models.warning}", file=sys.stderr)  # before the terminal takes the screen
    build_harness(ws, models.default, models=models.peers).run()
