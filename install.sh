#!/usr/bin/env bash
# Utopian Scholastic (Light & Dark) for Omarchy — installer.
#
#   ./install.sh                  install both themes (60 wallpapers), GTK hook,
#                                 Eyewitness Quickshell chrome plugin, and apply Dark
#   ./install.sh --theme light    install everything and apply the Light variant
#   ./install.sh --help           all options
#
# Nothing under /usr/share/omarchy is ever modified. Everything lands in
# ~/.config/omarchy, with existing copies backed up to
# ~/.local/state/omarchy-utopian-scholastic/ first.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONF="$HOME/.config/omarchy"
THEMES="$CONF/themes"
SOUNDS="$CONF/sounds"
PLUGINS="$CONF/plugins"
HOOKS="$CONF/hooks/theme-set.d"
BACKUPS="$HOME/.local/state/omarchy-utopian-scholastic"
SHELL_JSON="$CONF/shell.json"
STAMP="$(date +%s)"

DO_PLUGIN=1
DO_GTK=1
DO_SOUNDS=1
DO_APPLY=1
APPLY_VARIANT="dark"

say()  { printf '\033[36m==>\033[0m %s\n' "$*"; }
warn() { printf '\033[33m warn\033[0m %s\n' "$*" >&2; }
die()  { printf '\033[31merror\033[0m %s\n' "$*" >&2; exit 1; }

usage() {
  cat <<EOF
Utopian Scholastic (Light & Dark) — 1990s Museum & Encyclopedia Themes for Omarchy

  ./install.sh [options]

  --theme <light|dark|none>  which variant to apply after install (default: dark)
  --no-plugin                skip installing the utopian-scholastic.chrome Quickshell plugin
  --no-gtk                   skip installing the scoped GTK3/GTK4 theme-set hook
  --no-sounds                skip installing the standalone Utopian Scholastic sound theme
  --no-apply                 install everything without switching themes immediately
  -h, --help                 show this help

Default: install both themes (utopian-scholastic and utopian-scholastic-dark) with
60 curated wallpapers, the 19-event Utopian Scholastic system sound theme, the scoped
GTK3/GTK4 hook, the click-through Eyewitness bar frieze & astrolabe window-frame
Quickshell service plugin, and apply "Utopian Scholastic Dark".
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --theme)
      shift
      [[ $# -gt 0 ]] || die "--theme requires light, dark, or none"
      case "${1,,}" in
        light|utopian-scholastic)      APPLY_VARIANT="light" ;;
        dark|utopian-scholastic-dark)  APPLY_VARIANT="dark" ;;
        none)                          DO_APPLY=0 ;;
        *) die "unknown --theme value: $1 (expected light, dark, or none)" ;;
      esac
      ;;
    --no-plugin) DO_PLUGIN=0 ;;
    --no-gtk)    DO_GTK=0 ;;
    --no-sounds) DO_SOUNDS=0 ;;
    --no-apply)  DO_APPLY=0 ;;
    -h|--help)   usage; exit 0 ;;
    *)           usage; die "unknown option: $1" ;;
  esac
  shift
done

command -v omarchy >/dev/null || die "omarchy not found on PATH — is this an Omarchy system?"
[[ -d $CONF ]] || die "$CONF does not exist — is this Omarchy?"

backup_path() {
  local target="$1" label="$2"
  if [[ -e $target ]]; then
    mkdir -p "$BACKUPS"
    cp -a "$target" "$BACKUPS/${label}.${STAMP}"
    warn "backed up $target -> $BACKUPS/${label}.${STAMP}"
  fi
}

install_theme() {
  local slug="$1"
  local src="$HERE/themes/$slug"
  local dest="$THEMES/$slug"
  [[ -d $src ]] || die "missing theme directory: $src"

  backup_path "$dest" "theme-$slug"
  rm -rf "$dest"
  cp -a "$src" "$dest"

  # Resolve portable __HOME__ placeholders for Kitty, Obsidian, and GTK assets
  for cfg in kitty.conf obsidian.css gtk-3.0.css gtk-4.0.css; do
    if [[ -f "$dest/$cfg" ]]; then
      sed -i "s|__HOME__|$HOME|g" "$dest/$cfg"
    fi
  done

  local count
  count=$(find "$dest/backgrounds" -maxdepth 1 -type f | wc -l)
  echo "    installed $dest ($count backgrounds)"
}

# ------------------------------------------------------------------ themes --
say "Installing Utopian Scholastic (Light & Dark) and 60 curated wallpapers"
mkdir -p "$THEMES"
install_theme "utopian-scholastic"
install_theme "utopian-scholastic-dark"

# ------------------------------------------------------------- sound theme --
if (( DO_SOUNDS )) && [[ -d "$HERE/sounds/utopian-scholastic" ]]; then
  say "Installing Utopian Scholastic system sound theme (19 events, 48 kHz Ogg Vorbis)"
  mkdir -p "$SOUNDS"
  dest_sounds="$SOUNDS/utopian-scholastic"
  backup_path "$dest_sounds" "sounds-utopian-scholastic"
  rm -rf "$dest_sounds"
  cp -a "$HERE/sounds/utopian-scholastic" "$dest_sounds"
  if command -v omarchy-sounds >/dev/null && (( DO_APPLY )); then
    omarchy-sounds set utopian-scholastic >/dev/null 2>&1 || true
  fi
fi

# ---------------------------------------------------------------- GTK hook --
if (( DO_GTK )); then
  say "Installing theme-aware DK Eyewitness GTK3/GTK4 hook"
  mkdir -p "$HOOKS"
  install -m 755 "$HERE/hooks/20-utopian-scholastic-chrome" "$HOOKS/20-utopian-scholastic-chrome"
fi

# -------------------------------------------------------- Quickshell plugin --
if (( DO_PLUGIN )); then
  say "Installing utopian-scholastic.chrome (Eyewitness bar frieze & astrolabe window brackets)"
  mkdir -p "$PLUGINS"
  dest_plugin="$PLUGINS/utopian-scholastic.chrome"
  backup_path "$dest_plugin" "plugin-utopian-scholastic.chrome"
  rm -rf "$dest_plugin"
  cp -a "$HERE/plugins/utopian-scholastic.chrome" "$dest_plugin"
  chmod +x "$dest_plugin/watch_windows.py"

  if [[ -f "$SHELL_JSON" ]] && command -v python3 >/dev/null; then
    backup_path "$SHELL_JSON" "shell.json"
    python3 - "$SHELL_JSON" <<'PY'
import json, sys
path = sys.argv[1]
with open(path, "r", encoding="utf-8") as f:
    cfg = json.load(f)
plugins = cfg.setdefault("plugins", [])
if not any(isinstance(p, dict) and p.get("id") == "utopian-scholastic.chrome" for p in plugins):
    plugins.append({"id": "utopian-scholastic.chrome"})
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
        f.write("\n")
PY
  fi
fi

# ------------------------------------------------------------------- apply --
if (( DO_APPLY )); then
  if [[ $APPLY_VARIANT == "light" ]]; then
    say "Applying Utopian Scholastic"
    omarchy theme set "Utopian Scholastic"
  else
    say "Applying Utopian Scholastic Dark"
    omarchy theme set "Utopian Scholastic Dark"
  fi
fi

if (( DO_PLUGIN )); then
  say "Restarting Omarchy shell to activate Eyewitness chrome service"
  omarchy restart shell >/dev/null 2>&1 || true
fi

say "Done! Switch variants anytime:"
echo '    omarchy theme set "Utopian Scholastic"'
echo '    omarchy theme set "Utopian Scholastic Dark"'
echo '    omarchy theme bg next'
