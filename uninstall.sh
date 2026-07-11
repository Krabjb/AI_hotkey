#!/usr/bin/env bash
set -euo pipefail

APP_NAME="ai-hotkeys"
INSTALL_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/$APP_NAME"
BIN_PATH="$HOME/.local/bin/ai-hotkeys"
CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/$APP_NAME"
if [ -n "${XDG_RUNTIME_DIR:-}" ]; then
  SESSION_CACHE="$XDG_RUNTIME_DIR/$APP_NAME"
else
  SESSION_CACHE="/tmp/ai-hotkeys-$(id -u)"
fi

printf 'Removing AI Hotkeys installation...\n'
rm -rf "$INSTALL_DIR" "$SESSION_CACHE"
rm -f "$BIN_PATH"

printf 'Removed:\n  %s\n  %s\n  %s\n' "$INSTALL_DIR" "$BIN_PATH" "$SESSION_CACHE"

if [ -d "$CONFIG_DIR" ]; then
  if [ -t 0 ]; then
    read -r -p "Remove user config and modified prompt templates at $CONFIG_DIR? [y/N] " answer
    case "${answer,,}" in
      y|yes)
        rm -rf "$CONFIG_DIR"
        printf 'Removed: %s\n' "$CONFIG_DIR"
        ;;
      *) printf 'Kept user config and prompts: %s\n' "$CONFIG_DIR" ;;
    esac
  else
    printf 'Kept user config because no terminal confirmation is available: %s\n' "$CONFIG_DIR"
  fi
fi

printf 'AI Hotkeys uninstalled.\n'
