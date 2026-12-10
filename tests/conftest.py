"""Pytest setup: hacer importables los scripts compartidos.

Los scripts usan imports planos (`from paths import ...`, `from manifest import
...`), así que su directorio tiene que estar en sys.path.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHARED = ROOT / ".claude/skills/shared/scripts"
if SHARED.is_dir():
    sys.path.insert(0, str(SHARED))

# Un test que pase por `context_autosync.py start` no puede lanzar la
# actualización real de plugins (red, ~30 s, toca ~/.claude). Los tests de
# `plugin_autoupdate` la reactivan con monkeypatch.
os.environ["AWI_NO_PLUGIN_UPDATE"] = "1"

# Ídem para los barridos: un test no puede bajar stacks ni borrar worktrees reales.
os.environ["AWI_NO_BARRIDOS"] = "1"
