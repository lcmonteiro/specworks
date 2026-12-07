"""
Workspace: a top-level project and the modules (sub-projects) linked to it.

Like git submodules, the parent lists each module explicitly in its config
(``modules: {name: path}``) and every module is a complete project with its
own config. Commands act on the *current* module, the one
nearest to the working directory, but see the whole tree:

- every module, like the top level, keeps its config in
  ``.specworks/config.yml`` and its changes in ``.specworks/changes/``;
- context is inherited: top-level context first, then each module down to the
  current one;
- capabilities and changes of other modules are addressed as ``module:name``,
  where nested modules are joined with ``/`` (``billing/tax:rates``).
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from specworks.core.config import Capability, Config, ConfigError, find_config, find_root, load_config, old_config_in, old_layout_error
from specworks.core.errors import SpecworksError

SEP = ":"
ARCHITECTURE_FILE = "architecture.md"  # a module's architecture, in its docs folder


# @req REQ-PROJ-004
def capability_prefix(module_name: str, name: str, prefix: str = "") -> str:
    """
    The ID prefix (REQ-<prefix>-NNN) of a capability: its own ``prefix:``, else its module path and name in upper case.

    ``billing/tax`` + ``rates`` -> ``BILLING-TAX-RATES``.
    """
    return prefix or "-".join([*module_name.split("/"), name] if module_name else [name]).upper()


@dataclass
class Module:
    name: str  # "" for the top level, "billing" or "billing/tax" below it
    config: Config
    parent: Module | None = None
    children: list[Module] = field(default_factory=list)

    @property
    def root(self) -> Path:
        return self.config.root

    # @req REQ-PROJ-029
    @property
    def docs_path(self) -> Path:
        """
        The module's docs folder, ``<root>/<docs_dir>``, shared with a capability on ``.``.
        """
        return self.root / self.config.docs_dir

    # @req REQ-PROJ-029
    @property
    def architecture_path(self) -> Path:
        """
        The module's architecture, ``<docs folder>/architecture.md``.
        """
        return self.docs_path / ARCHITECTURE_FILE

    @property
    def label(self) -> str:
        return self.name or "(top)"

    def qualify(self, item: str) -> str:
        return f"{self.name}{SEP}{item}" if self.name else item

    def lineage(self) -> list[Module]:
        """
        Modules from the top level down to this one.
        """
        chain: list[Module] = []
        node: Module | None = self
        while node is not None:
            chain.append(node)
            node = node.parent
        return chain[::-1]

    def walk(self) -> Iterator[Module]:
        yield self
        for child in self.children:
            yield from child.walk()


@dataclass
class MissingModule:
    """
    A module listed by its parent whose folder has no config (e.g. a submodule not checked out).
    """

    name: str
    path: Path


@dataclass
class Workspace:
    top: Module
    current: Module
    missing: list[MissingModule] = field(default_factory=list)

    @property
    def root(self) -> Path:
        return self.top.root

    def rel(self, path: Path) -> str:
        """
        Path relative to the workspace root, the base for every path the CLI prints.
        """
        return path.resolve().relative_to(self.root).as_posix() or "."

    def modules(self) -> list[Module]:
        return list(self.top.walk())

    def module(self, name: str) -> Module:
        for mod in self.modules():
            if mod.name == name:
                return mod
        known = ", ".join(m.name for m in self.modules() if m.name) or "none"
        raise ConfigError(f"unknown module '{name}' (known modules: {known})")

    def split(self, ref: str) -> tuple[Module | None, str]:
        """
        ``billing:add-x`` -> (billing module, "add-x"); ``add-x`` -> (None, "add-x").
        """
        if SEP in ref:
            module_name, _, item = ref.rpartition(SEP)
            return self.module(module_name), item
        return None, ref

    # @req REQ-PROJ-007
    def context_chain(self, module: Module | None = None) -> list[dict]:
        """
        Inherited context, top level first. A module adds to its parents' context; it cannot drop it.
        """
        return [
            {"module": m.label, "context": m.config.context.strip()}
            for m in (module or self.current).lineage()
            if m.config.context.strip()
        ]

    def merged_context(self, module: Module | None = None) -> str:
        chain = self.context_chain(module)
        if len(chain) == 1:
            return chain[0]["context"]
        return "\n\n".join(f"[{item['module']}]\n{item['context']}" for item in chain)

    # @req REQ-PROJ-007
    def commands(self, module: Module | None = None) -> dict[str, str]:
        """
        Commands for a module: the top level's, overridden key by key down to the module.
        """
        merged: dict[str, str] = {}
        for node in (module or self.current).lineage():
            merged.update(node.config.commands)
        return merged

    def owner(self, path: Path) -> Module:
        """
        The innermost module whose folder holds ``path`` (a path inside the workspace).
        """
        return max((m for m in self.modules() if path.is_relative_to(m.root)), key=lambda m: len(m.root.parts))

    def capabilities(self) -> list[tuple[Module, Capability]]:
        return [(m, cap) for m in self.modules() for cap in m.config.capabilities.values()]

    def prefixes(self) -> dict[str, str]:
        """
        ID prefix -> the registered capability (``module:name``) that uses it.
        """
        return {capability_prefix(m.name, cap.name, cap.prefix): m.qualify(cap.name) for m, cap in self.capabilities()}

    def docs_folder(self, module: Module, path: str) -> Path:
        """
        The living-docs folder a capability on ``path`` (relative to ``module``) writes to, resolved.
        """
        return (module.root / path.strip().rstrip("/") / module.config.docs_dir).resolve()

    def docs_folders(self) -> dict[Path, str]:
        """
        Resolved living-docs folder -> the registered capability (``module:name``) that uses it.
        """
        return {self.docs_folder(m, cap.path): m.qualify(cap.name) for m, cap in self.capabilities()}


def _links_to(parent: Config, child_root: Path) -> str | None:
    """
    Name under which ``parent`` lists ``child_root`` as a module, if it does.
    """
    for name, path in parent.modules.items():
        if (parent.root / path).resolve() == child_root:
            return name
    return None


def _may_link(directory: Path, child_root: Path) -> bool:
    """
    Whether the (invalid) config of ``directory`` may list ``child_root`` as a module; True when unreadable.
    """
    path = find_config(directory)
    if path is None:
        return False
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError):
        return True
    modules = raw.get("modules") if isinstance(raw, dict) else None
    return isinstance(modules, dict) and any(isinstance(p, str) and (directory / p).resolve() == child_root for p in modules.values())


# @req REQ-PROJ-003, REQ-PROJ-006, REQ-PROJ-021
def load_module_config(root: Path, name: str) -> Config | None:
    """
    Config of a module (its .specworks/config.yml); None if it has none, an error if it has the old layout.
    """
    if find_config(root) is not None:
        config = load_config(root)
        if config.tools is not None:  # skills are installed at the workspace root, for the top level's tools
            raise ConfigError(f"module '{name}': 'tools' is set in the top level's config, not in a module's; remove it")
        if config.telemetry is not None:  # only the top level's telemetry block is read
            raise ConfigError(f"module '{name}': 'telemetry' is set in the top level's config, not in a module's; remove it")
        if config.harness is not None:  # only the top level's harness block is read
            raise ConfigError(f"module '{name}': 'harness' is set in the top level's config, not in a module's; remove it")
        if config.models is not None:  # only the top level's models block is read
            raise ConfigError(f"module '{name}': 'models' is set in the top level's config, not in a module's; remove it")
        return config
    if (old := old_config_in(root)) is not None:
        raise old_layout_error(old, name)
    return None


# @req REQ-PROJ-006
def _load_tree(config: Config, name: str, parent: Module | None, missing: list[MissingModule], seen: dict[Path, str]) -> Module:
    """
    ``seen``: the resolved folder of every module loaded so far -> its label; a folder is at most one module.
    """
    module = Module(name=name, config=config, parent=parent)
    seen[config.root.resolve()] = module.label
    top_root = next(iter(seen))  # the first folder loaded is the top level's
    for child_name, child_path in config.modules.items():
        child_root = (config.root / child_path).resolve()
        full_name = f"{name}/{child_name}" if name else child_name
        if child_root in seen:  # a symlink back to an ancestor (a cycle), or a folder linked twice
            owner = seen[child_root] if seen[child_root] == "(top)" else f"module '{seen[child_root]}'"
            raise ConfigError(
                f"module '{full_name}' ({child_root.relative_to(top_root).as_posix() or '.'}) is the same folder as {owner}; "
                "a folder can be only one module, so remove one of the links"
            )
        if not child_root.is_relative_to(top_root):  # every path the CLI prints is relative to the top level
            raise ConfigError(
                f"module '{full_name}' ({child_path}) leads outside the workspace, to {child_root}; "
                "a module's folder must be inside the top level's"
            )
        child_config = load_module_config(child_root, full_name)
        if child_config is None:
            missing.append(MissingModule(name=full_name, path=child_root))
            continue
        module.children.append(_load_tree(child_config, full_name, module, missing, seen))
    return module


def require_workspace(start: Path) -> Workspace:
    """
    The workspace containing ``start``, which must exist (e.g. right after writing its config).
    """
    ws = load_workspace(start)
    if ws is None:
        raise ConfigError(f"no specworks config in {start} or its parents")
    return ws


# @req REQ-PROJ-006
def load_workspace(start: Path | None = None) -> Workspace | None:
    """
    Load the workspace containing ``start``; None when there is no specworks config above it.

    The nearest config is the current module. Walking up, each ancestor that
    lists the current top as a module becomes the new top; the first ancestor
    that does not link to it ends the search (an unrelated outer project).
    """
    nearest = find_root(start)
    if nearest is None:
        return None
    top_root = nearest
    for ancestor in nearest.parents:
        try:
            if find_config(ancestor) is None:
                continue
            parent = load_config(ancestor)
        except SpecworksError:  # an invalid or unreadable config
            # A broken config only matters here when it may be the parent of this project.
            if not _may_link(ancestor, top_root):
                break
            raise
        if _links_to(parent, top_root) is None:
            break
        top_root = ancestor

    missing: list[MissingModule] = []
    top = _load_tree(load_config(top_root), "", None, missing, {})
    current = next(m for m in top.walk() if m.root == nearest)
    ws = Workspace(top=top, current=current, missing=missing)
    _check_nesting(ws)
    _check_prefixes(ws)
    _check_docs_folders(ws)
    return ws


# @req REQ-PROJ-006
def _check_nesting(ws: Workspace) -> None:
    """
    Each module is listed by the innermost module holding its folder, so the workspace looks the same from any folder.
    """
    for module in ws.modules():
        if module.parent is None:
            continue
        container = max(
            (m for m in ws.modules() if m is not module and module.root.is_relative_to(m.root)),
            key=lambda m: len(m.root.parts),
        )  # never empty: every module is inside the top level's folder
        if container is not module.parent:
            raise ConfigError(
                f"module '{module.name}' ({ws.rel(module.root)}) is inside module '{container.label}'; "
                f"list it in {container.label}'s config instead of {module.parent.label}'s"
            )


# @req REQ-PROJ-005
def _check_prefixes(ws: Workspace) -> None:
    """
    Every capability has its own ID prefix, or two of them would hand out the same requirement IDs.
    """
    owners: dict[str, str] = {}
    for module, cap in ws.capabilities():
        prefix, ref = capability_prefix(module.name, cap.name, cap.prefix), module.qualify(cap.name)
        if prefix in owners:
            raise ConfigError(
                f"capabilities {owners[prefix]} and {ref} both use the ID prefix {prefix}; "
                f"give one of them its own 'prefix:' in its config (IDs already written keep the prefix they have)"
            )
        owners[prefix] = ref


# @req REQ-PROJ-016
def _check_docs_folders(ws: Workspace) -> None:
    """
    Every capability has its own living-docs folder, or close would write two capabilities' specs into one file.
    """
    owners: dict[Path, str] = {}
    for module, cap in ws.capabilities():
        folder, ref = ws.docs_folder(module, cap.path), module.qualify(cap.name)
        if folder in owners:
            where = ws.rel(folder) if folder.is_relative_to(ws.root) else folder.as_posix()
            raise ConfigError(
                f"capabilities {owners[folder]} and {ref} both use the docs folder {where}; give one of them its own 'path:'"
            )
        owners[folder] = ref
