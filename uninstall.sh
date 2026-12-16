#!/usr/bin/env bash
# Utopian Scholastic (Light & Dark) for Omarchy — uninstaller.
# Cleanly removes the Quickshell chrome plugin, scoped GTK CSS blocks, hook,
# and both themes without touching anything under /usr/share/omarchy.

set -euo pipefail

CONF="$HOME/.config/omarchy"
SHELL_JSON="$CONF/shell.json"

say() { printf '\033[36m==>\033[0m %s\n' "$*"; }

say "Removing utopian-scholastic.chrome Quickshell plugin"
omarchy plugin disable utopian-scholastic.chrome >/dev/null 2>&1 || true

if [[ -f "$SHELL_JSON" ]] && command -v python3 >/dev/null; then
  python3 - "$SHELL_JSON" <<'PY'
import json, sys
path = sys.argv[1]
with open(path, "r", encoding="utf-8") as f:
    cfg = json.load(f)
plugins = cfg.get("plugins")
if isinstance(plugins, list):
    cfg["plugins"] = [
        p for p in plugins
        if not (isinstance(p, dict) and p.get("id") == "utopian-scholastic.chrome")
    ]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
        f.write("\n")
PY
fi

rm -rf "$CONF/plugins/utopian-scholastic.chrome"

say "Cleaning Utopian Scholastic GTK3/GTK4 CSS blocks and hook"
if [[ -x "$CONF/hooks/theme-set.d/20-utopian-scholastic-chrome" ]]; then
  "$CONF/hooks/theme-set.d/20-utopian-scholastic-chrome" "" || true
fi
rm -f "$CONF/hooks/theme-set.d/20-utopian-scholastic-chrome"

say "Removing both Utopian Scholastic themes and standalone sound theme"
rm -rf "$CONF/themes/utopian-scholastic" "$CONF/themes/utopian-scholastic-dark" "$CONF/sounds/utopian-scholastic"

if command -v omarchy-sounds >/dev/null; then
  current_sound=$(omarchy-sounds current 2>/dev/null | tr '[:upper:]' '[:lower:]' | tr ' ' '-')
  if [[ $current_sound == "utopian-scholastic" ]]; then
    omarchy-sounds set glass >/dev/null 2>&1 || true
  fi
fi

current_slug=$(omarchy theme current 2>/dev/null | tr '[:upper:]' '[:lower:]' | tr ' ' '-')
if [[ $current_slug == "utopian-scholastic" || $current_slug == "utopian-scholastic-dark" ]]; then
  say "Switching away to Catppuccin"
  omarchy theme set catppuccin </dev/null || true
fi

omarchy restart shell >/dev/null 2>&1 || true
say "Utopian Scholastic uninstalled cleanly."
