"""Put the harness in the cutroom home and generate env.sh, bin/ and config.json.

Shared by the two ways cutroom arrives on a machine:
  - install.py, run from a clone (Cursor, Gemini CLI, Kiro, or any agent without plugins);
  - scripts/bootstrap.py, run by the Claude Code and Codex plugins (SessionStart hook) and by cutroom-init (any agent).
Nothing heavy is downloaded here: the components are chosen later with `cutroom setup` (the cutroom-init skill).
"""
import os
import shutil
import sys
from pathlib import Path

import cutroom_home

IGNORE = shutil.ignore_patterns("__pycache__", ".DS_Store", "specimen.*", ".venv")
DEFAULT_HOME_TEXT = "~/.local/share/cutroom"  # the path the skills are written with


def plugin_root():
    """The folder with skills/, harness/ and VERSION (plugins/cutroom in the clone, or the plugin cache)."""
    return Path(__file__).resolve().parent.parent


def version(root=None):
    p = Path(root or plugin_root()) / "VERSION"
    return p.read_text(encoding="utf-8").strip() if p.exists() else "0.0.0-dev"


def installed_version(home):
    p = Path(home) / "harness" / "VERSION"
    return p.read_text(encoding="utf-8").strip() if p.exists() else None


def sync_harness(home, root=None):
    """Copy harness/ into the home (replacing the old copy) and stamp it with the plugin version."""
    root = Path(root or plugin_root())
    home = Path(home)
    home.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(home / "harness", ignore_errors=True)
    shutil.copytree(root / "harness", home / "harness", ignore=IGNORE)
    (home / "harness" / "VERSION").write_text(version(root) + "\n", encoding="utf-8")


def load_cutroom(home):
    """Import the harness copy in the home, so every path it writes points there."""
    os.environ["CUTROOM_HOME"] = str(home)
    sys.path.insert(0, str(Path(home) / "harness"))
    import cutroom
    return cutroom


def link_default_home(home):
    """Skills in a plugin cannot be rewritten (see cutroom.render_skill_text), so they always say
    ~/.local/share/cutroom. When the real home is elsewhere (Windows, or `install.py --home`), point that path at it:
    a symlink on Linux and macOS, a directory junction on Windows (no admin needed). Returns a message or None."""
    default = Path(os.path.expanduser(DEFAULT_HOME_TEXT))
    home = Path(home)
    if default.resolve() == home.resolve():
        return None
    if default.is_symlink() or default.exists():
        if default.resolve() == home.resolve():
            return None
        return (f"! {default} exists and is not the cutroom home ({home}). Skills installed as a plugin read "
                f"{DEFAULT_HOME_TEXT}: move that folder away, or use the default home.")
    default.parent.mkdir(parents=True, exist_ok=True)
    try:
        if cutroom_home.WINDOWS:
            import subprocess
            subprocess.run(["cmd", "/c", "mklink", "/J", str(default), str(home)], check=True, capture_output=True)
        else:
            default.symlink_to(home, target_is_directory=True)
    except Exception as e:  # noqa: BLE001  any failure here only needs a manual step
        cmd = (f'mklink /J "{default}" "{home}"' if cutroom_home.WINDOWS else f'ln -s "{home}" "{default}"')
        return f"! could not link {default} to {home} ({e}). Run it by hand: {cmd}"
    return f"• linked {default} → {home}"
