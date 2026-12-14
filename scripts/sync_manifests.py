#!/usr/bin/env python3
"""Write the plugin manifests and marketplaces from one source: plugins/cutroom/VERSION and the metadata below.

  python3 scripts/sync_manifests.py           write them
  python3 scripts/sync_manifests.py --check   exit 1 if any is missing or stale (CI)

Files (never edit them by hand):
  plugins/cutroom/.claude-plugin/plugin.json        Claude Code
  plugins/cutroom/.codex-plugin/plugin.json         Codex
  plugins/cutroom/.antigravity-plugin/plugin.json   Antigravity (wins over a root plugin.json)
  .claude-plugin/marketplace.json                   Claude Code marketplace (Codex reads it too)
  .agents/plugins/marketplace.json                  Codex marketplace
"""
import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PLUGIN_DIR = "plugins/cutroom"
PLUGIN = REPO / PLUGIN_DIR

NAME = "cutroom"
DISPLAY = "cutroom"
DESCRIPTION = ("Media skills for coding agents: decks, diagrams, isometric figures, math and motion videos, "
               "narration and voice cloning, sound effects, social graphics, post-production and brands. "
               "Local, pinned, in your brand.")
SHORT = "Decks, diagrams, videos, voice and brands, made locally in your brand."  # Antigravity: 120-160 chars
AUTHOR = {"name": "Wesley Galvão", "url": "https://github.com/galvaowesley"}
HOMEPAGE = "https://github.com/galvaowesley/cutroom"
REPOSITORY = "https://github.com/galvaowesley/cutroom"
LICENSE = "MIT"
KEYWORDS = ["media", "video", "deck", "diagram", "narration", "tts", "brand", "manim", "hyperframes", "ffmpeg"]
ICON = "./assets/icon.png"  # 1024 px, rendered from harness/brands/cutroom/logos/app-icon.svg
BRAND_COLOR = "#FF2D6F"
PROMPTS = [
    "Show the cutroom catalog and what each component downloads",
    "Make a 30-second explainer video of the derivative",
    "Turn this PDF into a deck for leadership, in our brand",
]


def version():
    return (PLUGIN / "VERSION").read_text(encoding="utf-8").strip()


def manifests(v):
    claude = {
        "name": NAME, "displayName": DISPLAY, "version": v, "description": DESCRIPTION, "icon": ICON,
        "author": AUTHOR, "homepage": HOMEPAGE, "repository": REPOSITORY, "license": LICENSE, "keywords": KEYWORDS,
    }
    codex = {
        "name": NAME, "version": v, "description": DESCRIPTION, "author": AUTHOR,
        "homepage": HOMEPAGE, "repository": REPOSITORY, "license": LICENSE, "keywords": KEYWORDS,
        "skills": "./skills/",
        "interface": {
            "displayName": DISPLAY,
            "shortDescription": "Media made on your machine",
            "longDescription": DESCRIPTION,
            "developerName": AUTHOR["name"],
            "category": "Productivity",
            "capabilities": ["Decks and graphics", "Diagrams and figures", "Math and motion videos",
                             "Narration and sound", "Post-production", "Brands"],
            "websiteURL": HOMEPAGE,
            "defaultPrompt": PROMPTS,
            "brandColor": BRAND_COLOR,
            "composerIcon": ICON,
            "logo": ICON,
        },
    }
    antigravity = {
        "$schema": "https://antigravity.google/schemas/v1/plugin.json",
        "name": NAME, "displayName": DISPLAY, "version": v,
        "description": SHORT + " Opt-in installs, pinned tools, nothing sent to the cloud.",
        "logo": ICON.removeprefix("./"), "suggestedPrompts": PROMPTS,
        "author": AUTHOR, "homepage": HOMEPAGE, "repository": REPOSITORY, "license": LICENSE, "keywords": KEYWORDS,
    }
    claude_market = {
        "name": NAME,
        "description": "cutroom media skills for coding agents",
        "owner": AUTHOR,
        "plugins": [{"name": NAME, "source": "./" + PLUGIN_DIR, "description": DESCRIPTION, "version": v,
                     "homepage": HOMEPAGE, "license": LICENSE, "keywords": KEYWORDS}],
    }
    codex_market = {
        "name": NAME,
        "interface": {"displayName": DISPLAY},
        "plugins": [{"name": NAME, "source": {"source": "local", "path": "./" + PLUGIN_DIR},
                     "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                     "category": "Productivity"}],
    }
    return {
        PLUGIN / ".claude-plugin" / "plugin.json": claude,
        PLUGIN / ".codex-plugin" / "plugin.json": codex,
        PLUGIN / ".antigravity-plugin" / "plugin.json": antigravity,
        REPO / ".claude-plugin" / "marketplace.json": claude_market,
        REPO / ".agents" / "plugins" / "marketplace.json": codex_market,
    }


def render(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    v = version()
    stale = []
    for path, obj in manifests(v).items():
        text = render(obj)
        rel = path.relative_to(REPO)
        if a.check:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(str(rel))
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print(f"✓ {rel} ({v})")
    if stale:
        print("stale manifests (run python3 scripts/sync_manifests.py):\n  " + "\n  ".join(stale), file=sys.stderr)
        return 1
    if a.check:
        print(f"✓ manifests in sync with VERSION {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
