#!/usr/bin/env python3
"""Prepare the cutroom home for the plugin: copy the harness, generate env.sh and bin/, nothing heavy.

Run by the SessionStart hook (Claude Code, Codex) and by the cutroom-init skill (any agent, Antigravity included).
Fast and idempotent: when the home already has this plugin version it only checks and exits.

  python3 scripts/bootstrap.py            sync if the version changed, report what was done
  python3 scripts/bootstrap.py --quiet    print only when something changed or needs the person (hooks)
  python3 scripts/bootstrap.py --force    sync even when the version matches (plugin development)

Never fails the session: errors are printed and the exit code stays 0, unless --strict.
"""
import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "harness"))

AGENT_SKILL_DIRS = {  # where install.py copies skills; a copy there duplicates the plugin's skills
    "claude": Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude")) / "skills",
    "codex": Path.home() / ".agents" / "skills",
    "antigravity": Path.home() / ".gemini" / "antigravity" / "skills",
}


def host_agent():
    """Which agent installed this copy of the plugin, from where its cache lives."""
    p = str(ROOT).replace("\\", "/")
    if "/.codex/" in p:  # checked first: Codex also exports CLAUDE_PLUGIN_ROOT to plugin hooks
        return "codex"
    if "/.gemini/" in p:
        return "antigravity"
    if "/.claude/" in p or os.environ.get("CLAUDE_PLUGIN_ROOT"):
        return "claude"
    return None


def legacy_copies(agent):
    d = AGENT_SKILL_DIRS.get(agent)
    return sorted(s.name for s in d.glob("cutroom-*")) if d and d.is_dir() else []


def run(a):
    if sys.version_info < (3, 10):
        return [f"! cutroom needs Python 3.10+ (found {sys.version.split()[0]}). Install it and run this again: "
                f"python3 \"{Path(__file__).resolve()}\""]
    import cutroom_home
    import cutroom_install as ci

    home = cutroom_home.home()
    want = ci.version(ROOT)
    have = ci.installed_version(home)
    msgs = []
    if a.force or have != want or not (home / "bin").is_dir():
        ci.sync_harness(home, ROOT)
        cutroom = ci.load_cutroom(home)
        (home / "plugin").write_text(str(ROOT), encoding="utf-8")
        if not (home / "source").exists():  # a clone install keeps its own pointer
            (home / "source").write_text(str(ROOT), encoding="utf-8")
        cutroom.save_config(cutroom.load_config())
        cutroom.write_generated()
        msgs.append(f"✓ cutroom {want}: harness ready in {home}" + (f" (was {have})" if have else ""))
        msgs.append("  Nothing heavy was downloaded. Run the cutroom-init skill to choose components.")
    else:
        (home / "plugin").write_text(str(ROOT), encoding="utf-8")
    link = ci.link_default_home(home)
    if link:
        msgs.append(link)
    agent = host_agent()
    dup = legacy_copies(agent)
    if dup:
        msgs.append(f"! {len(dup)} cutroom skill(s) copied by install.py are in {AGENT_SKILL_DIRS[agent]} and duplicate "
                    f"this plugin's ({', '.join(dup)}). Remove them with `python3 install.py --uninstall` in the clone "
                    f"(then `python3 install.py --agent <agents without plugins>` to keep Cursor, Gemini CLI or Kiro).")
    if not msgs and not a.quiet:
        msgs.append(f"• cutroom {want}: harness up to date in {home}")
    return msgs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--strict", action="store_true", help="exit 1 on errors (CI)")
    a = ap.parse_args()
    try:
        msgs = run(a)
    except Exception as e:  # noqa: BLE001  a hook must not break the session
        print(f"! cutroom bootstrap failed: {e}. Run it by hand to see the details: "
              f"python3 \"{Path(__file__).resolve()}\"", file=sys.stderr)
        return 1 if a.strict else 0
    quiet_ok = a.quiet and all(m.startswith("•") for m in msgs)
    if msgs and not quiet_ok:
        print("\n".join(msgs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
