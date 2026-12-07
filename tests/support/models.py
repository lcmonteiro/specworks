"""
Helpers shared by the tests of a phase's model (the `models:` block) in several capabilities.
"""

from pathlib import Path

CONFIG = ".specworks/config.yml"


def without_block(text: str, key: str) -> str:
    """
    ``text`` without its top-level ``key:`` entry and the indented lines under it (comments elsewhere are kept).
    """
    kept: list[str] = []
    inside = False
    for line in text.splitlines(keepends=True):
        if line.startswith(f"{key}:"):
            inside = True
            continue
        if inside and (line.startswith((" ", "\t")) or not line.strip()):
            continue
        inside = False
        kept.append(line)
    return "".join(kept)


def set_blocks(root: Path, block: str = "") -> Path:
    """
    The config at ``root`` with no ``models:`` and no ``harness:`` block, then ``block`` appended; returns ``root``.

    Creates a minimal config (``specworks: 1``) when there is none.
    """
    path = root / CONFIG
    path.parent.mkdir(parents=True, exist_ok=True)
    text = path.read_text(encoding="utf-8") if path.exists() else "specworks: 1\n"
    text = without_block(without_block(text, "models"), "harness")
    if not text.endswith("\n"):
        text += "\n"
    path.write_text(text + block, encoding="utf-8")
    return root


def block_lines(text: str, block: str, key: str) -> list[str]:
    """
    The uncommented lines holding ``key:`` inside the top-level ``block:`` entry of ``text``.
    """
    found: list[str] = []
    inside = False
    for line in text.splitlines():
        if line.startswith(f"{block}:"):
            inside = True
            continue
        if inside and line and not line.startswith((" ", "\t", "#")):
            inside = False
        if inside and line.strip().startswith(f"{key}:"):
            found.append(line)
    return found
