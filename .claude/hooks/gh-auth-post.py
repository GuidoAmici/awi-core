#!/usr/bin/env python3
"""PostToolUse handler for gh auth switch / gh auth login.

After a successful auth change, detects the new GitHub user, updates
current-user.json, scaffolds a new AWI user if needed, and materialises whatever
that user wants on disk.

Nothing here is a submodule — see ADR 0009. The user's repo is cloned like any
other entry, and re-materialising delegates to /awi:init so there is a
single code path for it.
"""

import json
import sys
from pathlib import Path

SHARED = Path(__file__).resolve().parents[1] / "skills" / "shared" / "scripts"
sys.path.insert(0, str(SHARED))
import usuario_gh


def main() -> None:
    data = json.load(sys.stdin)
    if data.get("tool_name") != "Bash":
        return

    command = data.get("tool_input", {}).get("command", "")
    if "gh auth switch" not in command and "gh auth login" not in command:
        return

    if not usuario_gh.gh_current_user():
        print("[AWI] Could not determine current gh user after auth change.", file=sys.stderr)
        return
    texto = usuario_gh.alinear()
    if texto:
        print(f"[AWI] {texto}")


if __name__ == "__main__":
    main()
