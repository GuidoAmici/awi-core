"""
AWI directory path table — single source of truth.

All directory locations live here. When a dir moves, update this file only.

Two layers:
  *_RELDIR  — relative string, used by the scaffold scripts to build any target path
  *_DIR     — absolute Path, used by operational scripts on the live AWI instance
"""

import os
from pathlib import Path

# ── AWI root ──────────────────────────────────────────────────────────────────
# Resolves from this file's location: shared/scripts/ → shared/ → skills/ → .claude/ → root
AWI_ROOT = Path(__file__).resolve().parents[4]

# ── Relative dir strings (for scaffolding) ────────────────────────────────────
USERS_RELDIR                  = "_data/users"
USER_PROFILE_INFERENCE_SUBDIR = "agenda/user-profile-inference"  # relative to user root (_data/users/<github-id>/), not AWI root
USER_SUBMODULES_FILE   = "user-submodules.json"
ORGANIZATIONS_RELDIR   = "_data/organizations"
SESIONES_RELDIR        = "_data/sesiones"   # perfil AWI asociado a cada sesión de Claude Code

SYSTEM_AWI_RELDIR      = "_system/agentic-workflow-integrator"
SYSTEM_COS_REFS_RELDIR = "_system/chief-of-staff/references"
SYSTEM_GTD_RELDIR      = "_system/getting-things-done"

# ── Absolute paths (for operational scripts) ─────────────────────────────────
USERS_DIR        = AWI_ROOT / USERS_RELDIR
CURRENT_USER     = USERS_DIR / "current-user.json"
SESIONES_DIR     = AWI_ROOT / SESIONES_RELDIR

ORGANIZATIONS_DIR = AWI_ROOT / ORGANIZATIONS_RELDIR

SYSTEM_AWI_DIR      = AWI_ROOT / SYSTEM_AWI_RELDIR
SYSTEM_COS_REFS_DIR = AWI_ROOT / SYSTEM_COS_REFS_RELDIR
SYSTEM_GTD_DIR      = AWI_ROOT / SYSTEM_GTD_RELDIR


# ── Claude Code ───────────────────────────────────────────────────────────────
def claude_config_dir() -> Path:
    """La config de usuario de Claude Code. Es función porque el entorno puede moverla."""
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
